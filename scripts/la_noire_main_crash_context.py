#!/usr/bin/env python3
"""Validate and print bounded ARM64 words around an L.A. Noire v0 main crash.

Usage:
  python3 scripts/la_noire_main_crash_context.py <ExeFS-main-NSO> [--caller 0xea6610] [--crash 0xea54d8]

This is deliberately an evidence extractor, not an instruction decoder and not a
patch generator. It verifies the NSO Build ID from this game's base-v0 profile,
uses dm/tools/nso.py for segment validation/decompression, and prints aligned
32-bit words plus bytes around the supplied module-relative offsets.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import pathlib
import struct
import sys

EXPECTED_BUILD_ID = "ea92897a5be7ae42838b00eeb7a63415"
EXPECTED_TEXT_BYTES = 0xEDE460
DEFAULTS = (("crash", 0xEA54D8), ("caller", 0xEA6610))


def load_nso(repo: pathlib.Path, path: pathlib.Path) -> tuple[bytearray, bytes]:
    tools = repo / "dm" / "tools" / "nso.py"
    spec = importlib.util.spec_from_file_location("peanuts_nso", tools)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load repository NSO parser: {tools}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    try:
        image = module.read(str(path))
    except Exception as exc:
        raise RuntimeError(f"NSO validation/decompression failed: {exc}") from exc
    return image.image, bytes(image.build_id), tuple(image.segments)


def print_window(image: bytes, label: str, offset: int, radius: int) -> None:
    if offset & 3:
        raise ValueError(f"{label} offset {offset:#x} is not 4-byte aligned")
    if offset < 0 or offset + 4 > len(image):
        raise ValueError(f"{label} offset {offset:#x} is outside image size {len(image):#x}")
    lo = max(0, offset - radius) & ~3
    hi = min(len(image), offset + radius + 4) & ~3
    print(f"\n[{label.upper()}] target=main+{offset:#x} window={lo:#x}..{hi:#x}")
    for at in range(lo, hi, 4):
        word = struct.unpack_from("<I", image, at)[0]
        mark = " >>>" if at == offset else "    "
        print(f"{mark} main+{at:08x}: {word:08x}  {image[at:at+4].hex()}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("main_nso", type=pathlib.Path)
    ap.add_argument("--caller", type=lambda x: int(x, 0), default=0xEA6610)
    ap.add_argument("--crash", type=lambda x: int(x, 0), default=0xEA54D8)
    ap.add_argument("--radius", type=lambda x: int(x, 0), default=0x40)
    args = ap.parse_args()

    repo = pathlib.Path(__file__).resolve().parents[1]
    image, build_id, segments = load_nso(repo, args.main_nso)
    got = build_id[:16].hex()
    print(f"NSO_BUILD_ID={got}")
    print(f"IMAGE_BYTES={len(image)}")
    print(f"TEXT_SEGMENT={segments[0][0]:#x}+{segments[0][1]:#x}")
    print(f"IMAGE_SHA256={hashlib.sha256(image).hexdigest()}")
    if got != EXPECTED_BUILD_ID:
        raise SystemExit(f"[RED] Build ID mismatch; expected {EXPECTED_BUILD_ID}")
    if segments[0] != (0, EXPECTED_TEXT_BYTES):
        raise SystemExit(
            f"[RED] text segment mismatch; expected (0, {EXPECTED_TEXT_BYTES:#x}), got {segments[0]}"
        )
    print(f"BUILD_ID_MATCH=PASS ({EXPECTED_BUILD_ID})")
    print_window(image, "crash", args.crash, args.radius)
    print_window(image, "caller", args.caller, args.radius)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
