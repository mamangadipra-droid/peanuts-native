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
ROW_RE = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*:\s*(?P<path>.+?)\s*$"
)


def sidecar_candidates(archive: pathlib.Path):
    return (
        archive.with_name(archive.name + ".offsets.txt"),
        archive.with_name(archive.name + ".offsets"),
        archive.with_name(archive.name + ".index.txt"),
        archive.with_name(archive.name + ".marker"),
        archive.with_suffix(".offsets.txt"),
        archive.with_suffix(".offsets"),
    )


def diagnose_sidecars(archive: pathlib.Path):
    print(f"ARCHIVE_FILE\t{archive.name}\tbytes={archive.stat().st_size}")
    found = False
    for candidate in sidecar_candidates(archive):
        if not candidate.is_file():
            continue
        found = True
        try:
            size = candidate.stat().st_size
            with candidate.open("rb") as fh:
                head = fh.read(256)
            print(
                f"SIDECAR\t{candidate.name}\tbytes={size}\t"
                f"first256_hex={head[:64].hex()}"
            )
            if candidate.name.endswith((".txt", ".offsets")):
                preview = head.decode("utf-8", errors="replace").splitlines()
                for line in preview[:5]:
                    print(f"SIDECAR_LINE\t{line}")
        except OSError as exc:
            print(f"SIDECAR_ERROR\t{candidate.name}\t{exc}")
    if not found:
        print(f"NO_SIDECAR_MATCH\t{archive.name}")
        parent = archive.parent
        prefixes = (archive.name, archive.stem, archive.stem.replace(".big", ""))
        try:
            nearby = sorted(
                p.name for p in parent.iterdir()
                if any(prefix in p.name for prefix in prefixes)
            )
        except OSError as exc:
            print(f"DIR_LIST_ERROR\t{exc}")
        else:
            for name in nearby[:80]:
                print(f"NEARBY\t{name}")


def paired_offsets(archive: pathlib.Path):
    candidates = sidecar_candidates(archive)
    index = next(
        (p for p in candidates if p.is_file() and not p.name.endswith(".marker")),
        None,
    )
    if index is None:
        marker = archive.with_name(archive.name + ".marker")
        if marker.is_file():
            try:
                marker_data = marker.read_bytes()
                print(
                    f"MARKER_ONLY\t{marker.name}\tbytes={len(marker_data)}"
                    f"\thex={marker_data[:32].hex()}"
                )
            except OSError as exc:
                print(f"MARKER_READ_ERROR\t{marker.name}\t{exc}")
        print(f"NO_TEXT_INDEX\t{archive.name}")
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


def scan_one(archive, root, members, start, read_size):
    index, rows = paired_offsets(archive)
    if index is None:
        return collections.Counter(), []
    size = archive.stat().st_size
    valid = [(off, name, line) for off, name, line in rows if 0 <= off < size]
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
                print(f"PROGRESS\t{archive.name}\t{number}/{len(selected)}", flush=True)
    counts["indexed_rows"] = len(rows)
    counts["valid_offsets"] = len(valid)
    return counts, hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=pathlib.Path)
    parser.add_argument("--archive", help="Scan one .big.nx by basename")
    parser.add_argument("--diagnose-sidecars", action="store_true")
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
    print("\nSIGNATURE_HITS\tARCHIVE\tMEMBER_OFFSET\tFORMAT\tSIGNATURE_OFFSET\tINDEX_MEMBER\tINDEX_LINE")
    for hit in reports[:500]:
        print("\t".join(map(str, hit)))
    if len(reports) > 500:
        print(f"TRUNCATED\t{len(reports) - 500}")
    print("LIMITATIONS\tOnly raw bytes at indexed offsets are tested.")
    print("LIMITATIONS\tCompressed .chunk.nx members can hide signatures.")
    print("LIMITATIONS\tThis does not build shader_map.tsv or validate a game profile.")


if __name__ == "__main__":
    main()
