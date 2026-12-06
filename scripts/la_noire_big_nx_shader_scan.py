#!/usr/bin/env python3
"""Conservative, read-only scanner for shader markers in extracted L.A. Noire .big.nx archives.

Usage:
  python3 scripts/la_noire_big_nx_shader_scan.py "/path/to/romfs/nx" [--limit 120]

The scanner does not unpack or write game data. It checks candidate archive members
only when the paired offsets text provides a path and a plausible decimal offset.
For each member, it reports the first matching known shader signature (GLSLC,
BNSH, BAHS, or SPIR-V). It deliberately does NOT interpret proprietary .chunk.nx
payloads or classify arbitrary 0x12345678 words as shaders.
"""
from __future__ import annotations
import argparse
import collections
import pathlib
import re
import struct

SIGNATURES = (
    (b"\x91\x68\x86\x19", "GLSLC"),
    (b"BNSH\0\0\0\0", "BNSH"),
    (b"BAHS", "BAHS"),
    (bytes.fromhex("03022307"), "SPIR-V"),
)
MAX_WINDOW = 4 << 20
MAX_REPORT = 500

def paired_offsets(archive: pathlib.Path):
    candidates = [
        archive.with_name(archive.name + ".offsets.txt"),
        archive.with_suffix(archive.suffix + ".offsets.txt"),
    ]
    index = next((p for p in candidates if p.is_file()), None)
    if not index:
        return None, []
    # The observed offsets files are text indexes. Keep only lines containing
    # a decimal offset and a plausible archive member path.
    rows = []
    pattern = re.compile(r"(?P<offset>\d+)\s+.*?(?P<path>(?:nx/|/)[^\t\r\n]+|[^\t\r\n]+\.chunk(?:pack)?\.nx)")
    for line_no, line in enumerate(index.read_text(errors="replace").splitlines(), 1):
        m = pattern.search(line)
        if m:
            rows.append((int(m.group("offset")), m.group("path").strip(), line_no))
    return index, rows

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory", type=pathlib.Path)
    ap.add_argument("--limit", type=int, default=120)
    args = ap.parse_args()
    root = args.directory.expanduser().resolve()
    if not root.is_dir():
        ap.error(f"not a directory: {root}")

    # Accept either the folder containing .big.nx files or a RomFS root.
    # L.A. Noire dumps have appeared with the archive tree nested under
    # romfs/final/nx, so discover that folder when the supplied path is a
    # parent. Avoid scanning unrelated subtrees once a candidate is chosen.
    if not any(root.glob("*.big.nx")):
        candidates = sorted(p for p in root.rglob("nx") if p.is_dir() and any(p.glob("*.big.nx")))
        if len(candidates) == 1:
            root = candidates[0]
        elif len(candidates) > 1:
            print("MULTIPLE_NX_FOLDERS")
            for p in candidates:
                print(p)
            ap.error("more than one nx folder contains .big.nx archives; pass the correct folder explicitly")
        else:
            ap.error(f"no .big.nx archives found directly under {root} or in a nested nx folder")

    archives = sorted(p for p in root.glob("*.big.nx") if p.is_file())
    print("L.A. NOIRE .BIG.NX SHADER SIGNATURE SCAN — READ ONLY")
    print(f"root\t{root}")
    print(f"archives\t{len(archives)}")
    totals = collections.Counter()
    reports = []
    for archive in archives:
        index, rows = paired_offsets(archive)
        if not index:
            print(f"NO_INDEX\t{archive.name}")
            continue
        size = archive.stat().st_size
        valid = [(off, path, ln) for off, path, ln in rows if 0 <= off < size]
        totals["indexed_rows"] += len(rows)
        totals["valid_offsets"] += len(valid)
        # Scan only at listed offsets and cap each read window. No guessing of
        # member length or decompression is attempted here.
        with archive.open("rb") as f:
            for off, member, line_no in valid:
                f.seek(off)
                data = f.read(min(MAX_WINDOW, size - off))
                hit = next(((name, data.find(sig)) for sig, name in SIGNATURES if sig in data), None)
                if hit:
                    name, rel = hit
                    reports.append((archive.name, off, name, rel, member, line_no))
                    totals[name] += 1
    print("\nSUMMARY")
    for key, value in sorted(totals.items()):
        print(f"{key}\t{value}")
    print("\nSIGNATURE_HITS\tARCHIVE\tMEMBER_OFFSET\tFORMAT\tSIGNATURE_OFFSET\tINDEX_MEMBER\tINDEX_LINE")
    for row in reports[:min(args.limit, MAX_REPORT)]:
        print("\t".join(map(str, row)))
    if len(reports) > min(args.limit, MAX_REPORT):
        print(f"TRUNCATED\t{len(reports) - min(args.limit, MAX_REPORT)} additional hits")
    print("\nLIMITATIONS\tThis is a marker scan, not a .big.nx decoder. A hit is a candidate requiring format validation; no hit does not prove shaders are absent.")
    print("LIMITATIONS\tOffsets/index formats that do not match the observed text pattern are skipped. No member is decompressed and no shader map is generated.")

if __name__ == "__main__":
    main()
