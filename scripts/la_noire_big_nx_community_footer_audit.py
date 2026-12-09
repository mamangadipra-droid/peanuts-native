#!/usr/bin/env python3
"""Read-only audit of the LANoireNX-style footer candidate in populated.bd.

Record count is derived from the final trailer displacement and the upstream
0x14 record stride, not from the number of sidecar rows. Each record contains
three little-endian u32 fields at +0x00/+0x04/+0x08. Stored data offsets use
0x10-byte units. The optional RAW payload, when present, follows the main
payload; 0xffffffff is the packer-side sentinel for no RAW file.

No extraction, decompression, or archive writes are performed.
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
NO_RAW_SENTINEL = 0xFFFFFFFF
MAX_RECORDS = 1_000_000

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
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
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


def derive_record_count(archive_size: int, trailer_distance: int) -> tuple[int, int, int]:
    if trailer_distance < RECORD_FIELDS_SIZE + TRAILER_SIZE or trailer_distance > archive_size:
        raise FormatError(f"footer distance invalid: 0x{trailer_distance:x}")
    first_record = archive_size - trailer_distance + RECORD_FIELDS_SIZE
    last_allowed_start = archive_size - TRAILER_SIZE - RECORD_FIELDS_SIZE
    if first_record > last_allowed_start:
        raise FormatError("footer has no room for a complete record")
    count = (last_allowed_start - first_record) // RECORD_SIZE + 1
    if count <= 0 or count > MAX_RECORDS:
        raise FormatError(f"candidate record count invalid: {count}")
    return first_record, count, last_allowed_start


def inspect(archive: pathlib.Path, sidecar: pathlib.Path) -> tuple[dict, list[FooterRecord], list[SidecarRow]]:
    archive_size = archive.stat().st_size
    if archive_size < TRAILER_SIZE:
        raise FormatError("archive shorter than trailer")
    rows = load_sidecar(sidecar, archive_size)
    by_offset = {row.offset: row for row in rows}

    with archive.open("rb") as stream:
        stream.seek(archive_size - TRAILER_SIZE)
        trailer_bytes = stream.read(TRAILER_SIZE)
        if len(trailer_bytes) != TRAILER_SIZE:
            raise FormatError("short trailer read")
        trailer_distance = struct.unpack("<I", trailer_bytes)[0]
        first_record, count, last_allowed_start = derive_record_count(archive_size, trailer_distance)

        records: list[FooterRecord] = []
        match_counts = Counter()
        seen_targets: set[int] = set()
        invalid_ranges = []
        unknown_raw = []
        extents: list[tuple[int, int, int]] = []
        footer_intersections = []
        for index in range(count):
            record_offset = first_record + index * RECORD_SIZE
            if record_offset > last_allowed_start:
                raise FormatError(f"record #{index} starts beyond footer limit")
            stream.seek(record_offset)
            fields = stream.read(RECORD_FIELDS_SIZE)
            if len(fields) != RECORD_FIELDS_SIZE:
                raise FormatError(f"short footer record #{index}")
            page_units, packed_size, raw_size = struct.unpack("<III", fields)
            data_offset = page_units * OFFSET_UNIT
            row = by_offset.get(data_offset)
            if row is not None:
                match_counts[classify(row.member)] += 1
                seen_targets.add(data_offset)

            packed_end = data_offset + packed_size
            if data_offset > archive_size or packed_size > archive_size - data_offset:
                invalid_ranges.append((index, data_offset, packed_size, "packed"))
                total_end = None
            elif raw_size == NO_RAW_SENTINEL:
                unknown_raw.append(index)
                total_end = packed_end
                extents.append((data_offset, packed_end, index))
            elif raw_size == 0:
                total_end = packed_end
                if packed_size:
                    extents.append((data_offset, packed_end, index))
            elif raw_size > archive_size - packed_end:
                invalid_ranges.append((index, data_offset, packed_size, "raw"))
                total_end = None
            else:
                total_end = packed_end + raw_size
                extents.append((data_offset, total_end, index))

            if total_end is not None and total_end > first_record:
                footer_intersections.append((index, total_end, first_record))
            records.append(FooterRecord(index, record_offset, page_units,
                                        data_offset, packed_size, raw_size, row))

    extents.sort()
    overlaps = []
    previous = None
    for current in extents:
        if previous is not None and current[0] < previous[1]:
            overlaps.append((previous[2], current[2]))
        if previous is None or current[1] > previous[1]:
            previous = current

    matched_offsets = {record.sidecar.offset for record in records if record.sidecar is not None}
    unmatched = [row for row in rows if row.offset not in matched_offsets]
    report = {
        "archive_size": archive_size,
        "sidecar_rows": len(rows),
        "trailer_distance": trailer_distance,
        "first_record_offset": first_record,
        "last_allowed_record_start": last_allowed_start,
        "record_count": count,
        "sidecar_matches": sum(1 for record in records if record.sidecar is not None),
        "unique_sidecar_matches": len(matched_offsets),
        "unmatched_sidecar_rows": len(unmatched),
        "matched_families": dict(match_counts),
        "unmatched_families": dict(Counter(classify(row.member) for row in unmatched)),
        "invalid_payload_ranges": invalid_ranges,
        "overlap_pairs": overlaps,
        "raw_size_zero": sum(record.raw_size == 0 for record in records),
        "raw_size_sentinel": sum(record.raw_size == NO_RAW_SENTINEL for record in records),
        "raw_size_nonzero_non_sentinel": sum(
            record.raw_size not in (0, NO_RAW_SENTINEL) for record in records
        ),
        "unknown_raw_extent_records": unknown_raw,
        "payloads_intersect_candidate_footer": footer_intersections,
        "all_stored_offsets_16_aligned": all(record.data_offset % OFFSET_UNIT == 0 for record in records),
    }
    return report, records, unmatched


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--show", type=int, default=12)
    args = parser.parse_args()
    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    if not archive.is_file() or not sidecar.is_file():
        parser.error("archive and sidecar must exist")
    if not 0 <= args.show <= 1000:
        parser.error("--show must be 0..1000")
    try:
        report, records, unmatched = inspect(archive, sidecar)
    except (OSError, UnicodeError, FormatError) as exc:
        print(f"POPULATED_FOOTER_REJECTED\t{exc}")
        return 2

    print("POPULATED_BIG_NX_COMMUNITY_FOOTER_AUDIT_READ_ONLY")
    for key, value in report.items():
        print(f"{key}\t{value}")
    for record in records[:args.show]:
        member = record.sidecar.member if record.sidecar else "NO_SIDECAR_MATCH"
        print(f"RECORD\t{record.index}\ttable=0x{record.record_offset:x}"
              f"\tdata=0x{record.data_offset:x}\tpacked={record.packed_size}"
              f"\traw={record.raw_size}\tmember={member}")
    for row in unmatched[:min(args.show, 100)]:
        print(f"UNMATCHED\tline={row.line}\toffset=0x{row.offset:x}"
              f"\tfamily={classify(row.member)}\tmember={row.member}")
    print("LIMITATION\tRaw-size sentinel and RAW payload semantics require real-archive reconciliation.")
    print("LIMITATION\tNo member data are extracted or decompressed.")
    print("LIMITATION\tThis is a footer compatibility audit, not a decoder.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
