#!/usr/bin/env python3
"""Read-only PTM v7 block-cursor report.

Mirrors the current inspector's bounded cursor arithmetic and exposes raw
count/footer/alignment bytes. It does not assign pointer semantics, follow
targets, infer resource boundaries, or decode payloads.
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


def u16(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise FormatError(f"u16 out of bounds at 0x{offset:x}")
    return struct.unpack_from("<H", data, offset)[0]


def u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise FormatError(f"u32 out of bounds at 0x{offset:x}")
    return struct.unpack_from("<I", data, offset)[0]


def inspect_structure(data: bytes) -> dict:
    if len(data) < HEADER_SIZE:
        raise FormatError(f"truncated header: {len(data)} bytes")
    if data[:4] != MAGIC:
        raise FormatError(f"bad magic: {data[:4].hex()}")
    version = u32(data, 4)
    main = u32(data, 8)
    if version != 7:
        raise FormatError(f"unsupported PTM version: {version}")
    if main < HEADER_SIZE or main > len(data):
        raise FormatError(f"main offset out of bounds: 0x{main:x}")
    if main == HEADER_SIZE:
        return {"version": version, "main": main, "blocks": [], "total_entries": 0}

    cursor = HEADER_SIZE
    total_entries = 0
    blocks = []
    seen = set()

    while True:
        if cursor in seen:
            raise FormatError(f"cursor cycle at 0x{cursor:x}")
        seen.add(cursor)
        count = u16(data, cursor)
        if count > MAX_POINTERS or total_entries + count > MAX_POINTERS:
            raise FormatError(f"pointer count exceeds safety limit: {count}")

        entries_start = cursor + 2
        pos = entries_start
        entry_offsets = []
        for _ in range(count):
            prefix = u16(data, pos)
            width = 4 if prefix & 0x8000 else 2
            if pos + width > main:
                raise FormatError(f"entry crosses main block at 0x{pos:x}")
            entry_offsets.append((pos, width))
            pos += width

        entries_end = pos
        padding = entries_end & 2
        aligned_end = entries_end + padding
        if aligned_end > main:
            raise FormatError("alignment crosses main block")

        block = {
            "index": len(blocks),
            "count_offset": cursor,
            "count": count,
            "entries_start": entries_start,
            "entries_end": entries_end,
            "padding": padding,
            "aligned_end": aligned_end,
            "terminal": aligned_end == main,
            "entry_offsets": entry_offsets,
            "footer_offset": None,
            "footer_raw": None,
            "footer_type": None,
        }

        if block["terminal"]:
            blocks.append(block)
            total_entries += count
            break

        if aligned_end + 6 > main:
            raise FormatError(f"partial block footer before main data: 0x{aligned_end:x}")

        block["footer_offset"] = aligned_end
        block["footer_raw"] = data[aligned_end:aligned_end + 4]
        block["footer_type"] = u32(data, aligned_end)
        blocks.append(block)
        total_entries += count
        cursor = aligned_end + 4
        if len(blocks) >= MAX_BLOCKS:
            raise FormatError(f"block count exceeds safety limit: {MAX_BLOCKS}")

    return {"version": version, "main": main, "blocks": blocks, "total_entries": total_entries}


def report(path: pathlib.Path, tail_u16: int, main_bytes: int) -> None:
    data = path.read_bytes()
    result = inspect_structure(data)
    main = result["main"]
    print(f"\n=== {path.name} ===")
    print(f"FILE_SIZE=0x{len(data):x} VERSION={result['version']} MAIN=0x{main:x}")
    for block in result["blocks"]:
        raw_count = data[block["count_offset"]:block["count_offset"] + 2]
        print(
            f"BLOCK[{block['index']}] COUNT_AT=0x{block['count_offset']:x} "
            f"COUNT={block['count']} COUNT_RAW={raw_count.hex(' ')} "
            f"ENTRIES=0x{block['entries_start']:x}..0x{block['entries_end']:x} "
            f"PADDING={block['padding']} ALIGNED_END=0x{block['aligned_end']:x} "
            f"TERMINAL={block['terminal']}"
        )
        if block["footer_offset"] is not None:
            print(
                f"  FOOTER_AT=0x{block['footer_offset']:x} "
                f"RAW={block['footer_raw'].hex(' ')} "
                f"TYPE_U32=0x{block['footer_type']:08x}"
            )
        if tail_u16:
            selected = block["entry_offsets"][-tail_u16:]
            for index, (offset, width) in enumerate(selected):
                raw = data[offset:offset + width]
                if width == 2:
                    print(f"  TAIL_U16_AT=0x{offset:x} VALUE=0x{u16(data, offset):04x}")
                else:
                    print(f"  TAIL_U32_AT=0x{offset:x} RAW={raw.hex(' ')}")
        if block["padding"]:
            start, end = block["entries_end"], block["aligned_end"]
            print(f"  ALIGN_BYTES=0x{start:x}..0x{end:x} RAW={data[start:end].hex(' ')}")
    end = min(len(data), main + main_bytes)
    print(f"MAIN_PREFIX=0x{main:x}..0x{end:x} RAW={data[main:end].hex(' ')}")
    print("LIMITATION: current-inspector cursor model only; no pointer targets or payloads decoded.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", nargs="+", type=pathlib.Path)
    parser.add_argument("--tail-u16", type=int, default=0,
                        help="print up to N final declared entries per block")
    parser.add_argument("--main-bytes", type=int, default=16)
    args = parser.parse_args()
    if not 0 <= args.tail_u16 <= 64:
        parser.error("--tail-u16 must be 0..64")
    if not 0 <= args.main_bytes <= 256:
        parser.error("--main-bytes must be 0..256")
    for path in args.samples:
        if not path.is_file():
            parser.exit(2, f"ERROR: not a file: {path}\n")
        try:
            report(path, args.tail_u16, args.main_bytes)
        except (OSError, FormatError) as exc:
            print(f"PTM_REJECTED {path}: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
