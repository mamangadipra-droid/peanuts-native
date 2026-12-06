#!/usr/bin/env python3
"""Read-only locator and metadata probe for selected L.A. Noire archives.

This helper does not decode a .big.nx table, extract members, or write files.
It reports archive/sidecar presence, file sizes, marker bytes and the final
little-endian u32. The trailer value is deliberately not interpreted here.
"""
from __future__ import annotations

import argparse
import pathlib
import struct

DEFAULT_NAMES = (
    "reftextures_populated.big.nx",
    "props.big.nx",
    "populated.bd.big.nx",
)


def find_all(root: pathlib.Path, name: str) -> list[pathlib.Path]:
    return sorted(p for p in root.rglob(name) if p.is_file())


def describe(path: pathlib.Path) -> None:
    size = path.stat().st_size
    sidecars = (
        path.with_name(path.name + ".offsets.txt"),
        path.with_name(path.name + ".marker"),
    )
    print(f"ARCHIVE\t{path.name}\tpath={path}\tbytes={size}")
    with path.open("rb") as stream:
        head = stream.read(32)
        stream.seek(max(0, size - 32))
        tail = stream.read(32)
    print(f"HEAD32\t{head.hex()}")
    print(f"TAIL32\t{tail.hex()}")
    if size >= 4:
        trailer = struct.unpack("<I", tail[-4:])[0]
        print(f"TRAILER_U32_LE\t0x{trailer:x}\tdecimal={trailer}")
    for sidecar in sidecars:
        if not sidecar.is_file():
            print(f"SIDECAR_MISSING\t{sidecar.name}")
            continue
        side_size = sidecar.stat().st_size
        with sidecar.open("rb") as stream:
            preview = stream.read(128)
        print(
            f"SIDECAR\t{sidecar.name}\tbytes={side_size}"
            f"\tfirst128={preview.hex()}"
        )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("romfs", type=pathlib.Path)
    ap.add_argument("--archive", action="append", dest="archives",
                    help="archive basename to inspect (repeatable)")
    args = ap.parse_args()
    root = args.romfs.expanduser().resolve()
    if not root.is_dir():
        ap.error(f"not a directory: {root}")
    names = args.archives or list(DEFAULT_NAMES)
    print("L.A. NOIRE ARCHIVE METADATA — READ ONLY")
    print(f"root\t{root}")
    for name in names:
        matches = find_all(root, name)
        if not matches:
            print(f"ARCHIVE_MISSING\t{name}")
            # Sidecar may still exist in a subfolder: report matching names.
            for candidate in sorted(root.rglob(name + ".offsets.txt")):
                print(f"ORPHAN_SIDECAR\t{candidate}\tbytes={candidate.stat().st_size}")
            for candidate in sorted(root.rglob(name + ".marker")):
                print(f"ORPHAN_MARKER\t{candidate}\tbytes={candidate.stat().st_size}")
            continue
        if len(matches) > 1:
            print(f"ARCHIVE_AMBIGUOUS\t{name}\tmatches={len(matches)}")
            for candidate in matches:
                print(f"MATCH\t{candidate}")
            continue
        describe(matches[0])
    print("LIMITATION\tTrailer values are observations only; no archive format is inferred.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
