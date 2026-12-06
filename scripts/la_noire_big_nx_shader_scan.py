#!/usr/bin/env python3
"""Read-only sidecar diagnostics and bounded raw signature scan for L.A. Noire.

Observed text index rows look like:
  0 :  : intermediate/chunks/animation/example.animset.chunk.nx

The populated.bd sidecar may be a distinct generated text file; use
--diagnose-sidecars to print nearby sidecar candidates and their first lines.
No decompression or writes to game content are performed.
"""
from __future__ import annotations

import argparse
import collections
import pathlib
import re
import sys

SIGNATURES = (
    (bytes.fromhex("91688619"), "GLSLC"),
    (b"BNSH\x00\x00\x00\x00", "BNSH"),
    (b"BAHS", "BAHS"),
    (bytes.fromhex("03022307"), "SPIR-V"),
)
DEFAULT_READ_SIZE = 256 * 1024
MAX_READ_SIZE = 4 * 1024 * 1024
ROW_PATTERNS = (
    # Simple archive index: OFFSET :  : member path
    re.compile(r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*:\s*(?P<member>.+?)\s*$"),
    # Packed archive index: OFFSET : outer container : inner member
    re.compile(r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*(?P<container>[^:]+?)\s*:\s*(?P<member>.+?)\s*$"),
)


def parse_index_line(line):
    for pattern in ROW_PATTERNS:
        match = pattern.match(line)
        if not match:
            continue
        raw_offset = match.group("offset")
        offset = int(raw_offset, 16) if raw_offset.lower().startswith("0x") else int(raw_offset)
        container = (match.groupdict().get("container") or "").strip()
        member = match.group("member").strip()
        return offset, container, member
    return None


def paired_offsets(archive: pathlib.Path):
    index = archive.with_name(archive.name + ".offsets.txt")
    if not index.is_file():
        print(f"NO_TEXT_INDEX\t{archive.name}")
        return None, []
    rows = []
    try:
        with index.open("r", encoding="utf-8", errors="replace") as stream:
            for line_no, line in enumerate(stream, 1):
                parsed = parse_index_line(line)
                if parsed is None:
                    continue
                offset, container, member = parsed
                rows.append((offset, container, member, line_no))
    except OSError as exc:
        print(f"INDEX_READ_ERROR\t{index.name}\t{exc}", file=sys.stderr)
        return index, []
    return index, rows


def diagnose_sidecars(archive: pathlib.Path):
    """Print bounded sidecar previews and parsed index rows."""
    candidates = (
        archive.with_name(archive.name + ".offsets.txt"),
        archive.with_name(archive.name + ".marker"),
    )
    print(f"DIAGNOSE_ARCHIVE\\t{archive.name}\\tbytes={archive.stat().st_size}")
    for candidate in candidates:
        if not candidate.is_file():
            print(f"SIDECAR_MISSING\\t{candidate.name}")
            continue
        try:
            size = candidate.stat().st_size
            with candidate.open("rb") as stream:
                preview = stream.read(4096)
            print(
                f"SIDECAR\\t{candidate.name}\\tbytes={size}"
                f"\\tpreview_bytes={len(preview)}\\tfirst_hex={preview[:64].hex()}"
            )
            if candidate.name.endswith(".offsets.txt"):
                text_preview = preview.decode("utf-8", errors="replace")
                for line_no, line in enumerate(text_preview.splitlines()[:20], 1):
                    parsed = parse_index_line(line)
                    if parsed is None:
                        print(f"SIDECAR_LINE\\t{line_no}\\tUNPARSED\\t{line}")
                    else:
                        offset, container, member = parsed
                        print(
                            f"SIDECAR_LINE\\t{line_no}\\toffset={offset}"
                            f"\\tcontainer={container}\\tmember={member}"
                        )
        except OSError as exc:
            print(f"SIDECAR_READ_ERROR\\t{candidate.name}\\t{exc}", file=sys.stderr)




def diagnose_index_only(archive: pathlib.Path):
    """Inspect a companion text index even when no matching .big.nx exists."""
    index = archive.with_name(archive.name + ".offsets.txt")
    print(f"DIAGNOSE_INDEX\\t{index.name}")
    if not index.is_file():
        print(f"SIDECAR_MISSING\\t{index}")
        return
    try:
        size = index.stat().st_size
        with index.open("rb") as stream:
            preview = stream.read(4096)
        print(f"SIDECAR\\t{index.name}\\tbytes={size}\\tpreview_bytes={len(preview)}\\tfirst_hex={preview[:64].hex()}")
        decoded = preview.decode("utf-8", errors="replace")
        parsed_count = 0
        for line_no, line in enumerate(decoded.splitlines()[:20], 1):
            parsed = parse_index_line(line)
            if parsed is None:
                print(f"SIDECAR_LINE\\t{line_no}\\tUNPARSED\\t{line}")
            else:
                offset, container, member = parsed
                parsed_count += 1
                print(f"SIDECAR_LINE\\t{line_no}\\toffset={offset}\\tcontainer={container}\\tmember={member}")
        print(f"PREVIEW_PARSED_ROWS\\t{parsed_count}")
    except OSError as exc:
        print(f"SIDECAR_READ_ERROR\\t{exc}", file=sys.stderr)



def summarize_index(archive: pathlib.Path):
    """Summarize a full text index without reading the binary archive."""
    index = archive.with_name(archive.name + ".offsets.txt")
    print(f"SUMMARIZE_INDEX\\t{index.name}")
    if not index.is_file():
        print(f"SIDECAR_MISSING\\t{index}")
        return 2
    rows = []
    unparsed = 0
    try:
        with index.open("r", encoding="utf-8", errors="replace") as stream:
            for line_no, line in enumerate(stream, 1):
                parsed = parse_index_line(line)
                if parsed is None:
                    if line.strip():
                        unparsed += 1
                    continue
                offset, container, member = parsed
                rows.append((offset, container, member, line_no))
    except OSError as exc:
        print(f"SIDECAR_READ_ERROR\\t{exc}", file=sys.stderr)
        return 2

    offsets = [row[0] for row in rows]
    unique_offsets = sorted(set(offsets))
    monotonic = all(a <= b for a, b in zip(offsets, offsets[1:]))
    duplicates = len(offsets) - len(unique_offsets)
    container_rows = sum(bool(row[1]) for row in rows)
    chunkpacks = sum(row[1].lower().endswith(".chunkpack.nx") for row in rows)
    members_chunk = sum(row[2].lower().endswith(".chunk.nx") for row in rows)
    print(f"SIDECAR_BYTES\\t{index.stat().st_size}")
    print(f"PARSED_ROWS\\t{len(rows)}")
    print(f"UNPARSED_NONEMPTY_LINES\\t{unparsed}")
    print(f"UNIQUE_OFFSETS\\t{len(unique_offsets)}")
    print(f"DUPLICATE_OFFSETS\\t{duplicates}")
    print(f"OFFSETS_NONDECREASING\\t{monotonic}")
    print(f"ROWS_WITH_OUTER_CONTAINER\\t{container_rows}")
    print(f"OUTER_CHUNKPACK_PATHS\\t{chunkpacks}")
    print(f"INNER_CHUNK_PATHS\\t{members_chunk}")
    if offsets:
        print(f"OFFSET_MIN\\t{min(offsets)}")
        print(f"OFFSET_MAX\\t{max(offsets)}")
        print(f"OFFSET_LAST_IN_FILE\\t{offsets[-1]}")
    for label, subset in (
        ("FIRST", rows[:5]),
        ("LAST", rows[-5:]),
    ):
        for offset, container, member, line_no in subset:
            print(
                f"{label}_ROW\\tline={line_no}\\toffset={offset}"
                f"\\tcontainer={container}\\tmember={member}"
            )
    return 0


def scan_one(archive, root, members, start, read_size):
    index, rows = paired_offsets(archive)
    if index is None:
        return collections.Counter(), []
    size = archive.stat().st_size
    valid = [(off, container, member, line) for off, container, member, line in rows if 0 <= off < size]
    selected = valid[start:] if members == 0 else valid[start:start + members]
    counts = collections.Counter()
    hits = []
    print(
        f"ARCHIVE\t{archive.relative_to(root)}\tbytes={size}\t"
        f"index_file={index.name}\tindex_rows={len(rows)}\t"
        f"valid_offsets={len(valid)}\tstart_member={start}\tscanned={len(selected)}",
        flush=True,
    )
    with archive.open("rb") as stream:
        for number, (offset, container, member, line_no) in enumerate(selected, 1):
            stream.seek(offset)
            data = stream.read(min(read_size, size - offset))
            counts["scanned_members"] += 1
            for signature, name in SIGNATURES:
                position = data.find(signature)
                if position >= 0:
                    hits.append((
                        archive.relative_to(root).as_posix(),
                        offset, name, position, container, member, line_no
                    ))
                    counts[name] += 1
                    break
            if number % 1000 == 0:
                print(f"PROGRESS\t{archive.name}\t{number}/{len(selected)}", flush=True)
    counts["indexed_rows"] = len(rows)
    counts["valid_offsets"] = len(valid)
    return counts, hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=pathlib.Path)
    parser.add_argument("--archive", help="Scan one .big.nx by basename")
    parser.add_argument("--diagnose-sidecars", action="store_true")
    parser.add_argument("--diagnose-index", help="inspect first 20 rows of one named .big.nx.offsets.txt")
    parser.add_argument("--summarize-index", help="summarize every row of one named .big.nx.offsets.txt without reading archive bytes")
    parser.add_argument("--start-member", type=int, default=0)
    parser.add_argument("--max-members", type=int, default=2000,
                        help="0 scans all remaining indexed members")
    parser.add_argument("--read-size", type=int, default=DEFAULT_READ_SIZE)
    args = parser.parse_args()

    if args.start_member < 0 or args.max_members < 0:
        parser.error("member limits cannot be negative")
    if not 64 <= args.read_size <= MAX_READ_SIZE:
        parser.error(f"--read-size must be between 64 and {MAX_READ_SIZE}")

    root = args.directory.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")

    archives = sorted(p for p in root.rglob("*.big.nx") if p.is_file())
    if args.archive:
        archives = [p for p in archives if p.name == args.archive]
        if not archives:
            parser.error(f"archive not found: {args.archive}")

    if args.summarize_index:
        if not args.summarize_index.endswith(".big.nx"):
            parser.error("--summarize-index expects an archive basename ending in .big.nx")
        return summarize_index(root / args.summarize_index)
    if args.diagnose_index:
        if not args.diagnose_index.endswith(".big.nx"):
            parser.error("--diagnose-index expects an archive basename ending in .big.nx")
        diagnose_index_only(root / args.diagnose_index)
        return
    if args.diagnose_sidecars:
        for archive in archives:
            diagnose_sidecars(archive)
        return
    if not archives:
        parser.error(f"no .big.nx archives found under {root}")

    print("L.A. NOIRE .BIG.NX READ-ONLY STAGED SCAN")
    print(f"root\t{root}")
    print(f"archives\t{len(archives)}")
    total = collections.Counter()
    reports = []
    max_members = args.max_members
    for archive in archives:
        counts, hits = scan_one(
            archive, root, max_members, args.start_member, args.read_size
        )
        total.update(counts)
        reports.extend(hits)

    print("\nSUMMARY")
    for key, value in sorted(total.items()):
        print(f"{key}\t{value}")
    print("\nSIGNATURE_HITS\tARCHIVE\tMEMBER_OFFSET\tFORMAT\tSIGNATURE_OFFSET\tCONTAINER\tINDEX_MEMBER\tINDEX_LINE")
    for hit in reports[:500]:
        print("\t".join(map(str, hit)))
    if len(reports) > 500:
        print(f"TRUNCATED\t{len(reports) - 500}")
    print("LIMITATIONS\tOnly raw bytes at indexed offsets are tested.")
    print("LIMITATIONS\tCompressed .chunk.nx members can hide signatures.")
    print("LIMITATIONS\tThis does not build shader_map.tsv or validate a game profile.")


if __name__ == "__main__":
    main()
