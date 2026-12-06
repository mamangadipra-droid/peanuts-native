#!/usr/bin/env python3
"""Write the compact RomFS manifest consumed by dm/games/profile_guess.py.

This helper uses only the Python standard library, so it can run in Termux on
the device that already holds the extracted game files. It reads file metadata
and the first 32 bytes of each regular file; it does not copy or upload assets.
"""
import argparse
import os
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("romfs_root", type=Path,
                    help="root of the extracted RomFS tree (the folder containing final/)")
    ap.add_argument("output", type=Path, nargs="?", default=Path("romfs_manifest.tsv"),
                    help="output TSV path (default: romfs_manifest.tsv)")
    args = ap.parse_args()
    root = args.romfs_root.resolve()
    if not root.is_dir():
        ap.error(f"not a directory: {root}")

    rows = []
    for directory, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not (Path(directory) / d).is_symlink())
        for filename in sorted(filenames):
            path = Path(directory) / filename
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if any(c in rel for c in "\t\r\n"):
                sys.exit(f"Unsupported tab/newline in RomFS path: {rel!r}")
            stat = path.stat()
            with path.open("rb") as f:
                head = f.read(32).hex()
            rows.append(f"{rel}\t{stat.st_size}\t{head}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_name(args.output.name + ".tmp")
    tmp.write_text("# path\tsize\tfirst_32_bytes_hex\n" + "\n".join(rows) + "\n",
                   encoding="utf-8")
    tmp.replace(args.output)
    total = sum(int(row.split("\t", 2)[1]) for row in rows)
    print(f"Files: {len(rows)}")
    print(f"Total bytes: {total}")
    print(f"Manifest: {args.output.resolve()}")


if __name__ == "__main__":
    main()
