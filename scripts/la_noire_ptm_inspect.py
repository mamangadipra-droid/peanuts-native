#!/usr/bin/env python3
"""Bounds-checked, read-only inspection of L.A. Noire PTM (#ptM) headers.

This is not a .big.nx or chunkpack decompressor. It inspects an extracted PTM
member only, validates the documented header/table layout, and reports pointer
locations without following them into payload data.
"""
from __future__ import annotations

import argparse
import pathlib
import struct
import sys

MAGIC = b"ptM#"
HEADER_SIZE = 0x0C
MAX_POINTERS = 1_000_000


class FormatError(ValueError):
    pass


def read_u16(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise FormatError(f"u16 out of bounds at 0x{offset:x}")
    return struct.unpack_from("<H", data, offset)[0]


def read_u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise FormatError(f"u32 out of bounds at 0x{offset:x}")
    return struct.unpack_from("<I", data, offset)[0]


def inspect_ptm(data: bytes) -> dict:
    if len(data) < HEADER_SIZE:
        raise FormatError(f"truncated header: {len(data)} bytes")
    if data[:4] != MAGIC:
        raise FormatError(f"bad magic: {data[:4].hex()}")

    version = read_u32(data, 4)
    main_block = read_u32(data, 8)
    if version != 7:
        raise FormatError(f"unsupported PTM version: {version}")
    if main_block < HEADER_SIZE or main_block > len(data):
        raise FormatError(
            f"main block pointer out of bounds: 0x{main_block:x} "
            f"(file size 0x{len(data):x})"
        )

    # A main-block offset equal to the first table byte means there are no
    # pointer-list blocks in this member.
    if main_block == HEADER_SIZE:
        return {
            "file_size": len(data),
            "version": version,
            "main_block_offset": main_block,
            "pointer_block_count": 0,
            "pointer_entries": 0,
            "blocks": [],
            "data_bytes_after_main_block": len(data) - main_block,
        }

    cursor = HEADER_SIZE
    pointer_count = 0
    blocks = []
    while True:
        count = read_u16(data, cursor)
        entries_start = cursor + 2
        if count > MAX_POINTERS:
            raise FormatError(f"pointer block count too large: {count}")
        block_end = entries_start
        # Entries are variable-width. A set high bit means a 32-bit encoded
        # relative pointer; otherwise a 16-bit delta.
        for _ in range(count):
            value = read_u16(data, block_end)
            if value & 0x8000:
                read_u32(data, block_end)
                block_end += 4
            else:
                block_end += 2
            if block_end > main_block:
                raise FormatError("pointer table crosses main data block")
        block_end += (block_end & 2)
        if block_end + 6 >= main_block:
            blocks.append({"offset": cursor, "count": count, "end": block_end})
            pointer_count += count
            break

        block_type = read_u32(data, block_end)
        # Next pointer block starts after the 4-byte block type, with its
        # following 16-bit count.
        blocks.append({
            "offset": cursor,
            "count": count,
            "end": block_end,
            "type": block_type,
        })
        pointer_count += count
        cursor = block_end + 4
        if cursor + 2 > main_block:
            raise FormatError("next pointer block count is out of bounds")
        if len(blocks) > MAX_POINTERS:
            raise FormatError("too many pointer blocks")

    return {
        "file_size": len(data),
        "version": version,
        "main_block_offset": main_block,
        "pointer_block_count": len(blocks),
        "pointer_entries": pointer_count,
        "blocks": blocks,
        "data_bytes_after_main_block": len(data) - main_block,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("member", type=pathlib.Path, help="extracted PTM member file")
    args = parser.parse_args()
    path = args.member.expanduser()
    if not path.is_file():
        parser.error(f"not a file: {path}")
    data = path.read_bytes()
    try:
        result = inspect_ptm(data)
    except FormatError as exc:
        print(f"PTM_REJECTED\t{exc}")
        return 2

    print("L.A. NOIRE PTM HEADER INSPECTION — READ ONLY")
    print(f"file\t{path}")
    print(f"file_size\t{result['file_size']}")
    print(f"magic\t{MAGIC.decode('ascii')}")
    print(f"version\t{result['version']}")
    print(f"main_block_offset\t0x{result['main_block_offset']:x}")
    print(f"pointer_blocks\t{result['pointer_block_count']}")
    print(f"pointer_entries\t{result['pointer_entries']}")
    print(f"data_bytes_after_main_block\t{result['data_bytes_after_main_block']}")
    for i, block in enumerate(result["blocks"]):
        kind = f"\ttype=0x{block['type']:08x}" if "type" in block else ""
        print(
            f"BLOCK\t{i}\toffset=0x{block['offset']:x}"
            f"\tcount={block['count']}\tend=0x{block['end']:x}{kind}"
        )
    print("LIMITATION\tPointer targets are not followed; no payload is extracted or decoded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
