#!/usr/bin/env python3
"""Read-only validator for the documented L.A. Noire Switch .big.nx trailer table.

The trailer's final u32 is a distance measured backward from EOF. The
Switch-specific upstream unpacker uses sidecar row count to walk 0x14-byte
records forward from EOF - trailer_distance + 0x0c. This helper validates those
fields and member ranges without extracting or writing any archive data.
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
    sidecar_offset: int
    matches_sidecar: bool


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
    if not offsets:
        raise FormatError("sidecar contains no parseable member offsets")
    return offsets


def inspect_archive(path: pathlib.Path, sidecar: pathlib.Path,
                    max_records: int = 2_000_000) -> tuple[dict, list[Record]]:
    size = path.stat().st_size
    if size < 16:
        raise FormatError(f"archive too small: {size} bytes")
    side_offsets = parse_sidecar(sidecar)
    if len(side_offsets) > max_records:
        raise FormatError(f"sidecar row count exceeds safety cap ({max_records})")

    with path.open("rb") as stream:
        stream.seek(size - TRAILER_SIZE)
        trailer_bytes = stream.read(TRAILER_SIZE)
        if len(trailer_bytes) != TRAILER_SIZE:
            raise FormatError("short trailer read")
        trailer_distance = struct.unpack("<I", trailer_bytes)[0]

        if trailer_distance < 0x0C or trailer_distance > size:
            raise FormatError(
                f"trailer distance out of bounds: 0x{trailer_distance:x} "
                f"(archive size 0x{size:x})"
            )

        # Upstream:
        # file_offset = trailer_distance - 0x0C
        # seek(-file_offset, EOF) -> first record's page offset field
        first_record = size - (trailer_distance - 0x0C)
        last_record_end = first_record + (len(side_offsets) - 1) * RECORD_SIZE + 0x0C
        trailer_start = size - TRAILER_SIZE
        if first_record < 0 or last_record_end > trailer_start:
            raise FormatError(
                f"sidecar describes table outside archive: first=0x{first_record:x} "
                f"end=0x{last_record_end:x} trailer=0x{trailer_start:x}"
            )

        records: list[Record] = []
        for index, sidecar_offset in enumerate(side_offsets):
            record_at = first_record + index * RECORD_SIZE
            stream.seek(record_at)
            fields = stream.read(12)
            if len(fields) != 12:
                raise FormatError(f"truncated table record #{index}")

            page_offset, packed_size, raw_size = struct.unpack("<3I", fields)
            member_offset = page_offset * ALIGNMENT
            if member_offset > size or packed_size > size - member_offset:
                raise FormatError(
                    f"record #{index} packed extent outside archive: "
                    f"offset=0x{member_offset:x} packed={packed_size} size={size}"
                )
            # raw_size is the declared decode length; it does not describe
            # a second byte extent adjacent to the packed archive payload.
            # The field itself is already u32, so it needs no wider-value guard.
            records.append(Record(
                index=index,
                table_record_offset=record_at,
                data_offset=member_offset,
                packed_size=packed_size,
                raw_size=raw_size,
                sidecar_offset=sidecar_offset,
                matches_sidecar=member_offset == sidecar_offset,
            ))

    matches = sum(record.matches_sidecar for record in records)
    report = {
        "archive_size": size,
        "trailer_distance": trailer_distance,
        "first_record_offset": first_record,
        "record_count": len(records),
        "sidecar_matches": matches,
        "sidecar_mismatches": len(records) - matches,
    }
    return report, records


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", type=pathlib.Path, required=True,
                    help="matching archive.offsets.txt; determines record count and names")
    ap.add_argument("--show", type=int, default=8,
                    help="number of first records to print (default: 8)")
    args = ap.parse_args()
    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    if not archive.is_file():
        ap.error(f"not a file: {archive}")
    if args.show < 0 or args.show > 1000:
        ap.error("--show must be between 0 and 1000")

    try:
        report, records = inspect_archive(archive, sidecar)
    except (OSError, FormatError) as exc:
        print(f"BIG_NX_REJECTED\t{exc}")
        return 2

    print("L.A. NOIRE BIG.NX TABLE VALIDATION — READ ONLY")
    print(f"archive\t{archive}")
    print(f"archive_size\t{report['archive_size']}")
    print(f"trailer_distance\t0x{report['trailer_distance']:x}")
    print(f"first_record_offset\t0x{report['first_record_offset']:x}")
    print(f"record_count\t{report['record_count']}")
    print(f"sidecar_matches\t{report['sidecar_matches']}")
    print(f"sidecar_mismatches\t{report['sidecar_mismatches']}")
    for record in records[:args.show]:
        print(
            f"RECORD\t{record.index}\ttable_offset=0x{record.table_record_offset:x}"
            f"\tdata_offset=0x{record.data_offset:x}\tpacked_size={record.packed_size}"
            f"\traw_size={record.raw_size}\tsidecar_offset={record.sidecar_offset}"
            f"\tmatch={record.matches_sidecar}"
        )
    print("LIMITATION\tNo members are extracted; offset agreement does not validate inner chunk formats.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


## Current real-archive evidence qualification — 2026-12-08

The trailer-table formula in this helper is documented from a Switch-specific unpacker and is confirmed by the user's prior successful full-row check on `props.big.nx` (5,606/5,606 offsets). It is **not** validated for `populated.bd.big.nx`.

For the supplied `populated.bd.big.nx` (8,472,138,912 bytes; 7,722 sidecar rows; trailer `0x11a50`), the helper's candidate record addresses produced mismatches on the first rows; a bounded search over the first 0x100 bytes after EOF-`0x11a50` tested strides 0x10, 0x14, 0x18 and 0x20 and found no candidate matching at least three sampled sidecar offsets. Treat this as an unresolved format/index-layout difference, not proof of corruption.

Do not use the validator's successful `props.big.nx` result as blanket validation of other `.big.nx` families. Keep per-archive format evidence separate. No extraction or decoder is implemented by this validator.
