#!/usr/bin/env python3
"""Read-only inventory helper for an extracted Nintendo Switch RomFS directory.

Usage:
  python3 scripts/la_noire_romfs_inventory.py "/path/to/romfs" [--top 30]

This does not extract, modify, or upload game files. It writes a concise TSV/text
report to stdout so Android/Termux users can paste one result into a PR.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import os
import pathlib
import struct
import sys

MAGIC_NAMES = {
    b"NSO0": "NSO0", b"NRO0": "NRO0", b"PK\x03\x04": "ZIP",
    b"BKHD": "Wwise BKHD", b"RIFF": "RIFF", b"OggS": "Ogg",
    b"\x7fELF": "ELF", b"UnityFS": "UnityFS", b"BNSH": "BNSH",
    b"BAHS": "BAHS", b"NX  ": "NX",
}

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("romfs", type=pathlib.Path)
    ap.add_argument("--top", type=int, default=30)
    args = ap.parse_args()
    root = args.romfs.expanduser().resolve()
    if not root.is_dir():
        ap.error(f"not a directory: {root}")

    ext_counts = collections.Counter()
    top_counts = collections.Counter()
    top_bytes = collections.Counter()
    magic_counts = collections.Counter()
    total = total_bytes = 0
    errors = []
    interesting = []
    for base, dirs, files in os.walk(root):
        dirs.sort()
        files.sort()
        rel_dir = pathlib.Path(base).relative_to(root)
        top = rel_dir.parts[0] if rel_dir.parts else "."
        for name in files:
            p = pathlib.Path(base) / name
            try:
                st = p.stat()
                with p.open("rb") as fh:
                    head = fh.read(32)
                rel = p.relative_to(root).as_posix()
            except OSError as e:
                errors.append(f"{p}: {e}")
                continue
            total += 1
            total_bytes += st.st_size
            top_counts[top] += 1
            top_bytes[top] += st.st_size
            ext_counts[p.suffix.lower() or "[no extension]"] += 1
            mag = next((label for sig, label in MAGIC_NAMES.items() if head.startswith(sig)), None)
            if mag:
                magic_counts[mag] += 1
            low = rel.lower()
            if any(x in low for x in ("shader", "vertex", "fragment", "glsl", "spirv", ".spv", ".vsh", ".fsh")):
                interesting.append((rel, st.st_size, head.hex()))
    print("ROMFS INVENTORY — READ ONLY")
    print(f"root\t{root}")
    print(f"files\t{total}")
    print(f"bytes\t{total_bytes}")
    print(f"size_mib\t{total_bytes / 1048576:.2f}")
    print(f"top_level_entries\t{len(list(root.iterdir()))}")
    print("\nTOP_LEVEL\tFILES\tBYTES")
    for k, n in top_counts.most_common(args.top):
        print(f"{k}\t{n}\t{top_bytes[k]}")
    print("\nEXTENSIONS\tCOUNT")
    for k, n in ext_counts.most_common(40):
        print(f"{k}\t{n}")
    print("\nKNOWN_HEADER_MAGICS\tCOUNT")
    for k, n in magic_counts.most_common():
        print(f"{k}\t{n}")
    print("\nPATHS_MATCHING_SHADER_TERMS\tPATH\tBYTES\tFIRST32_HEX")
    for rel, size, head in interesting[:200]:
        print(f"{rel}\t{size}\t{head}")
    if len(interesting) > 200:
        print(f"... truncated: {len(interesting)-200} additional matching paths")
    if errors:
        print(f"\nREAD_ERRORS\t{len(errors)}")
        for e in errors[:20]:
            print(e)
    print("\nNOTE\tFilename/header scan only; does not prove shader presence or absence inside archives.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())


## Full `props.big.nx` sidecar cross-check from Android (2026-12-07)

The user executed `scripts/la_noire_big_nx_table_validate.py` on the actual Termux archive and its companion sidecar. It reported 5,606 records, 5,606 sidecar offset matches, and zero mismatches. The checked archive size was 490,363,732 bytes and the final trailer distance was `0x1b604`. This result validates the `.big.nx` outer table/sidecar offset correspondence for `props.big.nx` only; it does not establish nested payload decoding or shader extraction.

## Next read-only inventory pass

Run the existing RomFS inventory helper and the existing sidecar diagnostic for the RefTextures archive. Do not run the props-only table validator against RefTextures or populated archives: their trailer/layout must be independently established. The inventory prints aggregate counts and filenames/headers only; the RefTextures diagnostic prints sidecar preview/parsed path records, no archive data extraction.
