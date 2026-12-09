#!/usr/bin/env python3
"""Read-only, deterministic multi-sample gridtextures prefix survey.

Reads a fixed window from evenly spaced sidecar-indexed gridtextures offsets.
It reports raw bytes and descriptive little-endian integer statistics only.
No offsets are followed and no candidate values are interpreted as lengths.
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
    unparsed = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = ROW.match(line.rstrip("\r\n"))
            if not match:
                unparsed.append(line_no)
                continue
            raw = match.group("offset")
            offset = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
            container = (match.group("container") or "").strip()
            member = match.group("member").strip()
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset out of archive at line {line_no}: {offset:#x}")
            if offset in seen:
                raise ValueError(f"duplicate offset at line {line_no}: {offset:#x}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    if unparsed:
        raise ValueError(f"unparsed lines: {unparsed[:12]}")
    if not rows or rows != sorted(rows, key=lambda row: row[0]):
        raise ValueError("empty or non-monotonic sidecar")
    return rows


def even_sample(rows, count: int):
    candidates = [row for row in rows if row[2].lower().endswith(SUFFIX)]
    if not candidates:
        return []
    if count >= len(candidates):
        return candidates
    if count == 1:
        return [candidates[len(candidates) // 2]]
    last = len(candidates) - 1
    denominator = count - 1
    indexes = [(i * last + denominator // 2) // denominator for i in range(count)]
    return [candidates[index] for index in indexes]


def u16_stats(data: bytes):
    usable = len(data) - (len(data) % 2)
    values = struct.unpack("<" + "H" * (usable // 2), data[:usable])
    counts = collections.Counter(values)
    deltas = [b - a for a, b in zip(values, values[1:])]
    return {
        "count": len(values),
        "unique": len(counts),
        "min": min(values) if values else None,
        "max": max(values) if values else None,
        "top": counts.most_common(8),
        "delta_top": collections.Counter(deltas).most_common(8),
    }


def u32_stats(data: bytes):
    usable = len(data) - (len(data) % 4)
    values = struct.unpack("<" + "I" * (usable // 4), data[:usable])
    counts = collections.Counter(values)
    deltas = [b - a for a, b in zip(values, values[1:])]
    return {
        "count": len(values),
        "unique": len(counts),
        "min": min(values) if values else None,
        "max": max(values) if values else None,
        "top": counts.most_common(8),
        "delta_top": collections.Counter(deltas).most_common(8),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--window", type=lambda value: int(value, 0), default=0x100)
    args = ap.parse_args(argv)
    if not 1 <= args.samples <= MAX_SAMPLES:
        ap.error("--samples must be 1..16")
    if not 0x40 <= args.window <= MAX_WINDOW:
        ap.error("--window must be 0x40..0x100")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    try:
        archive_size = archive.stat().st_size
        rows = parse_rows(sidecar, archive_size)
        selected = even_sample(rows, args.samples)
        if not selected:
            raise ValueError("no gridtextures rows found")
        print("LA_NOIRE_BIG_NX_GRIDTEXTURES_MULTI_PREFIX_SURVEY_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{archive_size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"GRIDTEXTURES_ROWS\t{sum(r[2].lower().endswith(SUFFIX) for r in rows)}")
        print(f"SAMPLES_SELECTED\t{len(selected)}")
        print(f"WINDOW_BYTES\t{args.window}")
        with archive.open("rb") as stream:
            for index, (offset, container, member, line_no) in enumerate(selected, 1):
                if offset + args.window > archive_size:
                    raise ValueError(f"sample {line_no} crosses archive EOF")
                stream.seek(offset)
                data = stream.read(args.window)
                if len(data) != args.window:
                    raise OSError(f"short read at {offset:#x}")
                print(f"\nSAMPLE\t{index}")
                print(f"SIDECAR_LINE\t{line_no}")
                print(f"OFFSET\t0x{offset:x}")
                print(f"CONTAINER\t{container or '(blank)'}")
                print(f"MEMBER\t{member}")
                print(f"FIRST32\t{data[:32].hex(' ')}")
                print(f"SHA256\t{hashlib.sha256(data).hexdigest()}")
                print(f"U16_LE_STATS\t{u16_stats(data)}")
                print(f"U32_LE_STATS\t{u32_stats(data)}")
                print("WINDOW_HEX")
                for pos in range(0, len(data), 16):
                    print(f"  +0x{pos:04x}\t{data[pos:pos+16].hex(' ')}")
        print("\nLIMITATION\tInteger statistics are descriptive only; no field semantics inferred.")
        print("LIMITATION\tNo candidate is followed and no member length/boundary is inferred.")
        print("LIMITATION\tNo extraction, decompression, or writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"SURVEY_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
