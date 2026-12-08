#!/usr/bin/env python3
"""Read-only hex context for selected L.A. Noire .big.nx absolute offsets."""
from __future__ import annotations

import argparse
import pathlib

DEFAULT_OFFSETS = {
    "characters.big.nx": (189868645,),
    "populated.bd.big.nx": (1665371357, 3761581425),
}


def find_archive(root: pathlib.Path, name: str) -> pathlib.Path:
    matches = [p for p in root.rglob(name) if p.is_file()]
    if not matches:
        raise SystemExit(f"[ERROR] archive not found under {root}: {name}")
    if len(matches) > 1:
        raise SystemExit(f"[ERROR] multiple archives named {name}: " + ", ".join(map(str, matches)))
    return matches[0]


def hexdump(data: bytes, start: int, width: int = 16) -> str:
    lines = []
    for pos in range(0, len(data), width):
        chunk = data[pos:pos + width]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"{start + pos:012d}  {hex_part:<47}  {ascii_part}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("romfs", type=pathlib.Path)
    parser.add_argument("--archive", choices=tuple(DEFAULT_OFFSETS), required=True)
    parser.add_argument("--offset", type=lambda x: int(x, 0), action="append",
                        help="absolute archive byte offset (repeatable); defaults to known candidates")
    parser.add_argument("--radius", type=int, default=64,
                        help="bytes to show before and after each offset (default: 64)")
    args = parser.parse_args()
    if args.radius < 16 or args.radius > 4096:
        parser.error("--radius must be between 16 and 4096")
    root = args.romfs.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")
    archive = find_archive(root, args.archive)
    size = archive.stat().st_size
    offsets = args.offset if args.offset else DEFAULT_OFFSETS[args.archive]

    print("L.A. NOIRE ARCHIVE BYTE CONTEXT — READ ONLY")
    print(f"archive\t{archive}")
    print(f"archive_bytes\t{size}")
    for offset in offsets:
        if offset < 0 or offset >= size:
            print(f"OFFSET_OUT_OF_RANGE\t{offset}")
            continue
        start = max(0, offset - args.radius)
        end = min(size, offset + args.radius + 4)
        with archive.open("rb") as stream:
            stream.seek(start)
            data = stream.read(end - start)
        rel = offset - start
        print(f"\nCANDIDATE_OFFSET\t{offset}\twindow={start}:{end}")
        print(hexdump(data, start))
        print(f"MARKER_BYTES\t{data[rel:rel+4].hex()}")
        if rel + 20 <= len(data):
            print(f"NEXT_20_BYTES\t{data[rel:rel+20].hex()}")
    print("\nLIMITATION\tThis reports raw bytes only; it does not decode or identify the container format.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
