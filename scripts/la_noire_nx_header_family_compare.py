#!/usr/bin/env python3
"""Read-only fixed-window comparison of selected L.A. Noire NX header families.

This tool is deliberately not a decoder. It reads exactly --bytes from offset
zero of each explicitly named file, reports raw bytes and aligned scalar
candidates, and optionally compares only prefix equality across the cohort.
It does not scan the rest of the file, infer sizes, follow offsets, decompress,
extract, or write source files.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import struct
import sys

DEFAULT_FILES = (
    "da.big.nx",
    "cases_1_1.big.nx",
    "props.big.nx",
    "props.high.big.nx",
    "characters.big.nx",
    "vehicles.big.nx",
)
MAX_WINDOW = 0x1000


class ProbeError(ValueError):
    pass


def read_prefix(path: pathlib.Path, size: int) -> bytes:
    if not path.is_file():
        raise ProbeError(f"not a regular file: {path}")
    file_size = path.stat().st_size
    if file_size < size:
        raise ProbeError(
            f"file shorter than requested window: {path} "
            f"(file={file_size}, requested={size})"
        )
    with path.open("rb") as stream:
        data = stream.read(size)
    if len(data) != size:
        raise ProbeError(f"short read: {path} ({len(data)} of {size})")
    return data


def family_for(data: bytes) -> str:
    if data.startswith(b"DGAD"):
        return "DGAD"
    if data.startswith(b"trM#"):
        return "trM#"
    if data.startswith(b"ptM#"):
        return "ptM#"
    if data.startswith(b"sges"):
        return "sges"
    if data.startswith(b"FSB4"):
        return "FSB4"
    if data.startswith(b"BIKi"):
        return "BIKi"
    if data.startswith(b"WAD"):
        return "WAD"
    if data.startswith(b"ATB"):
        return "ATB"
    return "UNKNOWN"


def aligned_scalars(data: bytes, width: int) -> list[tuple[int, int]]:
    if width not in (4, 8):
        raise ValueError("scalar width must be 4 or 8")
    limit = len(data) - width + 1
    return [
        (offset, int.from_bytes(data[offset:offset + width], "little"))
        for offset in range(0, limit, width)
    ]


def longest_common_prefix(items: list[bytes]) -> int:
    if not items:
        return 0
    limit = min(map(len, items))
    for index in range(limit):
        value = items[0][index]
        if any(item[index] != value for item in items[1:]):
            return index
    return limit


def compare_files(root: pathlib.Path, names: list[str], window: int,
                  show_scalars: int) -> int:
    results = []
    for name in names:
        # Names must be flat ROMFS leaves; this prevents path traversal.
        if pathlib.PurePath(name).name != name or name in ("", ".", ".."):
            raise ProbeError(f"expected a flat file name, got: {name!r}")
        path = root / name
        data = read_prefix(path, window)
        results.append((name, path.stat().st_size, data))

    print("LA_NOIRE_NX_HEADER_FAMILY_COMPARE_READ_ONLY")
    print(f"ROOT\t{root}")
    print(f"WINDOW_BYTES\t{window}")
    print(f"FILES\t{len(results)}")
    for name, file_size, data in results:
        print(f"\nFILE\t{name}")
        print(f"SIZE\t{file_size}")
        print(f"FAMILY_PREFIX\t{family_for(data)}")
        print(f"FIRST16\t{data[:16].hex()}")
        print(f"WINDOW_SHA256\t{hashlib.sha256(data).hexdigest()}")
        if show_scalars:
            for width in (4, 8):
                values = aligned_scalars(data, width)[:show_scalars]
                label = "U32" if width == 4 else "U64"
                print(
                    f"{label}_LE\t"
                    + ",".join(f"0x{offset:03x}=0x{value:0{width * 2}x}"
                               for offset, value in values)
                )
        print(f"WINDOW_HEX\t{data.hex()}")

    groups: dict[str, list[tuple[str, bytes]]] = {}
    for name, _size, data in results:
        groups.setdefault(family_for(data), []).append((name, data))
    print("\nFAMILY_GROUPS")
    for family, members in sorted(groups.items()):
        common = longest_common_prefix([data for _, data in members])
        print(
            f"GROUP\t{family}\tCOUNT={len(members)}"
            f"\tCOMMON_PREFIX_BYTES={common}"
            f"\tFILES={','.join(name for name, _ in members)}"
        )
    print("LIMITATION\tOnly fixed bytes from file offset zero were read.")
    print("LIMITATION\tScalar columns are little-endian numeric candidates, not field meanings.")
    print("LIMITATION\tNo record boundaries, extents, codec, extraction, or decompression inferred.")
    print("DONE_READ_ONLY")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("romfs", type=pathlib.Path)
    parser.add_argument("--file", action="append", dest="files",
                        help="flat file name (repeatable); default is DGAD and trM# candidates")
    parser.add_argument("--bytes", type=lambda value: int(value, 0), default=0x100)
    parser.add_argument("--show-scalars", type=int, default=16,
                        help="number of aligned U32/U64 candidates to display (0 disables)")
    args = parser.parse_args(argv)
    if not 0x40 <= args.bytes <= MAX_WINDOW:
        parser.error("--bytes must be 0x40..0x1000")
    if not 0 <= args.show_scalars <= 64:
        parser.error("--show-scalars must be 0..64")
    root = args.romfs.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")
    names = args.files or list(DEFAULT_FILES)
    try:
        return compare_files(root, names, args.bytes, args.show_scalars)
    except (OSError, ProbeError) as exc:
        print(f"PROBE_ERROR\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
