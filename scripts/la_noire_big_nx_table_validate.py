#!/usr/bin/env python3
"""Read-only validator for the documented L.A. Noire Switch .big.nx trailer table.

The upstream unpacker writes files and uses NumPy/Python-2-era assumptions. This
helper never extracts members: it validates trailer-derived table geometry,
walks records backward, checks every read/range against EOF, and optionally
compares derived member offsets with a companion .offsets.txt sidecar.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import struct
from dataclasses import dataclass

RECORD_SIZE = 0x14
TRAILER_SIZE = 4
ALIGNMENT = 0x10
ROW_RE = re.compile(r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:")


@dataclass(frozen=True)
class Record:
    index: int
    table_record_offset: int
    data_offset: int
    packed_size: int
    raw_size: int
    sidecar_offset: int | None
    matches_sidecar: bool | None


class FormatError(ValueError):
    pass


def parse_sidecar(path: pathlib.Path) -> list[int]:
    offsets: list[int] = []
    if not path.is_file():
        raise FormatError(f"sidecar not found: {path}")
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            match = ROW_RE.match(line)
            if not match:
                continue
            raw = match.group("offset")
            offsets.append(int(raw, 16) if raw.lower().startswith("0x") else int(raw))
    return offsets


def inspect_archive(path: pathlib.Path, sidecar: pathlib.Path | None = None,
                    max_records: int = 2_000_000) -> tuple[dict, list[Record]]:
    size = path.stat().st_size
    if size < 16:
        raise FormatError(f"archive too small: {size} bytes")

    with path.open("rb") as stream:
        stream.seek(size - TRAILER_SIZE)
        trailer_bytes = stream.read(TRAILER_SIZE)
        if len(trailer_bytes) != TRAILER_SIZE:
            raise FormatError("short trailer read")
        table_offset = struct.unpack("<I", trailer_bytes)[0]

        # The upstream script reads three trailer-adjacent fields:
        # table start = trailer_value - 0xC; first record offset = trailer_value - 0xC;
        # first size fields begin 0x10 before trailer and records step back 0x14.
        # Upstream offsets count down from the table pointer: the record
        # fields are packed-size, raw-size, and page-offset at -0x10/-0x0C/-0x08,
        # with the record start at table_pointer - 0x14.
        first_table_offset = table_offset - RECORD_SIZE
        first_packed_size_field = first_table_offset
        first_raw_size_field = first_table_offset + 0x04
        first_data_offset_field = first_table_offset + 0x08

        if table_offset < RECORD_SIZE or table_offset > size - TRAILER_SIZE:
            raise FormatError(f"trailer table pointer out of bounds: 0x{table_offset:x}")
        table_start = table_offset - 0x0C
        if table_start < 0 or table_start > size - 4:
            raise FormatError("derived table start is outside archive")
        if first_packed_size_field < 0 or first_data_offset_field + 4 > size:
            raise FormatError("derived first record fields are outside archive")

        side_offsets = parse_sidecar(sidecar) if sidecar else None
        records: list[Record] = []
        packed_field = first_packed_size_field
        raw_field = first_raw_size_field
        data_field = first_data_offset_field
        record_index = 0

        while packed_field >= 0 and packed_field >= table_start:
            if raw_field + 4 > size or data_field + 4 > size:
                raise FormatError(f"record #{record_index} fields run past EOF")
            if packed_field + 0x0C > size:
                raise FormatError(f"record #{record_index} fields are not fully present")
            if record_index >= max_records:
                raise FormatError(f"record count exceeds safety cap ({max_records})")

            stream.seek(packed_field)
            packed_blob = stream.read(4)
            stream.seek(raw_field)
            raw_blob = stream.read(4)
            stream.seek(data_field)
            data_blob = stream.read(4)
            if len(packed_blob) != 4 or len(raw_blob) != 4 or len(data_blob) != 4:
                raise FormatError(f"truncated table record #{record_index}")

            packed_size = struct.unpack("<I", packed_blob)[0]
            raw_size = struct.unpack("<I", raw_blob)[0]
            page_offset = struct.unpack("<I", data_blob)[0]
            member_offset = page_offset * ALIGNMENT

            if member_offset > size or packed_size > size - member_offset:
                raise FormatError(
                    f"record #{record_index} data range outside archive: "
                    f"offset=0x{member_offset:x} packed={packed_size} size={size}"
                )
            if raw_size and raw_size > size - member_offset - packed_size:
                raise FormatError(
                    f"record #{record_index} raw range outside archive: "
                    f"offset=0x{member_offset + packed_size:x} raw={raw_size} size={size}"
                )

            side_offset = side_offsets[record_index] if side_offsets and record_index < len(side_offsets) else None
            matches = (member_offset == side_offset) if side_offset is not None else None
            records.append(Record(
                record_index, packed_field, member_offset, packed_size, raw_size,
                side_offset, matches,
            ))

            record_index += 1
            packed_field -= RECORD_SIZE
            raw_field -= RECORD_SIZE
            data_field -= RECORD_SIZE

    if side_offsets is not None and len(side_offsets) != len(records):
        raise FormatError(
            f"sidecar row count mismatch: sidecar={len(side_offsets)} records={len(records)}"
        )

    match_count = sum(1 for r in records if r.matches_sidecar is True)
    mismatch_count = sum(1 for r in records if r.matches_sidecar is False)
    report = {
        "archive_size": size,
        "table_pointer": table_offset,
        "first_record_field_offset": first_table_offset,
        "record_count": len(records),
        "sidecar_count": len(side_offsets) if side_offsets is not None else None,
        "sidecar_matches": match_count,
        "sidecar_mismatches": mismatch_count,
        "sidecar_checked": side_offsets is not None,
    }
    return report, records


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", type=pathlib.Path,
                    help="matching archive.offsets.txt; comparison only")
    ap.add_argument("--show", type=int, default=8,
                    help="number of first records to print (default: 8)")
    args = ap.parse_args()
    archive = args.archive.expanduser()
    if not archive.is_file():
        ap.error(f"not a file: {archive}")
    if args.show < 0 or args.show > 1000:
        ap.error("--show must be between 0 and 1000")

    try:
        report, records = inspect_archive(archive, args.sidecar)
    except (OSError, FormatError) as exc:
        print(f"BIG_NX_REJECTED\t{exc}")
        return 2

    print("L.A. NOIRE BIG.NX TABLE VALIDATION — READ ONLY")
    print(f"archive\t{archive}")
    print(f"archive_size\t{report['archive_size']}")
    print(f"table_pointer\t0x{report['table_pointer']:x}")
    print(f"record_count\t{report['record_count']}")
    if report["sidecar_checked"]:
        print(f"sidecar_rows\t{report['sidecar_count']}")
        print(f"sidecar_matches\t{report['sidecar_matches']}")
        print(f"sidecar_mismatches\t{report['sidecar_mismatches']}")
    for record in records[:args.show]:
        print(
            f"RECORD\t{record.index}\tdata_offset=0x{record.data_offset:x}"
            f"\tpacked_size={record.packed_size}\traw_size={record.raw_size}"
            f"\ttable_offset=0x{record.table_record_offset:x}"
            f"\tsidecar_offset={record.sidecar_offset}"
            f"\tmatch={record.matches_sidecar}"
        )
    print("LIMITATION\tNo members are extracted; offset agreement does not validate inner chunk formats.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
