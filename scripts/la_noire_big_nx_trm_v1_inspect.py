#!/usr/bin/env python3
"""Bounded read-only validator for an embedded TRM# v1 container member.

This validates the TRM header and entry extents inside one BIG.NX member.
It does not extract nested entries, decompress, or write output.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
from dataclasses import asdict, dataclass

HEADER_SIZE = 0x18
ENTRY_SIZE = 0x0C
MAX_MEMBER_SIZE = 64 * 1024 * 1024
MAX_ENTRIES = 100_000


class TRMError(ValueError):
    """Malformed or out-of-bounds TRM member."""


@dataclass(frozen=True)
class TRMEntry:
    index: int
    name_hash: int
    size: int
    stored_offset: int
    resolved_offset: int
    end_offset: int


@dataclass(frozen=True)
class TRMManifest:
    magic: str
    version: int
    size1: int
    size2: int
    padding: int
    entry_count: int
    member_size: int
    entries_table_end: int
    entries: tuple[TRMEntry, ...]


def align_down_16(value: int) -> int:
    return value & ~0x0F


def resolve_entry_offset(stored: int, size1: int, member_size: int) -> int:
    """Apply the LANExtractor TRM v1 offset convention with checked arithmetic."""
    if stored % 0x10:
        base = size1 + stored
        if base > member_size:
            raise TRMError("relative entry offset exceeds member bound before alignment")
        resolved = align_down_16(base)
    else:
        resolved = stored
    if resolved < 0 or resolved > member_size:
        raise TRMError("resolved entry offset outside TRM member")
    return resolved


def parse_trm_v1(data: bytes, *, max_member_size: int = MAX_MEMBER_SIZE,
                 max_entries: int = MAX_ENTRIES) -> TRMManifest:
    if len(data) < HEADER_SIZE:
        raise TRMError("member shorter than 0x18-byte TRM header")
    if len(data) > max_member_size:
        raise TRMError(f"member exceeds configured cap {max_member_size}")
    if data[:4] != b"trM#":
        raise TRMError(f"unexpected magic {data[:4]!r}")
    version, size1, size2, padding, count = struct.unpack_from("<IIIII", data, 4)
    if version != 1:
        raise TRMError(f"unsupported TRM version {version}")
    if padding != 0:
        raise TRMError(f"TRM header padding must be zero, got 0x{padding:x}")
    if count > max_entries:
        raise TRMError(f"entry count exceeds cap {max_entries}")
    table_end = HEADER_SIZE + count * ENTRY_SIZE
    if table_end > len(data):
        raise TRMError("TRM entry table exceeds member boundary")

    # LANExtractor's field names size1/size2 describe archive layout values;
    # do not interpret them as byte lengths capped by the member length here.
    if not size1:
        raise TRMError("TRM size1 must be nonzero")
    entries = []
    extents = []
    for index in range(count):
        name_hash, entry_size, stored_offset = struct.unpack_from(
            "<III", data, HEADER_SIZE + index * ENTRY_SIZE
        )
        resolved = resolve_entry_offset(stored_offset, size1, len(data))
        if entry_size > len(data) - resolved:
            raise TRMError(f"entry {index} extent exceeds member boundary")
        end = resolved + entry_size
        if entry_size and resolved < table_end and end > 0:
            raise TRMError(f"entry {index} intersects TRM header/table")
        if entry_size:
            extents.append((resolved, end, index))
        entries.append(TRMEntry(index, name_hash, entry_size, stored_offset, resolved, end))
    extents.sort()
    previous_end = -1
    previous_index = -1
    for start, end, index in extents:
        if start < previous_end:
            raise TRMError(f"entry overlap between {previous_index} and {index}")
        if end > previous_end:
            previous_end, previous_index = end, index
    return TRMManifest("trM#", version, size1, size2, padding, count,
                       len(data), table_end, tuple(entries))


def _sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inspect_member(archive: pathlib.Path, *, offset: int, packed_size: int,
                   max_member_size: int = MAX_MEMBER_SIZE) -> dict:
    if not archive.is_file():
        raise TRMError(f"archive not found: {archive}")
    if offset < 0 or packed_size < HEADER_SIZE:
        raise TRMError("invalid member offset or packed size")
    if packed_size > max_member_size:
        raise TRMError(f"packed member exceeds cap {max_member_size}")
    archive_size = archive.stat().st_size
    if offset > archive_size or packed_size > archive_size - offset:
        raise TRMError("member packed extent outside archive")
    with archive.open("rb") as stream:
        stream.seek(offset)
        data = stream.read(packed_size)
    if len(data) != packed_size:
        raise TRMError("short member read")
    manifest = parse_trm_v1(data, max_member_size=max_member_size)
    return {
        "mode": "READ_ONLY_EMBEDDED_TRM_V1_STRUCTURE_VALIDATION_NO_EXTRACTION_NO_DECOMPRESSION",
        "archive_sha256": _sha256(archive),
        "archive_size": archive_size,
        "member_offset": offset,
        "member_packed_size": packed_size,
        "member_sha256": hashlib.sha256(data).hexdigest(),
        "manifest": asdict(manifest),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--offset", type=lambda x: int(x, 0), required=True)
    parser.add_argument("--packed-size", type=lambda x: int(x, 0), required=True)
    parser.add_argument("--max-member-size", type=int, default=MAX_MEMBER_SIZE)
    parser.add_argument("--json", type=pathlib.Path)
    args = parser.parse_args()
    if args.max_member_size < HEADER_SIZE:
        parser.error("--max-member-size must be at least 24")
    try:
        report = inspect_member(
            args.archive.expanduser(), offset=args.offset,
            packed_size=args.packed_size, max_member_size=args.max_member_size
        )
    except (OSError, ValueError, TRMError) as exc:
        print(f"TRM_V1_REJECTED\t{exc}")
        return 2
    rendered = json.dumps(report, indent=2, sort_keys=True)
    print(rendered)
    if args.json:
        destination = args.json.expanduser()
        if destination.exists():
            print(f"TRM_V1_REJECTED\trefusing to overwrite existing report: {destination}")
            return 2
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered + "\n", encoding="utf-8")
        print(f"REPORT_WRITTEN\t{destination}")
    print("DONE_TRM_V1_STRUCTURE_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
