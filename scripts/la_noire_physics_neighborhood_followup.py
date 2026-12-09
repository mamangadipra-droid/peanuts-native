#!/usr/bin/env python3
"""Bounded follow-up on physics sidecar rows around a discovered header.

Read-only only. Every read is fixed-size and checked against archive EOF.
No offset differences are treated as record lengths or boundaries.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import pathlib
import sys

PROBE_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_physics_header_probe.py")
SPEC = importlib.util.spec_from_file_location("physics_probe", PROBE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load physics probe: {PROBE_PATH}")
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)

MAGIC = PROBE.MAGIC
MAX_ROWS = 12
MAX_HEADER = 0x100
DEFAULT_FOCUS = 0x15FFA8000
DEFAULT_DISCOVERED = 0x1600076F0


def bounded_read(stream, archive_size: int, offset: int, size: int) -> bytes:
    if offset < 0 or size <= 0 or size > MAX_HEADER:
        raise ValueError("invalid bounded read")
    if offset > archive_size or size > archive_size - offset:
        raise ValueError(f"read outside archive: offset=0x{offset:x} size=0x{size:x}")
    stream.seek(offset)
    data = stream.read(size)
    if len(data) != size:
        raise OSError(f"short read at 0x{offset:x}: {len(data)} of {size}")
    return data


def describe_header(data: bytes) -> dict[str, object]:
    if len(data) < 0x30:
        return {"magic": False, "reason": "short"}
    magic = data[:4] == MAGIC
    if not magic:
        return {"magic": False, "first4": data[:4].hex()}
    le04 = int.from_bytes(data[4:8], "little")
    be10 = int.from_bytes(data[0x10:0x14], "big")
    be28 = int.from_bytes(data[0x28:0x2c], "big")
    return {
        "magic": True,
        "le04": le04,
        "tag_word": be10,
        "tag_size": be10 & 0x3fffffff,
        "le04_matches_tag": le04 == (be10 & 0x3fffffff),
        "tag_signature": data[0x14:0x18],
        "sdkv_marker": data[0x1c:0x20],
        "sdkv_version": data[0x20:0x28],
        "data_word": be28,
        "data_size": be28 & 0x3fffffff,
        "data_signature": data[0x2c:0x30],
        "common_400_at_3c": (
            int.from_bytes(data[0x3c:0x40], "little") == 0x400
            if len(data) >= 0x40 else None
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--focus-offset", type=lambda value: int(value, 0), default=DEFAULT_FOCUS)
    parser.add_argument("--discovered-offset", type=lambda value: int(value, 0), default=DEFAULT_DISCOVERED)
    parser.add_argument("--radius-rows", type=int, default=3,
                        help="physics rows before/after focus row (0..5)")
    parser.add_argument("--header-bytes", type=lambda value: int(value, 0), default=0x40)
    parser.add_argument("--padding-bytes", type=int, default=16,
                        help="bounded bytes immediately before discovered header (1..32)")
    args = parser.parse_args(argv)
    if not 0 <= args.radius_rows <= 5:
        parser.error("--radius-rows must be 0..5")
    if not 0x30 <= args.header_bytes <= MAX_HEADER:
        parser.error("--header-bytes must be 0x30..0x100")
    if not 1 <= args.padding_bytes <= 32:
        parser.error("--padding-bytes must be 1..32")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    archive_size = archive.stat().st_size
    rows = PROBE.parse_index(sidecar, archive_size)
    physics = sorted(
        (offset, member, line_no)
        for offset, (member, line_no) in rows.items()
        if member.lower().endswith(".physics.chunk.nx")
    )
    focus = next((i for i, row in enumerate(physics) if row[0] == args.focus_offset), None)

    print("LA_NOIRE_PHYSICS_NEIGHBORHOOD_FOLLOWUP_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{archive_size}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"PHYSICS_ROWS\t{len(physics)}")
    print(f"FOCUS_OFFSET\t0x{args.focus_offset:x}")
    print(f"DISCOVERED_HEADER_OFFSET\t0x{args.discovered_offset:x}")
    print(f"HEADER_BYTES\t{args.header_bytes}")
    if focus is None:
        print("FOCUS_SIDECAR_MATCH\tNO")
        print("DONE_READ_ONLY")
        return 2

    start = max(0, focus - args.radius_rows)
    stop = min(len(physics), focus + args.radius_rows + 1)
    selected = physics[start:stop]
    if len(selected) > MAX_ROWS:
        parser.error(f"internal sample exceeds cap {MAX_ROWS}")

    with archive.open("rb") as stream:
        for index, (offset, member, line_no) in enumerate(selected, start=start):
            print(f"\nPHYSICS_ROW_INDEX\t{index}")
            print(f"SIDECAR_LINE\t{line_no}")
            print(f"MEMBER_OFFSET\t0x{offset:x}")
            print(f"MEMBER_PATH\t{member}")
            try:
                data = bounded_read(stream, archive_size, offset, args.header_bytes)
            except (ValueError, OSError) as exc:
                print(f"HEADER_UNAVAILABLE\t{exc}")
                continue
            info = describe_header(data)
            print(f"HEADER_SHA256\t{hashlib.sha256(data).hexdigest()}")
            print(f"HEADER_CLASS\t{info}")
            print(f"HEADER_HEX\t{data.hex()}")

            # Report the next indexed physics row as an address only; not a size.
            following = next((row for row in physics if row[0] > offset), None)
            print(
                "NEXT_PHYSICS_ROW\t" +
                ("none" if following is None else
                 f"line={following[2]} offset=0x{following[0]:x} COMPARISON_ONLY")
            )

        try:
            pad_start = args.discovered_offset - args.padding_bytes
            pad = bounded_read(stream, archive_size, pad_start, args.padding_bytes)
            print(f"\nDISCOVERED_PREHEADER_PADDING\tABS=0x{pad_start:x} BYTES={len(pad)} HEX={pad.hex()}")
            print(f"DISCOVERED_PREHEADER_PADDING_ALL_58\t{pad == bytes([0x58]) * len(pad)}")
        except (ValueError, OSError) as exc:
            print(f"DISCOVERED_PREHEADER_PADDING_UNAVAILABLE\t{exc}")

        try:
            following = bounded_read(stream, archive_size, args.discovered_offset, args.header_bytes)
            print(f"\nDISCOVERED_HEADER_SHA256\t{hashlib.sha256(following).hexdigest()}")
            print(f"DISCOVERED_HEADER_CLASS\t{describe_header(following)}")
            print(f"DISCOVERED_HEADER_HEX\t{following.hex()}")
        except (ValueError, OSError) as exc:
            print(f"DISCOVERED_HEADER_UNAVAILABLE\t{exc}")

    print("\nLIMITATION\tSidecar ordering and offset differences are comparison-only, not member extents.")
    print("LIMITATION\tOnly bounded header/padding reads; no extraction or decompression.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
