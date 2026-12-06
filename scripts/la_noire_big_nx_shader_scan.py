#!/usr/bin/env python3
"""Read-only inventory and shader-marker scan for extracted L.A. Noire archives.

Usage:
  python3 la_noire_big_nx_shader_scan.py "/path/to/romfs" [--limit 120]

Accepts a RomFS root, its "final" directory, or the exact directory containing
.big.nx archives. Finds archive files recursively and pairs them with
.offsets.txt indexes. This is an inventory/marker scan, not an archive decoder.
"""
from __future__ import annotations
import argparse
import collections
import pathlib
import re

SIGNATURES = (
    (b"\\x91\\x68\\x86\\x19", "GLSLC"),
    (b"BNSH\\0\\0\\0\\0", "BNSH"),
    (b"BAHS", "BAHS"),
    (bytes.fromhex("03022307"), "SPIR-V"),
)
MAX_WINDOW = 4 << 20
MAX_REPORT = 500

def paired_offsets(archive: pathlib.Path):
    index = archive.with_name(archive.name + ".offsets.txt")
    if not index.is_file():
        return None, []
    rows = []
    pattern = re.compile(r"(?P<offset>\\d+)\\s+.*?(?P<path>(?:nx/|/)[^\\t\\r\\n]+|[^\\t\\r\\n]+\\.chunk(?:pack)?\\.nx)")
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

    archives = sorted(p for p in root.rglob("*.big.nx") if p.is_file())
    if not archives:
        ap.error(f"no .big.nx archives found anywhere under {root}")

    print("L.A. NOIRE .BIG.NX INVENTORY + SHADER SIGNATURE SCAN — READ ONLY")
    print(f"root\\t{root}")
    print(f"archives\\t{len(archives)}")
    totals = collections.Counter()
    reports = []
    for archive in archives:
        index, rows = paired_offsets(archive)
        if not index:
            print(f"NO_INDEX\\t{archive.relative_to(root)}")
            continue
        size = archive.stat().st_size
        valid = [(off, path, ln) for off, path, ln in rows if 0 <= off < size]
        totals["indexed_rows"] += len(rows)
        totals["valid_offsets"] += len(valid)
        with archive.open("rb") as f:
            for off, member, line_no in valid:
                f.seek(off)
                data = f.read(min(MAX_WINDOW, size - off))
                hit = next(((name, data.find(sig)) for sig, name in SIGNATURES if sig in data), None)
                if hit:
                    name, rel = hit
                    reports.append((archive.relative_to(root).as_posix(), off, name, rel, member, line_no))
                    totals[name] += 1
    print("\\nSUMMARY")
    for key, value in sorted(totals.items()):
        print(f"{key}\\t{value}")
    print("\\nSIGNATURE_HITS\\tARCHIVE\\tMEMBER_OFFSET\\tFORMAT\\tSIGNATURE_OFFSET\\tINDEX_MEMBER\\tINDEX_LINE")
    for row in reports[:min(args.limit, MAX_REPORT)]:
        print("\\t".join(map(str, row)))
    if len(reports) > min(args.limit, MAX_REPORT):
        print(f"TRUNCATED\\t{len(reports) - min(args.limit, MAX_REPORT)} additional hits")
    print("\\nLIMITATIONS\\tA hit is only a candidate; the 4 MiB window can include adjacent packed records.")
    print("LIMITATIONS\\tThe script does not decode/decompress .chunk.nx members or generate shader_map.tsv.")
    print("LIMITATIONS\\tNo hit does not prove shaders are absent.")

if __name__ == "__main__":
    main()
