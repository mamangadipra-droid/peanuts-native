#!/usr/bin/env python3
"""Read-only, staged inventory and signature scan for L.A. Noire .big.nx indexes.

Index rows are: OFFSET :  : member/path.chunk.nx
No archive is decompressed by this tool. The scan checks a bounded byte window
at indexed offsets only; it cannot prove absence of shader code in compressed
members.
"""
from __future__ import annotations
import argparse
import collections
import pathlib
import re
import sys

SIGNATURES = (
    (bytes.fromhex("91688619"), "GLSLC"),
    (b"BNSH\\0\\0\\0\\0", "BNSH"),
    (b"BAHS", "BAHS"),
    (bytes.fromhex("03022307"), "SPIR-V"),
)
DEFAULT_READ_SIZE = 256 * 1024
MAX_READ_SIZE = 4 * 1024 * 1024
ROW_RE = re.compile(r"^\\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\\s*:\\s*:\\s*(?P<path>.+?)\\s*$")


def paired_offsets(archive: pathlib.Path):
    candidates = (
        archive.with_name(archive.name + ".offsets.txt"),
        archive.with_name(archive.name + ".index.txt"),
        archive.with_suffix(".offsets.txt"),
    )
    index = next((p for p in candidates if p.is_file()), None)
    if index is None:
        marker = archive.with_name(archive.name + ".marker")
        if marker.is_file():
            try:
                marker_data = marker.read_bytes()
                preview = marker_data[:32].hex()
                print(f"MARKER_ONLY\\t{marker.name}\\tbytes={len(marker_data)}\\thex={preview}")
            except OSError as exc:
                print(f"MARKER_READ_ERROR\\t{marker.name}\\t{exc}")
        print(f"NO_TEXT_INDEX\\t{archive.name}")
        return None, []
    rows = []
    try:
        with index.open("r", encoding="utf-8", errors="replace") as stream:
            for line_no, line in enumerate(stream, 1):
                m = ROW_RE.match(line)
                if not m:
                    continue
                raw = m.group("offset")
                off = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
                member = m.group("path").strip()
                if member:
                    rows.append((off, member, line_no))
    except OSError as exc:
        print(f"INDEX_READ_ERROR\\t{index.name}\\t{exc}", file=sys.stderr)
        return index, []
    return index, rows


def scan_one(archive, root, members, start, read_size, gap):
    index, rows = paired_offsets(archive)
    if index is None:
        print(f"NO_INDEX\\t{archive.relative_to(root)}")
        return collections.Counter(), []
    size = archive.stat().st_size
    valid = [(off, name, line) for off, name, line in rows if 0 <= off < size]
    selected = valid[start:] if members == 0 else valid[start:start + members]
    counts, hits = collections.Counter(), []
    print(
        f"ARCHIVE\\t{archive.relative_to(root)}\\tbytes={size}\\t"
        f"index_rows={len(rows)}\\tvalid_offsets={len(valid)}\\t"
        f"start_member={start}\\tscanned={len(selected)}",
        flush=True,
    )
    with archive.open("rb") as stream:
        for i, (off, name, line_no) in enumerate(selected, 1):
            stream.seek(off)
            data = stream.read(min(read_size, size - off))
            counts["scanned_members"] += 1
            for sig, fmt in SIGNATURES:
                pos = data.find(sig)
                if pos >= 0:
                    hits.append((archive.relative_to(root).as_posix(), off, fmt, pos, name, line_no))
                    counts[fmt] += 1
                    break
            if i % gap == 0:
                print(f"PROGRESS\\t{archive.name}\\t{i}/{len(selected)}", flush=True)
    counts["indexed_rows"] = len(rows)
    counts["valid_offsets"] = len(valid)
    return counts, hits


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory", type=pathlib.Path)
    ap.add_argument("--archive", help="Scan one .big.nx file by basename")
    ap.add_argument("--list-priority", action="store_true", help="Print recommended archive order and exit")
    ap.add_argument("--start-member", type=int, default=0)
    ap.add_argument("--max-members", type=int, default=2000, help="0 scans remaining members")
    ap.add_argument("--read-size", type=int, default=DEFAULT_READ_SIZE)
    args = ap.parse_args()
    if args.start_member < 0 or args.max_members < 0:
        ap.error("member limits cannot be negative")
    if not 64 <= args.read_size <= MAX_READ_SIZE:
        ap.error(f"--read-size must be between 64 and {MAX_READ_SIZE}")
    if args.list_priority:
        print("PRIORITY_ARCHIVES")
        for name in ["populated.bd.big.nx","characters.big.nx","props.big.nx","props.high.big.nx","vehicles.big.nx","reftextures_characters.big.nx","reftextures_populated.big.nx","ui_streamed_textures.big.nx","populated.lowlodenv.big.nx","animationsets.big.nx"]:
            print(name)
        return
    root = args.directory.expanduser().resolve()
    if not root.is_dir():
        ap.error(f"not a directory: {root}")
    archives = sorted(p for p in root.rglob("*.big.nx") if p.is_file())
    if args.archive:
        archives = [p for p in archives if p.name == args.archive]
        if not archives:
            ap.error(f"archive not found: {args.archive}")
    if not archives:
        ap.error(f"no .big.nx archives found under {root}")
    print("L.A. NOIRE .BIG.NX READ-ONLY STAGED SCAN")
    print(f"root\\t{root}")
    print(f"archives\\t{len(archives)}")
    total, hits = collections.Counter(), []
    for archive in archives:
        c, h = scan_one(archive, root, args.max_members, args.start_member, args.read_size, 1000)
        total.update(c)
        hits.extend(h)
    print("\\nSUMMARY")
    for key, value in sorted(total.items()):
        print(f"{key}\\t{value}")
    print("\\nSIGNATURE_HITS\\tARCHIVE\\tMEMBER_OFFSET\\tFORMAT\\tSIGNATURE_OFFSET\\tINDEX_MEMBER\\tINDEX_LINE")
    for hit in hits[:500]:
        print("\\t".join(map(str, hit)))
    if len(hits) > 500:
        print(f"TRUNCATED\\t{len(hits) - 500}")
    print("LIMITATIONS\\tChecks only raw bytes at index offsets; compressed .chunk.nx payloads may hide shader markers.")
    print("LIMITATIONS\\tDoes not generate shader_map.tsv or confirm a compatible game profile.")


if __name__ == "__main__":
    main()
