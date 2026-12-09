#!/usr/bin/env python3
"""Bounds-checked, read-only inspection of L.A. Noire PTM (#ptM) headers.

Accepts either an already extracted PTM sample or a fixed-size read-only
window from a BIG.NX archive at a sidecar offset. Archive mode never follows
the PTM main-block pointer beyond the supplied window and never extracts,
decompresses, or writes bytes. A pointer outside the window is reported as
incomplete evidence rather than treated as a valid full PTM sample.
"""
from __future__ import annotations

import argparse
import pathlib
import struct
import sys

MAGIC = b"ptM#"
HEADER_SIZE = 0x0C
MAX_POINTERS = 1_000_000
MAX_BLOCKS = 4096
MAX_ARCHIVE_WINDOW = 0x10000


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


def decode_pointer_entry(data: bytes, offset: int) -> tuple[int, int, str]:
    """Read one encoded pointer candidate without interpreting its target."""
    prefix = read_u16(data, offset)
    if prefix & 0x8000:
        return read_u32(data, offset), 4, "u32_high_bit"
    return prefix, 2, "u16_delta_candidate"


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
            f"main block pointer outside supplied sample: 0x{main_block:x} "
            f"(sample size 0x{len(data):x}); larger bounded sample required"
        )

    if main_block == HEADER_SIZE:
        return {
            "file_size": len(data), "version": version,
            "main_block_offset": main_block, "pointer_block_count": 0,
            "pointer_entries": 0, "blocks": [],
            "data_bytes_after_main_block": len(data) - main_block,
            "table_bytes": 0, "raw_16_entries": 0, "raw_32_entries": 0,
        }

    cursor = HEADER_SIZE
    pointer_count = raw_16_count = raw_32_count = 0
    blocks = []
    visited_cursors = set()
    pending_count = None

    while True:
        if cursor in visited_cursors:
            raise FormatError(f"pointer table cycle at 0x{cursor:x}")
        visited_cursors.add(cursor)
        if cursor + 2 > main_block:
            raise FormatError(f"pointer block count outside table at 0x{cursor:x}")
        count = pending_count if pending_count is not None else read_u16(data, cursor)
        pending_count = None
        if count > MAX_POINTERS or pointer_count + count > MAX_POINTERS:
            raise FormatError(f"pointer count exceeds safety limit: {count}")

        entries_start = cursor + 2
        block_end = entries_start
        entries = []
        for entry_index in range(count):
            raw_value, width, encoding = decode_pointer_entry(data, block_end)
            entries.append({
                "index": entry_index, "offset": block_end,
                "width": width, "encoding": encoding, "raw": raw_value,
            })
            if width == 4:
                raw_32_count += 1
            else:
                raw_16_count += 1
            block_end += width
            if block_end > main_block:
                raise FormatError("pointer table crosses main data block")

        padding = block_end & 2
        block_end += padding
        if block_end > main_block:
            raise FormatError("pointer table alignment crosses main data block")

        if block_end == main_block:
            blocks.append({
                "offset": cursor, "count": count,
                "entries_start": entries_start, "end": block_end,
                "padding": padding, "entries": entries, "type": None,
            })
            pointer_count += count
            break

        # The only footer bytes required by this cursor model are the four
        # bytes of the block type. The old +6 guard rejected valid four-byte
        # footers when the next count word begins close to main_block.
        if block_end + 4 > main_block:
            raise FormatError(f"partial block type footer before main data: 0x{block_end:x}")
        block_type = read_u32(data, block_end)
        next_cursor = block_end + 4
        if next_cursor + 2 > main_block:
            raise FormatError(
                f"partial next block count before main data: 0x{next_cursor:x}"
            )
        # Validate the next count now; the next loop will consume this
        # count field as its own block header.
        next_count = read_u16(data, next_cursor)
        if next_count > MAX_POINTERS or pointer_count + next_count > MAX_POINTERS:
            raise FormatError(f"pointer count exceeds safety limit: {next_count}")
        pending_count = next_count
        blocks.append({
            "offset": cursor, "count": count,
            "entries_start": entries_start, "end": block_end,
            "padding": padding, "entries": entries, "type": block_type,
        })
        pointer_count += count
        cursor = next_cursor
        if len(blocks) >= MAX_BLOCKS:
            raise FormatError(f"pointer block count exceeds safety limit: {MAX_BLOCKS}")

    return {
        "file_size": len(data), "version": version,
        "main_block_offset": main_block, "pointer_block_count": len(blocks),
        "pointer_entries": pointer_count, "blocks": blocks,
        "data_bytes_after_main_block": len(data) - main_block,
        "table_bytes": main_block - HEADER_SIZE,
        "raw_16_entries": raw_16_count, "raw_32_entries": raw_32_count,
    }


def summarize_pointer_values(values: list[int]) -> dict:
    from collections import Counter
    if not values:
        return {
            "count": 0, "unique": 0, "min": None, "max": None,
            "duplicates": 0, "top_values": [], "modulo_16": {},
            "modulo_256": {}, "adjacent_equal": 0, "runs": [],
            "adjacent_deltas": [],
        }
    counts = Counter(values)
    runs = []
    run_value, run_length = values[0], 1
    for value in values[1:]:
        if value == run_value:
            run_length += 1
        else:
            runs.append((run_value, run_length))
            run_value, run_length = value, 1
    runs.append((run_value, run_length))
    deltas = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    return {
        "count": len(values), "unique": len(counts), "min": min(values),
        "max": max(values), "duplicates": len(values) - len(counts),
        "top_values": counts.most_common(20),
        "modulo_16": dict(sorted(Counter(v % 16 for v in values).items())),
        "modulo_256": dict(sorted(Counter(v % 256 for v in values).items())),
        "adjacent_equal": sum(a == b for a, b in zip(values, values[1:])),
        "runs": runs, "adjacent_deltas": deltas,
    }


