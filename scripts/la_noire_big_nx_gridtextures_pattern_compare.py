#!/usr/bin/env python3
"""Read-only descriptive byte-pattern comparison for selected gridtextures rows.

This utility intentionally limits all analysis to the fixed prefix window read
from each selected sidecar offset. It reports local monotonic runs for aligned
little-endian u16/u32 interpretations and repeated short byte patterns; it
never follows candidate values or infers physical member boundaries.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import pathlib
import re
import struct
import sys

ROW = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?:(?P<container>[^:]*?)\s*:\s*)?"
    r"(?P<member>.+?)\s*$"
)
SUFFIX = ".gridtextures.chunk.nx"
MAX_WINDOW = 0x100
MAX_SAMPLES = 16


def parse_rows(path: pathlib.Path, archive_size: int):
    rows = []
    seen = set()
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = ROW.match(line.rstrip("\r\n"))
            if not match:
                raise ValueError(f"unparsed sidecar line {line_no}")
            raw = match.group("offset")
            offset = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
            container = (match.group("container") or "").strip()
            member = match.group("member").strip()
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset outside archive at line {line_no}")
            if offset in seen:
                raise ValueError(f"duplicate offset at line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    if not rows or rows != sorted(rows, key=lambda row: row[0]):
        raise ValueError("empty or non-monotonic sidecar")
    return rows


def evenly_spaced(rows, count: int):
    candidates = [r for r in rows if r[2].lower().endswith(SUFFIX)]
    if count > len(candidates):
        count = len(candidates)
    if count == 1:
        return [candidates[len(candidates) // 2]]
    last = len(candidates) - 1
    denom = count - 1
    indices = [(i * last + denom // 2) // denom for i in range(count)]
    return [candidates[i] for i in indices]


def monotonic_runs(values):
    if not values:
        return []
    runs = []
    start = 0
    direction = 0
    for i in range(1, len(values)):
        step = 1 if values[i] > values[i - 1] else (-1 if values[i] < values[i - 1] else 0)
        new_direction = step if step else direction
        if direction and new_direction and new_direction != direction:
            runs.append((start, i - start, direction))
            start = i - 1
        if step:
            direction = step
    runs.append((start, len(values) - start, direction))
    return runs


def pattern_report(data: bytes):
    patterns = (b"\x00\x00", b"\x04\x00", b"\x00\x10", b"\x00\x36",
                b"\x00\x16", b"\x00\x5e", b"\x00\x0a", b"\x00\x1e")
    out = {}
    for pattern in patterns:
        hits = []
        pos = 0
        while True:
            pos = data.find(pattern, pos)
            if pos < 0:
                break
            hits.append(pos)
            pos += 1
        if hits:
            out[pattern.hex()] = hits
    return out


def stats(values):
    if not values:
        return {"count": 0, "longest_increasing": 0, "longest_decreasing": 0}
    runs = monotonic_runs(values)
    inc = max((length for _, length, direction in runs if direction > 0), default=1)
    dec = max((length for _, length, direction in runs if direction < 0), default=1)
    return {
        "count": len(values),
        "longest_increasing": inc,
        "longest_decreasing": dec,
        "run_prefix": runs[:8],
    }


def analyze(data: bytes):
    n16 = len(data) // 2
    n32 = len(data) // 4
    u16 = struct.unpack("<" + "H" * n16, data[:n16 * 2])
    u32 = struct.unpack("<" + "I" * n32, data[:n32 * 4])
    return {
        "u16": stats(u16),
        "u32": stats(u32),
        "patterns": pattern_report(data),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--window", type=lambda value: int(value, 0), default=0x100)
    args = ap.parse_args(argv)
    if not 1 <= args.samples <= MAX_SAMPLES:
        ap.error("--samples must be 1..16")
    if not 0x40 <= args.window <= MAX_WINDOW:
        ap.error("--window must be 0x40..0x100")
    try:
        archive = args.archive.expanduser()
        sidecar = args.sidecar.expanduser()
        size = archive.stat().st_size
        rows = parse_rows(sidecar, size)
        selected = evenly_spaced(rows, args.samples)
        print("LA_NOIRE_BIG_NX_GRIDTEXTURES_LOCAL_PATTERN_COMPARE_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{size}")
        print(f"GRIDTEXTURES_ROWS\t{sum(r[2].lower().endswith(SUFFIX) for r in rows)}")
        print(f"SAMPLES_SELECTED\t{len(selected)}")
        print(f"WINDOW_BYTES\t{args.window}")
        with archive.open("rb") as stream:
            for index, (offset, container, member, line_no) in enumerate(selected, 1):
                if offset + args.window > size:
                    raise ValueError(f"sample at line {line_no} crosses EOF")
                stream.seek(offset)
                data = stream.read(args.window)
                if len(data) != args.window:
                    raise OSError(f"short read at {offset:#x}")
                result = analyze(data)
                print(f"\nSAMPLE\t{index}\tLINE={line_no}\tOFFSET=0x{offset:x}")
                print(f"MEMBER\t{member}")
                print(f"SHA256\t{hashlib.sha256(data).hexdigest()}")
                print(f"U16_MONOTONIC\t{result['u16']}")
                print(f"U32_MONOTONIC\t{result['u32']}")
                print(f"REPEATED_PATTERNS\t{result['patterns']}")
                print("WINDOW_HEX")
                for pos in range(0, len(data), 16):
                    print(f"  +0x{pos:04x}\t{data[pos:pos + 16].hex(' ')}")
        print("\nLIMITATION\tMonotonic runs/patterns are descriptive local statistics only.")
        print("LIMITATION\tAll analysis is restricted to fixed windows; no candidate value is followed.")
        print("LIMITATION\tNo member lengths, boundaries, table schema, or codec inferred.")
        print("LIMITATION\tNo extraction, decompression, or writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"COMPARE_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
