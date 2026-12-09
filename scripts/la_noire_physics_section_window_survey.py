#!/usr/bin/env python3
"""Bounded raw-window survey at candidate offsets in L.A. Noire physics members.

This tool reads only small windows at explicitly derived positions. It does not
interpret candidate size fields as member lengths, decode sections, decompress,
or write to the source archive/sidecar.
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
MAX_WINDOW = 0x100


def sample_window(stream, archive_size: int, absolute: int, size: int):
    if absolute < 0 or size <= 0 or size > MAX_WINDOW:
        raise ValueError("invalid sample window request")
    if absolute > archive_size or size > archive_size - absolute:
        raise ValueError(
            f"sample window outside archive: start=0x{absolute:x} size=0x{size:x}"
        )
    stream.seek(absolute)
    data = stream.read(size)
    if len(data) != size:
        raise OSError(f"short sample read at 0x{absolute:x}: {len(data)} of {size}")
    return data


def build_targets(member_offset: int, tag0_size: int):
    # Relative points are derived from the observed repeated header layout.
    # tag0_size is candidate metadata only; target validity is checked at read time.
    return (
        ("MEMBER_HEADER", member_offset),
        ("TAG0_HEADER", member_offset + 0x10),
        ("SDKV_HEADER", member_offset + 0x18),
        ("DATA_HEADER", member_offset + 0x28),
        ("TAG0_CANDIDATE_END_SAMPLE_POINT_NOT_BOUNDARY", member_offset + 0x10 + tag0_size),
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--offset", action="append", type=lambda x: int(x, 0), default=[],
                    help="explicit physics member start (repeatable)")
    ap.add_argument("--sample-physics", type=int, default=0,
                    help="select evenly spaced physics members from sidecar")
    ap.add_argument("--payload-window", type=lambda x: int(x, 0), default=0x80,
                    help="fixed bytes to sample immediately after the 0x30-byte observed header (1..0x100)")
    ap.add_argument("--window", type=lambda x: int(x, 0), default=0x40,
                    help="bytes per sampled point (1..0x100)")
    ap.add_argument("--relative-probe", action="append", type=lambda x: int(x, 0), default=[],
                    help="extra fixed offset from member start to sample (repeatable; 0..0xffffffff)")
    args = ap.parse_args(argv)
    if not 1 <= args.payload_window <= MAX_WINDOW:
        ap.error("--payload-window must be between 1 and 0x100")
    if not 1 <= args.window <= MAX_WINDOW:
        ap.error("--window must be between 1 and 0x100")
    if any(offset < 0 or offset > 0xffffffff for offset in args.relative_probe):
        ap.error("--relative-probe offsets must be between 0 and 0xffffffff")
    if args.sample_physics < 0 or args.sample_physics > MAX_SAMPLES:
        ap.error(f"--sample-physics must be 0..{MAX_SAMPLES}")
    if not args.offset and not args.sample_physics:
        ap.error("provide --offset or --sample-physics")
    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    size = archive.stat().st_size
    rows = PROBE.parse_index(sidecar, size)
    offsets = list(args.offset)
    if args.sample_physics:
        offsets.extend(PROBE.select_physics_offsets(rows, args.sample_physics))
    offsets = list(dict.fromkeys(offsets))
    if len(offsets) > MAX_SAMPLES:
        ap.error(f"at most {MAX_SAMPLES} distinct members may be sampled")

    print("LA_NOIRE_PHYSICS_SECTION_WINDOW_SURVEY_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"WINDOW_BYTES\t{args.window}")
    print(f"MEMBER_COUNT\t{len(offsets)}")

    with archive.open("rb") as stream:
        for member_offset in offsets:
            item = rows.get(member_offset)
            print(f"\nMEMBER\t0x{member_offset:x}")
            if item is None:
                print("SIDECAR_MATCH\tNO")
                continue
            member, line_no = item
            print(f"SIDECAR_LINE\t{line_no}")
            print(f"MEMBER_PATH\t{member}")
            if not member.lower().endswith(".physics.chunk.nx"):
                print("WARNING\tNOT_A_PHYSICS_MEMBER_PATH")
            try:
                header = sample_window(stream, size, member_offset, 0x30)
            except (ValueError, OSError) as exc:
                print(f"HEADER_ERROR\t{exc}")
                continue
            if header[:4] != PROBE.MAGIC:
                print(f"HEADER_MAGIC_MISMATCH\t{header[:4].hex()}")
                continue
            size_candidate = int.from_bytes(header[4:8], "little")
            tag_word = int.from_bytes(header[0x10:0x14], "big")
            data_word = int.from_bytes(header[0x28:0x2c], "big")
            tag_size = tag_word & 0x3fffffff
            data_size = data_word & 0x3fffffff
            print(f"HEADER_SHA256_0x30\t{hashlib.sha256(header).hexdigest()}")
            print(f"U32_LE_PLUS_0x04\t0x{size_candidate:08x}")
            print(f"U32_BE_PLUS_0x10\t0x{tag_word:08x}")
            print(f"U32_BE_PLUS_0x28\t0x{data_word:08x}")
            print(f"PLUS_0x04_EQUALS_TAG0_SIZE_CANDIDATE\t{size_candidate == tag_size}")
            print(f"SDKV_MARKER\t{header[0x1c:0x20]!r}")
            print(f"SDKV_VERSION\t{header[0x20:0x28]!r}")

            # Fixed-size post-header sample; not derived from TAG0/DATA candidate sizes.
            payload_absolute = member_offset + 0x30
            try:
                payload = sample_window(stream, size, payload_absolute, args.payload_window)
                print(
                    f"WINDOW\tPOST_HEADER_FIXED_0x30\tABS=0x{payload_absolute:x}\tBYTES={len(payload)}"
                    f"\tSHA256={hashlib.sha256(payload).hexdigest()}\tHEX={payload.hex()}"
                )
            except (ValueError, OSError) as exc:
                print(f"WINDOW\tPOST_HEADER_FIXED_0x30\tUNAVAILABLE\t{exc}")

            for probe_offset in args.relative_probe:
                absolute = member_offset + probe_offset
                try:
                    data = sample_window(stream, size, absolute, args.window)
                except (ValueError, OSError) as exc:
                    print(f"WINDOW\\tRELATIVE_0x{probe_offset:x}\\tUNAVAILABLE\\t{exc}")
                    continue
                print(
                    f"WINDOW\\tRELATIVE_0x{probe_offset:x}\\tABS=0x{absolute:x}\\tBYTES={len(data)}"
                    f"\\tSHA256={hashlib.sha256(data).hexdigest()}\\tHEX={data.hex()}"
                )

            for label, absolute in build_targets(member_offset, tag_size):
                try:
                    data = sample_window(stream, size, absolute, args.window)
                except (ValueError, OSError) as exc:
                    print(f"WINDOW\t{label}\tUNAVAILABLE\t{exc}")
                    continue
                print(
                    f"WINDOW\t{label}\tABS=0x{absolute:x}\tBYTES={len(data)}"
                    f"\tSHA256={hashlib.sha256(data).hexdigest()}"
                    f"\tHEX={data.hex()}"
                )
            print(
                f"CANDIDATE_TAG0_SIZE\t0x{tag_size:x}\t"
                "NOT_A_VALIDATED_MEMBER_LENGTH_OR_SECTION_BOUNDARY"
            )
            print(
                f"CANDIDATE_DATA_SIZE\t0x{data_size:x}\t"
                "NOT_A_VALIDATED_MEMBER_LENGTH"
            )
            next_offset = PROBE.next_indexed_offset(rows, member_offset)
            print(
                f"NEXT_SIDECAR_OFFSET\t"
                f"{'none' if next_offset is None else hex(next_offset)}\t"
                "COMPARISON_ONLY_NOT_A_MEMBER_BOUNDARY"
            )

    print("\nLIMITATION\tOnly bounded windows were read; no extraction or decompression.")
    print("LIMITATION\tCandidate section sizes are not treated as member lengths.")
    print("LIMITATION\tRelative probes are fixed offsets only; offsets do not prove section boundaries or codec structure.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
