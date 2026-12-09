#!/usr/bin/env python3
"""Read-only validator for the LANoireNX-style footer candidate in populated.bd.

Unlike the legacy sidecar-count walker, this derives the candidate record count
from the footer displacement, then reconciles each offset*16 against the full
sidecar. It never extracts, decompresses, writes, or treats raw_size as an
adjacent archive extent.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import struct
from collections import Counter
from dataclasses import dataclass

RECORD_SIZE = 0x14
RECORD_FIELDS_SIZE = 0x0C
TRAILER_SIZE = 4
OFFSET_UNIT = 0x10
EXPECTED_ARCHIVE_BYTES = 8_472_138_912
EXPECTED_SIDECAR_ROWS = 7_722
EXPECTED_TRAILER_DISTANCE = 0x11A50

SCANNER_PATH = pathlib.Path(__file__).with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("la_noire_sidecar_scanner", SCANNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {SCANNER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


class FormatError(ValueError):
    pass


@dataclass(frozen=True)
class SidecarRow:
    offset: int
    container: str
    member: str
    line: int


@dataclass(frozen=True)
class FooterRecord:
    index: int
    record_offset: int
    stored_offset_units: int
    data_offset: int
    packed_size: int
    raw_size: int
    sidecar: SidecarRow | None


def load_sidecar(path: pathlib.Path, archive_size: int) -> list[SidecarRow]:
    rows: list[SidecarRow] = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\\r\\n"))
            if parsed is None:
                raise FormatError(f"unparsed non-empty sidecar line {line_number}")
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise FormatError(f"sidecar offset outside archive at line {line_number}")
            rows.append(SidecarRow(offset, container, member, line_number))
    offsets = [row.offset for row in rows]
    if len(set(offsets)) != len(offsets):
        raise FormatError("duplicate sidecar offsets")
    if offsets != sorted(offsets):
        raise FormatError("sidecar offsets are not strictly increasing")
    return rows


def classify(member: str) -> str:
    low = member.lower()
    if "physics" in low:
        return "physics"
    if "scenecell" in low:
        return "scenecell"
    if "pvscell" in low or "graphics2" in low:
        return "graphics_pvscell"
    if "gridtextures" in low:
        return "gridtextures"
    return "other"


def inspect(archive: pathlib.Path, sidecar: pathlib.Path) -> tuple[dict, list[FooterRecord], list[SidecarRow]]:
    archive_size = archive.stat().st_size
    if archive_size < TRAILER_SIZE:
        raise FormatError("archive shorter than trailer")

    rows = load_sidecar(sidecar, archive_size)
    by_offset = {row.offset: row for row in rows}

    with archive.open("rb") as stream:
        stream.seek(archive_size - TRAILER_SIZE)
        tail = stream.read(TRAILER_SIZE)
        if len(tail) != TRAILER_SIZE:
            raise FormatError("short trailer read")
        trailer_distance = struct.unpack("<I", tail)[0]

        # Community unpacker convention:
        # table starts at EOF - trailer_distance + 0x0c.
        if trailer_distance < RECORD_FIELDS_SIZE or trailer_distance > archive_size:
            raise FormatError(f"footer distance invalid: 0x{trailer_distance:x}")
        table_start = archive_size - trailer_distance + RECORD_FIELDS_SIZE
        table_end = archive_size - TRAILER_SIZE
        table_bytes = table_end - table_start
        if table_bytes < 0 or (table_bytes % RECORD_SIZE) != 0:
            raise FormatError(
                f"footer region is not an exact {RECORD_SIZE:#x}-byte record array: "
                f"start=0x{table_start:x} end=0x{table_end:x} bytes=0x{table_bytes:x}"
            )
        count = table_bytes // RECORD_SIZE
        if count <= 0 or count > 1_000_000:
            raise FormatError(f"candidate record count invalid: {count}")

        records: list[FooterRecord] = []
        matches = Counter()
        seen_targets: set[int] = set()
        overlap_ranges: list[tuple[int, int, int]] = []
        invalid_ranges = []
        for index in range(count):
            record_offset = table_start + index * RECORD_SIZE
            stream.seek(record_offset)
            raw = stream.read(RECORD_FIELDS_SIZE)
            if len(raw) != RECORD_FIELDS_SIZE:
                raise FormatError(f"short footer record #{index}")
            page_units, packed_size, raw_size = struct.unpack("<III", raw)
            data_offset = page_units * OFFSET_UNIT
            row = by_offset.get(data_offset)
            if row is not None:
                matches[classify(row.member)] += 1
                seen_targets.add(data_offset)
            if data_offset > archive_size or packed_size > archive_size - data_offset:
                invalid_ranges.append((index, data_offset, packed_size))
            elif packed_size:
                overlap_ranges.append((data_offset, data_offset + packed_size, index))
            records.append(FooterRecord(index, record_offset, page_units,
                                        data_offset, packed_size, raw_size, row))

    overlap_ranges.sort()
    overlaps = []
    previous = None
    for current in overlap_ranges:
        if previous is not None and current[0] < previous[1]:
            overlaps.append((previous[2], current[2]))
        if previous is None or current[1] > previous[1]:
            previous = current

    matched_rows = {r.sidecar.offset for r in records if r.sidecar is not None}
    unmatched = [r for r in rows if r.offset not in matched_rows]
    report = {
        "archive_size": archive_size,
        "sidecar_rows": len(rows),
        "trailer_distance": trailer_distance,
        "table_start": table_start,
        "table_end": table_end,
        "table_bytes": table_bytes,
        "record_count": count,
        "sidecar_matches": sum(1 for r in records if r.sidecar is not None),
        "unique_matches": len(seen_targets),
        "unmatched_sidecar_rows": len(unmatched),
        "unmatched_families": dict(Counter(classify(r.member) for r in unmatched)),
        "matched_families": dict(matches),
        "invalid_packed_ranges": invalid_ranges,
        "overlap_pairs": overlaps,
        "packed_size_zero": sum(r.packed_size == 0 for r in records),
        "raw_size_zero": sum(r.raw_size == 0 for r in records),
        "offset_alignment_16": sum(r.data_offset % 16 == 0 for r in records),
        "expected_archive_bytes_match": archive_size == EXPECTED_ARCHIVE_BYTES,
        "expected_sidecar_rows_match": len(rows) == EXPECTED_SIDECAR_ROWS,
        "expected_trailer_match": trailer_distance == EXPECTED_TRAILER_DISTANCE,
    }
    return report, records, unmatched


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--show", type=int, default=12)
    args = parser.parse_args()
    if not archive_file(args.archive) or not args.sidecar.expanduser().is_file():
        parser.error("archive and sidecar must exist")
    if not 0 <= args.show <= 1000:
        parser.error("--show must be 0..1000")
    try:
        report, records, unmatched = inspect(args.archive.expanduser(), args.sidecar.expanduser())
    except (OSError, UnicodeError, FormatError) as exc:
        print(f"POPULATED_FOOTER_REJECTED\\t{exc}")
        return 2

    print("POPULATED_BIG_NX_COMMUNITY_FOOTER_AUDIT_READ_ONLY")
    for key, value in report.items():
        print(f"{key}\\t{value}")
    for record in records[:args.show]:
        path = record.sidecar.member if record.sidecar else "NO_SIDECAR_MATCH"
        print(f"RECORD\\t{record.index}\\ttable=0x{record.record_offset:x}"
              f"\\tdata=0x{record.data_offset:x}\\tpacked={record.packed_size}"
              f"\\traw={record.raw_size}\\tmember={path}")
    for row in unmatched[:min(args.show, 100)]:
        print(f"UNMATCHED\\tline={row.line}\\toffset=0x{row.offset:x}"
              f"\\tfamily={classify(row.member)}\\tmember={row.member}")
    print("LIMITATION\\tThis validates candidate footer structure and raw extents only.")
    print("LIMITATION\\traw_size is reported as metadata, not read as adjacent packed bytes.")
    print("LIMITATION\\tNo decompression, extraction, format support, or decoder success is claimed.")
    print("DONE_READ_ONLY")
    return 0


def archive_file(path: pathlib.Path) -> bool:
    return path.expanduser().is_file()


if __name__ == "__main__":
    raise SystemExit(main())
