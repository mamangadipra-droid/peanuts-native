#!/usr/bin/env python3
"""Read-only comparison of raw PTM prefix regions across sample files.

This diagnostic deliberately does not parse PTM pointer tables, assign
semantics to 16-bit words, decode payloads, or follow pointer targets. It
prints coordinate-preserving words, zero runs, and repeated byte motifs in
caller-selected bounded regions so candidate layouts can be compared without
changing the production PTM inspector.
"""
from __future__ import annotations

import argparse
import pathlib
from collections import Counter


def parse_int(value: str) -> int:
    return int(value, 0)


def zero_runs(data: bytes, start: int, end: int) -> list[tuple[int, int]]:
    runs = []
    pos = start
    while pos < end:
        if data[pos] != 0:
            pos += 1
            continue
        run_start = pos
        while pos < end and data[pos] == 0:
            pos += 1
        runs.append((run_start, pos - run_start))
    return runs


def repeated_words(data: bytes, start: int, end: int, width: int = 2) -> list[tuple[int, int]]:
    if width not in (2, 4):
        raise ValueError("word width must be 2 or 4")
    counts = Counter()
    for pos in range(start, end - width + 1, width):
        counts[int.from_bytes(data[pos:pos + width], "little")] += 1
    return counts.most_common(12)


def repeated_motifs(data: bytes, start: int, end: int, motif_size: int = 4) -> list[tuple[str, int]]:
    if motif_size < 2 or motif_size > 16:
        raise ValueError("motif size must be between 2 and 16")
    counts = Counter(
        data[pos:pos + motif_size]
        for pos in range(start, end - motif_size + 1)
    )
    return [
        (motif.hex(" "), count)
        for motif, count in counts.most_common(12)
        if count > 1
    ]


def inspect_region(path: pathlib.Path, start: int, end: int, word_width: int) -> None:
    data = path.read_bytes()
    if start < 0 or end <= start or end > len(data):
        raise ValueError(
            f"{path}: invalid range 0x{start:x}..0x{end:x} "
            f"for file size 0x{len(data):x}"
        )

    print(f"\n=== {path.name} range=0x{start:x}..0x{end:x} ===")
    print(f"FILE_BYTES={len(data)}")
    print("WORDS_LE:")
    for pos in range(start, end - (word_width - 1), word_width):
        chunk = data[pos:min(pos + word_width, end)]
        if len(chunk) != word_width:
            break
        value = int.from_bytes(chunk, "little")
        print(f"  0x{pos:04x}: {chunk.hex(' '):<{word_width * 3 - 1}} value=0x{value:0{word_width * 2}x} ({value})")

    print("ZERO_RUNS:")
    runs = zero_runs(data, start, end)
    if not runs:
        print("  none")
    for pos, length in runs:
        print(f"  start=0x{pos:04x} length=0x{length:x} ({length})")

    print(f"TOP_{word_width * 8}_BIT_WORDS:")
    for value, count in repeated_words(data, start, end, word_width):
        print(f"  0x{value:0{word_width * 2}x}: {count}")

    print("REPEATED_4BYTE_MOTIFS:")
    motifs = repeated_motifs(data, start, end, 4)
    if not motifs:
        print("  none")
    for motif, count in motifs:
        print(f"  {motif}: {count}")

    print("LIMITATION: descriptive raw bytes only; no PTM grammar or pointer meaning inferred.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "sample",
        nargs="+",
        type=pathlib.Path,
        help="one or more extracted PTM sample files",
    )
    parser.add_argument("--start", type=parse_int, required=True, help="inclusive byte offset")
    parser.add_argument("--end", type=parse_int, required=True, help="exclusive byte offset")
    parser.add_argument("--word-width", type=int, choices=(2, 4), default=2)
    args = parser.parse_args()

    if args.start < 0 or args.end <= args.start:
        parser.error("--start/--end must define a positive range")
    try:
        for path in args.sample:
            if not path.is_file():
                raise ValueError(f"not a file: {path}")
            inspect_region(path, args.start, args.end, args.word_width)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
