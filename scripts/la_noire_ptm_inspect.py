#!/usr/bin/env python3
"""Bounds-checked, read-only inspection of L.A. Noire PTM (#ptM) headers.

This is not a .big.nx or chunkpack decompressor. It parses the PTM v7 header
and pointer-table framing from an extracted PTM sample. Raw pointer encodings
are reported for format research; target addresses are deliberately not
followed or dereferenced.
"""
from __future__ import annotations

import argparse
import pathlib
import struct

MAGIC = b"ptM#"
HEADER_SIZE = 0x0C
MAX_POINTERS = 1_000_000
MAX_BLOCKS = 4096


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

    if main_block == HEADER_SIZE:
        return {
            "file_size": len(data),
            "version": version,
            "main_block_offset": main_block,
            "pointer_block_count": 0,
            "pointer_entries": 0,
            "blocks": [],
            "data_bytes_after_main_block": len(data) - main_block,
            "table_bytes": 0,
            "raw_16_entries": 0,
            "raw_32_entries": 0,
        }

    cursor = HEADER_SIZE
    pointer_count = 0
    raw_16_count = 0
    raw_32_count = 0
    blocks = []
    visited_cursors = set()

    while True:
        if cursor in visited_cursors:
            raise FormatError(f"pointer table cycle at 0x{cursor:x}")
        visited_cursors.add(cursor)
        if cursor + 2 > main_block:
            raise FormatError(f"pointer block count outside table at 0x{cursor:x}")
        count = read_u16(data, cursor)
        if count > MAX_POINTERS or pointer_count + count > MAX_POINTERS:
            raise FormatError(f"pointer count exceeds safety limit: {count}")

        entries_start = cursor + 2
        block_end = entries_start
        entries = []
        for entry_index in range(count):
            value = read_u16(data, block_end)
            if value & 0x8000:
                encoded = read_u32(data, block_end)
                entries.append({
                    "index": entry_index,
                    "offset": block_end,
                    "width": 4,
                    "encoding": "u32_high_bit",
                    "raw": encoded,
                })
                raw_32_count += 1
                block_end += 4
            else:
                entries.append({
                    "index": entry_index,
                    "offset": block_end,
                    "width": 2,
                    "encoding": "u16_delta_candidate",
                    "raw": value,
                })
                raw_16_count += 1
                block_end += 2
            if block_end > main_block:
                raise FormatError("pointer table crosses main data block")

        padding = block_end & 2
        block_end += padding
        if block_end > main_block:
            raise FormatError("pointer table alignment crosses main data block")

        # The last block ends immediately before main_block. Earlier blocks
        # have a 32-bit type tag followed by the next block's u16 count.
        if block_end == main_block:
            blocks.append({
                "offset": cursor,
                "count": count,
                "entries_start": entries_start,
                "end": block_end,
                "padding": padding,
                "entries": entries,
                "type": None,
            })
            pointer_count += count
            break

        if block_end + 6 > main_block:
            raise FormatError(
                f"partial block footer before main data: 0x{block_end:x}"
            )
        block_type = read_u32(data, block_end)
        blocks.append({
            "offset": cursor,
            "count": count,
            "entries_start": entries_start,
            "end": block_end,
            "padding": padding,
            "entries": entries,
            "type": block_type,
        })
        pointer_count += count
        cursor = block_end + 4
        if len(blocks) >= MAX_BLOCKS:
            raise FormatError(f"pointer block count exceeds safety limit: {MAX_BLOCKS}")

    return {
        "file_size": len(data),
        "version": version,
        "main_block_offset": main_block,
        "pointer_block_count": len(blocks),
        "pointer_entries": pointer_count,
        "blocks": blocks,
        "data_bytes_after_main_block": len(data) - main_block,
        "table_bytes": main_block - HEADER_SIZE,
        "raw_16_entries": raw_16_count,
        "raw_32_entries": raw_32_count,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("member", type=pathlib.Path, help="extracted PTM sample file")
    parser.add_argument(
        "--show-entries",
        type=int,
        default=0,
        help="print up to N raw pointer encodings per block (0 disables)",
    )
    args = parser.parse_args()
    if not 0 <= args.show_entries <= 4096:
        parser.error("--show-entries must be between 0 and 4096")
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
    print(f"table_bytes\t{result['table_bytes']}")
    print(f"raw_u16_entries\t{result['raw_16_entries']}")
    print(f"raw_u32_entries\t{result['raw_32_entries']}")
    print(f"data_bytes_after_main_block\t{result['data_bytes_after_main_block']}")
    for i, block in enumerate(result["blocks"]):
        kind = f"\ttype=0x{block['type']:08x}" if block["type"] is not None else "\ttype=terminal"
        print(
            f"BLOCK\t{i}\toffset=0x{block['offset']:x}"
            f"\tentries=0x{block['entries_start']:x}\tcount={block['count']}"
            f"\tend=0x{block['end']:x}\tpadding={block['padding']}{kind}"
        )
        for entry in block["entries"][:args.show_entries]:
            print(
                f"  ENTRY\t{entry['index']}\tat=0x{entry['offset']:x}"
                f"\twidth={entry['width']}\tencoding={entry['encoding']}"
                f"\traw=0x{entry['raw']:0{entry['width'] * 2}x}"
            )
    print("LIMITATION\tRaw encodings only; pointer targets are not interpreted or followed.")
    print("LIMITATION\tSample boundaries are not proven resource boundaries; no payload is decoded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
