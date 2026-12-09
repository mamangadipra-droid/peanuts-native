#!/usr/bin/env python3
"""Compare a bounded TAG0 candidate-end neighborhood with following physics rows.

Read-only exploratory tool: candidate size words and adjacent sidecar offsets are
not treated as member lengths or physical boundaries.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import pathlib

PROBE_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_physics_header_probe.py")
SPEC = importlib.util.spec_from_file_location("physics_probe", PROBE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load physics probe: {PROBE_PATH}")
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)

MAX_SAMPLES = 8
MAX_RADIUS = 0x40
MAX_HEADER = 0x100
DEFAULT_OFFSETS = (0x15FF51C80, 0x15FE639E0, 0x15FFA8000)


def read_exact(stream, archive_size: int, offset: int, size: int) -> bytes:
    if offset < 0 or size <= 0 or size > MAX_HEADER:
        raise ValueError("invalid bounded read")
    if offset > archive_size or size > archive_size - offset:
        raise ValueError(f"read outside archive: 0x{offset:x} + 0x{size:x}")
    stream.seek(offset)
    data = stream.read(size)
    if len(data) != size:
        raise OSError(f"short read at 0x{offset:x}: {len(data)} of {size}")
    return data


def get_candidate_end(offset: int, header: bytes) -> int:
    if len(header) < 0x30 or header[:4] != PROBE.MAGIC:
        raise ValueError("not a recognized physics header")
    word = int.from_bytes(header[0x10:0x14], "big")
    return offset + 0x10 + (word & 0x3fffffff)


def scan_signature(data: bytes, signature: bytes):
    positions = []
    at = 0
    while True:
        at = data.find(signature, at)
        if at < 0:
            return positions
        positions.append(at)
        at += 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--offset", action="append", type=lambda v: int(v, 0), default=[])
    parser.add_argument("--radius", type=lambda v: int(v, 0), default=0x20)
    parser.add_argument("--header-bytes", type=lambda v: int(v, 0), default=0x40)
    args = parser.parse_args(argv)
    if not 0 <= args.radius <= MAX_RADIUS:
        parser.error("--radius must be 0..0x40")
    if not 0x30 <= args.header_bytes <= MAX_HEADER:
        parser.error("--header-bytes must be 0x30..0x100")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    size = archive.stat().st_size
    rows = PROBE.parse_index(sidecar, size)
    offsets = args.offset or list(DEFAULT_OFFSETS)
    offsets = list(dict.fromkeys(offsets))
    if len(offsets) > MAX_SAMPLES:
        parser.error(f"at most {MAX_SAMPLES} offsets may be checked")
    physics = sorted(
        (off for off, (member, _line) in rows.items()
         if member.lower().endswith(".physics.chunk.nx"))
    )

    print("LA_NOIRE_PHYSICS_PREDECESSOR_TRANSITION_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"RADIUS_BYTES\t{args.radius}")
    print(f"HEADER_BYTES\t{args.header_bytes}")
    with archive.open("rb") as stream:
        for offset in offsets:
            item = rows.get(offset)
            print(f"\nMEMBER\t0x{offset:x}")
            if item is None:
                print("SIDECAR_MATCH\tNO")
                continue
            member, line_no = item
            print(f"SIDECAR_LINE\t{line_no}")
            print(f"MEMBER_PATH\t{member}")
            try:
                header = read_exact(stream, size, offset, 0x30)
                candidate_point = get_candidate_end(offset, header)
            except (ValueError, OSError) as exc:
                print(f"HEADER_ERROR\t{exc}")
                continue
            candidate_word = int.from_bytes(header[0x10:0x14], "big")
            le04 = int.from_bytes(header[4:8], "little")
            print(f"LE04_EQUALS_TAG0_SIZE_CANDIDATE\t{le04 == (candidate_word & 0x3fffffff)}")
            print(f"TAG0_SIZE_CANDIDATE\t0x{candidate_word & 0x3fffffff:x}")
            print(f"CANDIDATE_END_SAMPLE_POINT\t0x{candidate_point:x}\tNOT_A_BOUNDARY")
            next_physics = next((value for value in physics if value > offset), None)
            print("NEXT_PHYSICS_ROW\t" + ("none" if next_physics is None else hex(next_physics)))
            if next_physics is not None:
                print(f"NEXT_PHYSICS_MINUS_CANDIDATE\t{next_physics - candidate_point}\tCOMPARISON_ONLY")
            start = candidate_point - args.radius
            count = args.radius * 2 + 16
            neighborhood = None
            try:
                neighborhood = read_exact(stream, size, start, count)
                print(
                    f"NEIGHBORHOOD\tABS=0x{start:x}\tBYTES={len(neighborhood)}"
                    f"\tSHA256={hashlib.sha256(neighborhood).hexdigest()}"
                    f"\tHEX={neighborhood.hex()}"
                )
            except (ValueError, OSError) as exc:
                print(f"NEIGHBORHOOD_UNAVAILABLE\t{exc}")
            hits = []
            if neighborhood is not None:
                hits = [start + rel for rel in scan_signature(neighborhood, PROBE.MAGIC)]
            print("PHYSICS_MAGIC_HITS\t" + (",".join(hex(x) for x in hits) if hits else "none"))
            for hit in hits:
                try:
                    following = read_exact(stream, size, hit, args.header_bytes)
                    next_item = rows.get(hit)
                    print(f"FOLLOWING_HEADER\tABS=0x{hit:x}\tSIDECAR={next_item}")
                    print(f"FOLLOWING_HEADER_SHA256\t{hashlib.sha256(following).hexdigest()}")
                    print(f"FOLLOWING_HEADER_HEX\t{following.hex()}")
                except (ValueError, OSError) as exc:
                    print(f"FOLLOWING_HEADER_UNAVAILABLE\t{exc}")
    print("\nLIMITATION\tCandidate and next-row coordinates are comparisons only, not validated lengths.")
    print("LIMITATION\tNo extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
