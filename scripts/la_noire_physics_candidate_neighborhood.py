#!/usr/bin/env python3
"""Compare bounded byte windows around candidate-end sample points.

Read-only research helper. Candidate TAG0 coordinates are hypotheses only;
this tool never treats them as member lengths and never extracts/decompresses.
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

DEFAULT_OFFSETS = (0x237C80, 0xACBE9F40, 0x15FFA8000, 0x1F8F48000)
MAX_SAMPLES = 32
MAX_RADIUS = 0x40
MAX_HEADER = 0x100


def read_exact(stream, archive_size: int, absolute: int, size: int) -> bytes:
    if absolute < 0 or size <= 0 or size > MAX_HEADER:
        raise ValueError("invalid bounded read")
    if absolute > archive_size or size > archive_size - absolute:
        raise ValueError(f"read outside archive: start=0x{absolute:x} size=0x{size:x}")
    stream.seek(absolute)
    data = stream.read(size)
    if len(data) != size:
        raise OSError(f"short read at 0x{absolute:x}: {len(data)} of {size}")
    return data


def candidate_end(member_offset: int, header: bytes) -> int:
    if len(header) < 0x2c or header[:4] != PROBE.MAGIC:
        raise ValueError("member header magic/length mismatch")
    tag_word = int.from_bytes(header[0x10:0x14], "big")
    tag_size = tag_word & 0x3fffffff
    return member_offset + 0x10 + tag_size


def classify_header(data: bytes) -> str:
    if len(data) < 0x30:
        return "SHORT_HEADER"
    if data[:4] != PROBE.MAGIC:
        return f"OTHER_MAGIC_{data[:4].hex()}"
    tag_word = int.from_bytes(data[0x10:0x14], "big")
    data_word = int.from_bytes(data[0x28:0x2c], "big")
    return (
        "PHYSICS_HEADER"
        f"_LE04_EQ_TAG0_{int.from_bytes(data[4:8], 'little') == (tag_word & 0x3fffffff)}"
        f"_SDKV_{data[0x1c:0x20].decode('ascii', 'replace')}"
        f"_VERSION_{data[0x20:0x28].decode('ascii', 'replace')}"
        f"_DATA_{data[0x2c:0x30].decode('ascii', 'replace')}"
        f"_DATA_SIZE_0x{data_word & 0x3fffffff:x}"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--offset", action="append", type=lambda value: int(value, 0), default=[])
    parser.add_argument("--sample-physics", type=int, default=0)
    parser.add_argument("--radius", type=lambda value: int(value, 0), default=0x20,
                        help="bytes on each side of candidate end (0..0x40)")
    parser.add_argument("--header-bytes", type=lambda value: int(value, 0), default=0x30,
                        help="bytes to inspect at a following physics header (0x30..0x100)")
    args = parser.parse_args(argv)
    if not 0 <= args.radius <= MAX_RADIUS:
        parser.error("--radius must be between 0 and 0x40")
    if not 0x30 <= args.header_bytes <= MAX_HEADER:
        parser.error("--header-bytes must be between 0x30 and 0x100")
    if not 0 <= args.sample_physics <= MAX_SAMPLES:
        parser.error(f"--sample-physics must be 0..{MAX_SAMPLES}")
    if not args.offset and not args.sample_physics:
        parser.error("provide --offset or --sample-physics")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    archive_size = archive.stat().st_size
    rows = PROBE.parse_index(sidecar, archive_size)
    offsets = list(args.offset)
    if args.sample_physics:
        offsets.extend(PROBE.select_physics_offsets(rows, args.sample_physics))
    offsets = list(dict.fromkeys(offsets))
    if len(offsets) > MAX_SAMPLES:
        parser.error(f"at most {MAX_SAMPLES} distinct members may be sampled")

    print("LA_NOIRE_PHYSICS_CANDIDATE_NEIGHBORHOOD_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{archive_size}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"RADIUS_BYTES\t{args.radius}")
    print(f"FOLLOWING_HEADER_BYTES\t{args.header_bytes}")
    print(f"MEMBER_COUNT\t{len(offsets)}")

    with archive.open("rb") as stream:
        for offset in offsets:
            item = rows.get(offset)
            print(f"\nMEMBER\t0x{offset:x}")
            if item is None:
                print("SIDECAR_MATCH\tNO")
                continue
            member_path, line_no = item
            print(f"SIDECAR_LINE\t{line_no}")
            print(f"MEMBER_PATH\t{member_path}")
            if not member_path.lower().endswith(".physics.chunk.nx"):
                print("WARNING\tNOT_A_PHYSICS_PATH")
            try:
                header = read_exact(stream, archive_size, offset, 0x30)
                end = candidate_end(offset, header)
            except (ValueError, OSError) as exc:
                print(f"HEADER_ERROR\t{exc}")
                continue
            next_offset = PROBE.next_indexed_offset(rows, offset)
            print(f"MEMBER_HEADER_CLASS\t{classify_header(header)}")
            print(f"TAG0_CANDIDATE_SAMPLE_POINT\t0x{end:x}\tNOT_A_BOUNDARY")
            if next_offset is not None:
                print(f"NEXT_INDEXED_OFFSET\t0x{next_offset:x}\tCOMPARISON_ONLY")
                print(f"NEXT_OFFSET_MINUS_CANDIDATE_POINT\t{next_offset - end}")

            start = end - args.radius
            length = args.radius * 2 + 16
            try:
                neighborhood = read_exact(stream, archive_size, start, length)
                print(
                    f"NEIGHBORHOOD\tABS=0x{start:x}\tBYTES={len(neighborhood)}"
                    f"\tSHA256={hashlib.sha256(neighborhood).hexdigest()}"
                    f"\tHEX={neighborhood.hex()}"
                )
            except (ValueError, OSError) as exc:
                print(f"NEIGHBORHOOD_UNAVAILABLE\t{exc}")

            # Search only the bounded neighborhood for the known 4-byte physics magic.
            hits = []
            for rel in range(0, max(0, len(neighborhood) - 3)) if 'neighborhood' in locals() else []:
                if neighborhood[rel:rel + 4] == PROBE.MAGIC:
                    hits.append(start + rel)
            del neighborhood if 'neighborhood' in locals() else None
            print("PHYSICS_MAGIC_IN_NEIGHBORHOOD\t" +
                  (",".join(f"0x{hit:x}" for hit in hits) if hits else "none"))

            # Inspect the known magic at the bounded relative location after the
            # candidate point; do not search outside the neighborhood.
            for hit in hits:
                try:
                    following = read_exact(stream, archive_size, hit, args.header_bytes)
                    print(f"FOLLOWING_HEADER\tABS=0x{hit:x}\tCLASS={classify_header(following)}")
                    print(
                        f"FOLLOWING_HEADER_BYTES\tBYTES={len(following)}"
                        f"\tSHA256={hashlib.sha256(following).hexdigest()}"
                        f"\tHEX={following.hex()}"
                    )
                except (ValueError, OSError) as exc:
                    print(f"FOLLOWING_HEADER_UNAVAILABLE\tABS=0x{hit:x}\t{exc}")
    print("\nLIMITATION\tCandidate-derived coordinates are exploratory sample points, not boundaries.")
    print("LIMITATION\tOnly bounded windows were read; no extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
