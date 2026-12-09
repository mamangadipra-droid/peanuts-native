#!/usr/bin/env python3
"""Read-only exact parent-path membership probe for BIG.NX sidecar rows.

This checks whether parent path strings attached to selected child rows also
occur as exact member paths elsewhere in the sidecar. It reports candidate
parent offsets and fixed-size raw prefixes only for exact path matches.
It does not infer physical containment, parent extents, or child ranges.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import pathlib
import re
import sys

SCANNER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", SCANNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {SCANNER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

MAX_WINDOW = 0x100
VALID_FAMILIES = ("graphics2", "gridtextures")


def family(member: str) -> str:
    low = member.lower()
    if low.endswith(".graphics.pvscell.chunk.nx"):
        return "graphics2"
    if low.endswith(".gridtextures.chunk.nx"):
        return "gridtextures"
    if low.endswith(".physics.chunk.nx"):
        return "physics"
    if "/scenecell/" in low and low.endswith(".chunk.nx"):
        return "scenecell"
    if low.endswith(".chunkpack.nx"):
        return "chunkpack"
    if low.endswith(".env.chunk.nx"):
        return "env"
    return "other"


def load_rows(path: pathlib.Path, archive_size: int):
    rows = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                raise ValueError(f"unparsed sidecar line {line_no}")
            offset, parent, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}")
            rows.append((offset, parent, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))}")
    if offsets != sorted(offsets):
        raise ValueError("sidecar offsets not strictly increasing")
    return rows


def choose_even(rows, count):
    if count >= len(rows):
        return rows
    if count == 1:
        return [rows[len(rows)//2]]
    last = len(rows)-1
    return [rows[(i*last)//(count-1)] for i in range(count)]


def parent_candidates(rows, wanted):
    by_member = {}
    for row in rows:
        by_member.setdefault(row[2], []).append(row)
    children = [row for row in rows if family(row[2]) == wanted and row[1]]
    parents = choose_even(children, min(32, len(children)))
    results = []
    for child in parents:
        exact = by_member.get(child[1], [])
        results.append((child, exact))
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--family", choices=VALID_FAMILIES, required=True)
    ap.add_argument("--window", type=lambda x: int(x, 0), default=0x100)
    ap.add_argument("--samples", type=int, default=12)
    args = ap.parse_args(argv)
    if not 0x20 <= args.window <= MAX_WINDOW:
        ap.error("--window must be 0x20..0x100")
    if not 1 <= args.samples <= 32:
        ap.error("--samples must be 1..32")

    archive = args.archive.expanduser()
    archive_size = archive.stat().st_size
    rows = load_rows(args.sidecar.expanduser(), archive_size)
    candidates = parent_candidates(rows, args.family)
    if not candidates:
        print("PARENT_PROBE\tNO_CHILD_ROWS_WITH_PARENT_TEXT")
        print("DONE_READ_ONLY")
        return 0

    selected = choose_even(candidates, min(args.samples, len(candidates)))
    print("LA_NOIRE_BIG_NX_PARENT_MEMBER_PROBE_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{archive_size}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"FAMILY\t{args.family}")
    print(f"CHILD_ROWS_WITH_PARENT_TEXT\t{sum(1 for r in rows if family(r[2]) == args.family and r[1])}")
    print(f"CHILD_SAMPLES\t{len(selected)}")
    print(f"WINDOW_BYTES\t{args.window}")
    parent_indexed = 0
    parent_missing = 0
    duplicate_parent_paths = 0
    with archive.open("rb") as stream:
        for index, (child, matches) in enumerate(selected, 1):
            child_offset, parent_path, child_member, child_line = child
            print(f"\nCHILD_SAMPLE\t{index}")
            print(f"CHILD_LINE\t{child_line}")
            print(f"CHILD_OFFSET\t0x{child_offset:x}")
            print(f"CHILD_MEMBER\t{child_member}")
            print(f"PARENT_TEXT\t{parent_path}")
            if not matches:
                parent_missing += 1
                print("PARENT_MEMBER_LOOKUP\tNOT_FOUND_EXACT_PATH")
                continue
            parent_indexed += 1
            if len(matches) > 1:
                duplicate_parent_paths += 1
            print(f"PARENT_MEMBER_LOOKUP\tEXACT_MATCHES={len(matches)}")
            for parent in matches:
                parent_offset, _parent_text, parent_member, parent_line = parent
                if parent_offset + args.window > archive_size:
                    print(f"PARENT_WINDOW\tREJECTED_EOF offset=0x{parent_offset:x}")
                    continue
                stream.seek(parent_offset)
                data = stream.read(args.window)
                if len(data) != args.window:
                    raise OSError(f"short parent read at {parent_offset:#x}")
                print(f"PARENT_LINE\t{parent_line}")
                print(f"PARENT_OFFSET\t0x{parent_offset:x}")
                print(f"PARENT_MEMBER\t{parent_member}")
                print(f"PARENT_FAMILY\t{family(parent_member)}")
                print(f"PARENT_PREFIX32\t{data[:32].hex(' ')}")
                print(f"PARENT_SHA256\t{hashlib.sha256(data).hexdigest()}")
    print("\nSUMMARY")
    print(f"PARENT_PATHS_WITH_EXACT_MEMBER_MATCH\t{parent_indexed}")
    print(f"PARENT_PATHS_WITHOUT_EXACT_MEMBER_MATCH\t{parent_missing}")
    print(f"DUPLICATED_EXACT_PARENT_MEMBER_PATHS\t{duplicate_parent_paths}")
    print("LIMITATION\tExact sidecar path equality does not prove byte-level physical nesting.")
    print("LIMITATION\tOnly fixed prefixes at independently indexed offsets are read.")
    print("LIMITATION\tNo parent/child boundary, extent, codec, extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"PARENT_PROBE_REJECTED\t{exc}", file=sys.stderr)
        raise SystemExit(2)
