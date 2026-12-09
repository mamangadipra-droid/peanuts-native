#!/usr/bin/env python3
"""Read-only compatibility preflight for LANoireNX's BIG.NX table convention.

Never extracts, decodes, decompresses, creates directories, or writes archives.
An optional JSON report is the only permitted output write.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import struct
from dataclasses import asdict, dataclass

RECORD_SIZE = 0x14
TRAILER_SIZE = 4
PAGE_SIZE = 0x10
ROW_RE = re.compile(r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:")


class PreflightError(ValueError):
    pass


@dataclass(frozen=True)
class SidecarRow:
    line_number: int
    offset: int
    description: str


@dataclass(frozen=True)
class Record:
    index: int
    table_offset: int
    page_offset: int
    data_offset: int
    packed_size: int
    raw_size: int
    sidecar_offset: int
    offset_matches: bool
    payload_end: int


def parse_sidecar(path: pathlib.Path, max_rows: int) -> list[SidecarRow]:
    if not path.is_file():
        raise PreflightError(f"sidecar not found: {path}")
    rows: list[SidecarRow] = []
    nonempty = 0
    with path.open("r", encoding="utf-8", errors="replace", newline=None) as stream:
        for line_number, line in enumerate(stream, 1):
            text = line.rstrip("\r\n")
            if not text.strip():
                continue
            nonempty += 1
            match = ROW_RE.match(text)
            if not match:
                raise PreflightError(
                    f"unparsed non-empty sidecar line {line_number}: {text[:160]!r}"
                )
            token = match.group("offset")
            offset = int(token, 16) if token.lower().startswith("0x") else int(token, 10)
            rows.append(SidecarRow(line_number, offset, text[match.end():].strip()))
            if len(rows) > max_rows:
                raise PreflightError(f"sidecar row count exceeds safety cap {max_rows}")
    if not rows:
        raise PreflightError("sidecar contains no parseable rows")
    if nonempty != len(rows):
        raise PreflightError("sidecar has non-empty lines outside the expected offset-row format")
    offsets = [row.offset for row in rows]
    if len(set(offsets)) != len(offsets):
        raise PreflightError("sidecar contains duplicate offsets")
    if offsets != sorted(offsets):
        raise PreflightError("sidecar offsets are not sorted")
    return rows


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def inspect(archive: pathlib.Path, sidecar: pathlib.Path, show: int,
            max_rows: int, require_all_matches: bool) -> dict:
    if not archive.is_file():
        raise PreflightError(f"archive not found: {archive}")
    archive_size = archive.stat().st_size
    if archive_size < 16:
        raise PreflightError(f"archive too small: {archive_size}")
    rows = parse_sidecar(sidecar, max_rows)
    trailer_start = archive_size - TRAILER_SIZE

    with archive.open("rb") as stream:
        stream.seek(trailer_start)
        trailer_data = stream.read(4)
        if len(trailer_data) != 4:
            raise PreflightError("short trailer read")
        trailer_distance = struct.unpack("<I", trailer_data)[0]
        if trailer_distance < 0x0C or trailer_distance > archive_size:
            raise PreflightError(f"trailer distance out of bounds: 0x{trailer_distance:x}")
        first_record = archive_size - (trailer_distance - 0x0C)
        table_end = first_record + (len(rows) - 1) * RECORD_SIZE + 12
        if first_record < 0 or table_end > trailer_start:
            raise PreflightError(
                f"candidate record walk outside archive: first=0x{first_record:x} "
                f"end=0x{table_end:x} trailer=0x{trailer_start:x}"
            )

        records: list[Record] = []
        for index, row in enumerate(rows):
            record_offset = first_record + index * RECORD_SIZE
            stream.seek(record_offset)
            fields = stream.read(12)
            if len(fields) != 12:
                raise PreflightError(f"truncated record {index}")
            page_offset, packed_size, raw_size = struct.unpack("<III", fields)
            data_offset = page_offset * PAGE_SIZE
            if data_offset > archive_size or packed_size > archive_size - data_offset:
                raise PreflightError(
                    f"record {index} payload outside archive: offset=0x{data_offset:x} "
                    f"size=0x{packed_size:x}"
                )
            records.append(Record(
                index=index,
                table_offset=record_offset,
                page_offset=page_offset,
                data_offset=data_offset,
                packed_size=packed_size,
                raw_size=raw_size,
                sidecar_offset=row.offset,
                offset_matches=(data_offset == row.offset),
                payload_end=data_offset + packed_size,
            ))

    matches = sum(record.offset_matches for record in records)
    mismatches = [record for record in records if not record.offset_matches]
    extents = sorted(
        (r.data_offset, r.payload_end, r.index) for r in records if r.packed_size
    )
    overlap_pairs = []
    prior_end = -1
    prior_index = -1
    for start, end, index in extents:
        if start < prior_end:
            overlap_pairs.append((prior_index, index))
        if end > prior_end:
            prior_end, prior_index = end, index
    table_intersections = [
        r.index for r in records
        if r.packed_size and r.data_offset < trailer_start and r.payload_end > first_record
    ]

    if require_all_matches and matches != len(records):
        first = mismatches[0]
        raise PreflightError(
            f"sidecar offset agreement failed: {matches}/{len(records)}; "
            f"record={first.index} calculated=0x{first.data_offset:x} "
            f"sidecar=0x{first.sidecar_offset:x}"
        )
    if overlap_pairs:
        raise PreflightError(f"payload ranges overlap: {overlap_pairs[:8]}")
    if table_intersections:
        raise PreflightError(f"payloads intersect candidate table: {table_intersections[:8]}")

    return {
        "archive": str(archive),
        "sidecar": str(sidecar),
        "archive_size": archive_size,
        "archive_sha256": sha256_file(archive),
        "sidecar_sha256": sha256_file(sidecar),
        "sidecar_rows": len(rows),
        "trailer_u32_le": trailer_distance,
        "candidate_first_record_offset": first_record,
        "candidate_record_size": RECORD_SIZE,
        "candidate_table_end_exclusive": table_end,
        "candidate_trailer_start": trailer_start,
        "record_count": len(records),
        "sidecar_offset_matches": matches,
        "sidecar_offset_mismatches": len(mismatches),
        "all_sidecar_offsets_match": matches == len(records),
        "invalid_payload_ranges": 0,
        "overlap_pairs": len(overlap_pairs),
        "candidate_table_intersections": len(table_intersections),
        "packed_size_zero_records": sum(r.packed_size == 0 for r in records),
        "raw_size_nonzero_records": sum(r.raw_size != 0 for r in records),
        "records_preview": [asdict(record) for record in records[:show]],
        "mode": "READ_ONLY_PREFLIGHT_NO_EXTRACTION_NO_DECOMPRESSION",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--show", type=int, default=12)
    parser.add_argument("--max-rows", type=int, default=100_000)
    parser.add_argument("--require-all-matches", action="store_true")
    parser.add_argument("--json", dest="json_path", type=pathlib.Path)
    args = parser.parse_args()
    if not 0 <= args.show <= 1000:
        parser.error("--show must be between 0 and 1000")
    try:
        result = inspect(
            args.archive.expanduser(), args.sidecar.expanduser(),
            args.show, args.max_rows, args.require_all_matches
        )
    except (OSError, PreflightError) as exc:
        print(f"COMMUNITY_BIGNX_PREFLIGHT_REJECTED\t{exc}")
        return 2
    output = json.dumps(result, indent=2, sort_keys=True)
    print(output)
    if args.json_path:
        report_path = args.json_path.expanduser()
        report_path.write_text(output + "\n", encoding="utf-8")
        print(f"REPORT_WRITTEN\t{report_path}")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