def load_archive_window(archive: pathlib.Path, offset: int, window: int) -> bytes:
    size = archive.stat().st_size
    if offset < 0 or offset > size or window > size - offset:
        raise FormatError(
            f"requested window crosses archive EOF: offset=0x{offset:x} "
            f"window=0x{window:x} archive=0x{size:x}"
        )
    with archive.open("rb") as stream:
        stream.seek(offset)
        data = stream.read(window)
    if len(data) != window:
        raise OSError(f"short archive read at 0x{offset:x}")
    return data


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("member", nargs="?", type=pathlib.Path,
                        help="already extracted PTM sample")
    parser.add_argument("--archive", type=pathlib.Path,
                        help="read a fixed window directly from BIG.NX")
    parser.add_argument("--offset", type=lambda value: int(value, 0),
                        help="absolute archive offset; requires --archive")
    parser.add_argument("--window", type=lambda value: int(value, 0),
                        default=0x100,
                        help="fixed archive read window (default 0x100, max 0x10000)")
    parser.add_argument("--show-entries", type=int, default=0)
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args(argv)

    if args.archive:
        if args.member is not None or args.offset is None:
            parser.error("--archive requires --offset and cannot be combined with member")
        if not 0x0C <= args.window <= MAX_ARCHIVE_WINDOW:
            parser.error("--window must be 0x0c..0x10000")
        try:
            data = load_archive_window(args.archive.expanduser(), args.offset, args.window)
        except (OSError, FormatError) as exc:
            print(f"PTM_REJECTED\t{exc}")
            return 2
        source = f"{args.archive.expanduser()}@0x{args.offset:x}"
    else:
        if args.member is None or args.offset is not None:
            parser.error("provide member OR --archive with --offset")
        path = args.member.expanduser()
        if not path.is_file():
            parser.error(f"not a file: {path}")
        data = path.read_bytes()
        source = str(path)

    if not 0 <= args.show_entries <= 4096:
        parser.error("--show-entries must be between 0 and 4096")
    try:
        result = inspect_ptm(data)
    except FormatError as exc:
        print(f"PTM_REJECTED\t{exc}")
        print("LIMITATION\tNo bytes outside the supplied sample were read or followed.")
        return 2

    print("L.A. NOIRE PTM HEADER INSPECTION — READ ONLY")
    print(f"source\t{source}")
    print(f"sample_size\t{result['file_size']}")
    print(f"magic\t{MAGIC.decode('ascii')}")
    print(f"version\t{result['version']}")
    print(f"main_block_offset\t0x{result['main_block_offset']:x}")
    print(f"pointer_blocks\t{result['pointer_block_count']}")
    print(f"pointer_entries\t{result['pointer_entries']}")
    print(f"table_bytes\t{result['table_bytes']}")
    print(f"raw_u16_entries\t{result['raw_16_entries']}")
    print(f"raw_u32_entries\t{result['raw_32_entries']}")
    print(f"data_bytes_after_main_block_in_sample\t{result['data_bytes_after_main_block']}")
    for index, block in enumerate(result["blocks"]):
        kind = f"\ttype=0x{block['type']:08x}" if block["type"] is not None else "\ttype=terminal"
        print(
            f"BLOCK\t{index}\toffset=0x{block['offset']:x}"
            f"\tentries=0x{block['entries_start']:x}\tcount={block['count']}"
            f"\tend=0x{block['end']:x}\tpadding={block['padding']}{kind}"
        )
        for entry in block["entries"][:args.show_entries]:
            print(
                f"  ENTRY\t{entry['index']}\tat=0x{entry['offset']:x}"
                f"\twidth={entry['width']}\tencoding={entry['encoding']}"
                f"\traw=0x{entry['raw']:0{entry['width'] * 2}x}"
            )
    if args.stats:
        print("RAW_ENTRY_STATISTICS")
        all_values = []
        for index, block in enumerate(result["blocks"]):
            values = [entry["raw"] for entry in block["entries"]]
            all_values.extend(values)
            summary = summarize_pointer_values(values)
            print(
                f"STATS_BLOCK\t{index}\tcount={summary['count']}"
                f"\tunique={summary['unique']}\tduplicates={summary['duplicates']}"
                f"\tmin={summary['min']}\tmax={summary['max']}"
                f"\tadjacent_equal={summary['adjacent_equal']}"
            )
            print(f"  TOP_VALUES={summary['top_values']}")
            print(f"  MOD16={summary['modulo_16']}")
            print(f"  MOD256={summary['modulo_256']}")
        summary = summarize_pointer_values(all_values)
        print(
            f"STATS_ALL\tcount={summary['count']}\tunique={summary['unique']}"
            f"\tduplicates={summary['duplicates']}\tmin={summary['min']}"
            f"\tmax={summary['max']}\tadjacent_equal={summary['adjacent_equal']}"
        )
    print("LIMITATION\tPTM parser only; no parent container, payload codec, or resource boundary decoded.")
    print("LIMITATION\tIn archive mode the parser is confined to the explicit fixed window.")
    print("LIMITATION\tNo extraction, decompression, or writes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
