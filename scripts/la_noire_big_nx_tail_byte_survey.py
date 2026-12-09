#!/usr/bin/env python3
"""Read-only, fixed-window survey of the populated.bd BIG.NX tail region.

This is a neutral byte-layout diagnostic, not a BIG.NX table parser. It reports
raw fixed windows around the observed final u32 and descriptive aligned-word
statistics. It never searches arbitrary strides, follows numeric values,
infers record boundaries or lengths, extracts/decompresses payloads, or writes
to the archive.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import struct
from collections import Counter

DEFAULT_TAIL = 0x11A50
MAX_TAIL = 0x40000
MAX_WINDOW = 0x100
MAX_WINDOWS = 16


def summarize_words(data: bytes, width: int, endian: str) -> dict:
    usable = len(data) - (len(data) % width)
    code = {2: "H", 4: "I", 8: "Q"}[width]
    values = [item[0] for item in struct.iter_unpack(endian + code, data[:usable])]
    deltas = [b - a for a, b in zip(values, values[1:])]
    return {
        "count": len(values),
        "unique": len(set(values)),
        "zero": sum(value == 0 for value in values),
        "increasing": sum(delta > 0 for delta in deltas),
        "decreasing": sum(delta < 0 for delta in deltas),
        "equal": sum(delta == 0 for delta in deltas),
        "top": Counter(values).most_common(6),
    }


def hexdump(data: bytes, base: int) -> str:
    lines = []
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        lines.append(f"  +0x{offset:04x} (0x{base + offset:x})  " +
                     " ".join(f"{byte:02x}" for byte in chunk))
    return "\n".join(lines)


def read_window(stream, archive_size: int, start: int, length: int) -> bytes:
    if start < 0 or length <= 0 or start > archive_size or length > archive_size - start:
        raise ValueError(f"window out of bounds: start=0x{start:x} length=0x{length:x}")
    stream.seek(start)
    data = stream.read(length)
    if len(data) != length:
        raise OSError(f"short read at 0x{start:x}: expected {length}, got {len(data)}")
    return data


def parse_int(value: str) -> int:
    return int(value, 0)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--tail-size", type=parse_int, default=DEFAULT_TAIL)
    ap.add_argument("--window", type=parse_int, default=0x80)
    ap.add_argument("--windows", type=int, default=8,
                    help="fixed windows evenly spaced through selected tail region (1..16)")
    ap.add_argument("--trailer-radius", type=parse_int, default=0x80,
                    help="fixed bytes shown immediately before the final u32")
    args = ap.parse_args()

    archive = args.archive.expanduser()
    if not archive.is_file():
        ap.error(f"not a file: {archive}")
    size = archive.stat().st_size
    if not 4 <= args.tail_size <= min(size, MAX_TAIL):
        ap.error(f"--tail-size must be 4..0x{min(size, MAX_TAIL):x}")
    if not 0x10 <= args.window <= MAX_WINDOW:
        ap.error("--window must be 0x10..0x100")
    if not 1 <= args.windows <= MAX_WINDOWS:
        ap.error("--windows must be 1..16")
    if not 0x10 <= args.trailer_radius <= MAX_WINDOW:
        ap.error("--trailer-radius must be 0x10..0x100")

    region_start = size - args.tail_size
    last_u32_start = size - 4
    final_u32 = struct.unpack("<I", read_window(
        archive.open("rb"), size, last_u32_start, 4
    ))[0]

    print("LA_NOIRE_BIG_NX_TAIL_BYTE_SURVEY_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"TAIL_REGION_START\t0x{region_start:x}")
    print(f"TAIL_REGION_BYTES\t{args.tail_size}")
    print(f"FINAL_U32_LE\t0x{final_u32:x}")
    print(f"WINDOW_BYTES\t{args.window}")
    print(f"WINDOWS_SELECTED\t{args.windows}")

    with archive.open("rb") as stream:
        # Evenly distribute starts across the bounded tail region. The final
        # window is anchored before the four-byte trailer to preserve context.
        latest_start = max(region_start, size - 4 - args.window)
        if args.windows == 1:
            starts = [latest_start]
        else:
            span = latest_start - region_start
            starts = sorted({region_start + (span * i // (args.windows - 1))
                             for i in range(args.windows - 1)} | {latest_start})
        for index, start in enumerate(starts, 1):
            data = read_window(stream, size, start, min(args.window, size - start))
            print(f"\nWINDOW {index} START=0x{start:x} BYTES={len(data)}")
            print(f"SHA256\t{hashlib.sha256(data).hexdigest()}")
            for width in (2, 4, 8):
                print(f"LE_U{width * 8}\t{summarize_words(data, width, '<')}")
            print(hexdump(data, start))

        trailer_start = size - 4
        trailer_window_start = max(region_start, trailer_start - args.trailer_radius)
        trailer_data = read_window(
            stream, size, trailer_window_start, trailer_start - trailer_window_start
        )
        print(f"\nPRE_TRAILER_CONTEXT START=0x{trailer_window_start:x} "
              f"BYTES={len(trailer_data)}")
        print(f"SHA256\t{hashlib.sha256(trailer_data).hexdigest()}")
        print(hexdump(trailer_data, trailer_window_start))

        final4 = read_window(stream, size, trailer_start, 4)
        print(f"\nTRAILER_BYTES\t{final4.hex()}")
    print("LIMITATION\tStatistics describe fixed bytes only; no field semantics, table stride, offsets, sizes, or codec inferred.")
    print("LIMITATION\tNo member values followed; no extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
