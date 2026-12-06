#!/usr/bin/env python3
"""Low-memory read-only inventory and shader-marker scan for L.A. Noire .big.nx archives.

The offsets files use rows like:
  0 :  : intermediate/chunks/animation/example.animset.chunk.nx

This tool only inventories and checks a small prefix at each indexed member offset.
It does NOT decompress .chunk.nx members or build shader_map.tsv.
"""
from __future__ import annotations

import argparse
import collections
import pathlib
import re
import sys

SIGNATURES = (
    (bytes.fromhex("91688619"), "GLSLC"),
    (b"BNSH\0\0\0\0", "BNSH"),
    (b"BAHS", "BAHS"),
    (bytes.fromhex("03022307"), "SPIR-V"),
)
# Read only a small prefix per member to keep RAM and I/O low on Android.
READ_SIZE = 256 * 1024
MAX_REPORT = 500
ROW_RE = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*:\s*(?P<path>.+?)\s*$"
)


def paired_offsets(archive: pathlib.Path):
    index = archive.with_name(archive.name + ".offsets.txt")
    if not index.is_file():
        return None, []
    rows = []
    try:
        with index.open("r", encoding="utf-8", errors="replace") as stream:
            for line_no, line in enumerate(stream, 1):
                match = ROW_RE.match(line)
                if not match:
                    continue
                token = match.group("offset")
                offset = int(token, 16) if token.lower().startswith("0x") else int(token)
                member = match.group("path").strip()
                if member:
                    rows.append((offset, member, line_no))
    except OSError as exc:
        print(f"INDEX_READ_ERROR\t{index.name}\t{exc}", file=sys.stderr)
        return index, []
    return index, rows


def scan_archive(
    archive: pathlib.Path,
    root: pathlib.Path,
    max_members: int | None,
    read_size: int,
    start_member: int,
):
    index, rows = paired_offsets(archive)
    if index is None:
        print(f"NO_INDEX\\t{archive.relative_to(root)}")
        return collections.Counter(), []

    try:
        size = archive.stat().st_size
    except OSError as exc:
        print(f"ARCHIVE_STAT_ERROR\\t{archive.name}\\t{exc}")
        return collections.Counter(), []

    valid = [(off, member, line) for off, member, line in rows if 0 <= off < size]
    start_at = max(0, start_member)
    selected = valid[start_at:] if max_members is None else valid[start_at:start_at + max_members]
    counts = collections.Counter()
    hits = []

    print(
        f"ARCHIVE\\t{archive.relative_to(root)}\\tbytes={size}\\t"
        f"index_rows={len(rows)}\\tvalid_offsets={len(valid)}\\t"
        f"start_member={start_at}\\tscanned={len(selected)}",
        flush=True,
    )

    try:
        with archive.open("rb") as stream:
            for number, (offset, member, line_no) in enumerate(selected, 1):
                stream.seek(offset)
                data = stream.read(min(read_size, size - offset))
                counts["scanned_members"] += 1
                for signature, name in SIGNATURES:
                    position = data.find(signature)
                    if position >= 0:
                        hits.append((
                            archive.relative_to(root).as_posix(),
                            offset, name, position, member, line_no
                        ))
                        counts[name] += 1
                        break
                if number % 1000 == 0:
                    print(
                        f"PROGRESS\\t{archive.name}\\t{number}/{len(selected)}",
                        flush=True,
                    )
    except OSError as exc:
        print(f"ARCHIVE_READ_ERROR\\t{archive.name}\\t{exc}")

    counts["indexed_rows"] += len(rows)
    counts["valid_offsets"] += len(valid)
    return counts, hits

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=pathlib.Path)
    parser.add_argument("--archive", help="Scan only the named .big.nx archive")
    parser.add_argument("--start-member", type=int, default=0,\n                        help="Zero-based starting row within each archive")\n    parser.add_argument("--start-member", type=int, default=0,
                        help="Zero-based starting row within each archive")
    parser.add_argument("--max-members", type=int, default=2000,
                        help="Maximum members per archive; use 0 for all (default: 2000)")
    parser.add_argument("--read-size", type=int, default=READ_SIZE,
                        help="Bytes read at each member offset (default: 262144)")
    args = parser.parse_args()

    if args.read_size < 64 or args.read_size > 4 * 1024 * 1024:
        parser.error("--read-size must be between 64 and 4194304")
    global_read_size = args.read_size

    root = args.directory.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")
    archives = sorted(p for p in root.rglob("*.big.nx") if p.is_file())
    if args.archive:
        archives = [p for p in archives if p.name == args.archive]
        if not archives:
            parser.error(f"archive not found: {args.archive}")
    if not archives:
        parser.error(f"no .big.nx archives found under {root}")

    max_members = None if args.max_members == 0 else args.max_members
    print("L.A. NOIRE .BIG.NX LOW-MEMORY SHADER MARKER SCAN — READ ONLY")
    print(f"root\t{root}")
    print(f"archives\t{len(archives)}")
    totals = collections.Counter()
    reports = []
    for archive in archives:
        counts, hits = scan_archive(
            archive, root, max_members, args.read_size, args.start_member
        )
        totals.update(counts)
        reports.extend(hits)

    print("\nSUMMARY")
    for key, value in sorted(totals.items()):
        print(f"{key}\t{value}")
    print("\nSIGNATURE_HITS\tARCHIVE\tMEMBER_OFFSET\tFORMAT\tSIGNATURE_OFFSET\tINDEX_MEMBER\tINDEX_LINE")
    for row in reports[:MAX_REPORT]:
        print("\t".join(map(str, row)))
    if len(reports) > MAX_REPORT:
        print(f"TRUNCATED\t{len(reports) - MAX_REPORT} additional hits")
    print("LIMITATIONS\tA marker hit is only a candidate, not proof of a standalone shader.")
    print("LIMITATIONS\tThis scan does not decompress .chunk.nx or generate shader_map.tsv.")
    print("LIMITATIONS\tThe default scans at most 2000 indexed members per archive.")
    print("LIMITATIONS\tNo hit does not prove shaders are absent.")


if __name__ == "__main__":
    main()
