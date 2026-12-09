#!/usr/bin/env python3
"""Read-only parent-container census split by candidate tail-index coverage.

Compares sidecar parent labels for rows covered by the candidate BIG.NX
0x14/+0x0c/u32*16 sequence vs uncovered rows. Reports blank/nonblank parent
counts, unique parent counts, member-family counts, parent suffixes, shared
parent counts, and a few parent groups with covered/uncovered siblings.
Parent path strings are descriptive labels only, not proof of physical bounds.
No archive bytes are read and no files are written.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
from collections import Counter, defaultdict

SCANNER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", SCANNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {SCANNER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

STRIDE = 0x14
FIELD = 0x0c
MAX_TAIL = 0x40000


def family(member: str) -> str:
    low = member.lower()
    if "physics" in low:
        return "physics"
    if "gridtextures" in low:
        return "gridtextures"
    if "pvscell" in low:
        return "graphics_pvscell"
    if "scenecell" in low:
        return "scenecell"
    return "generic"


def load_rows(path: pathlib.Path, archive_size: int):
    rows = []
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is None:
                continue
            offset, parent, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}")
            rows.append((offset, parent, member, line_no, family(member)))
    if len(rows) != 7722 or len({row[0] for row in rows}) != 7722:
        raise ValueError(f"sidecar census mismatch rows={len(rows)}")
    return rows


def covered_offsets(data: bytes, tail_start: int, rows):
    targets = {row[0]: row for row in rows}
    covered = set()
    for local in range(0, len(data) - STRIDE + 1, STRIDE):
        value = int.from_bytes(data[local + FIELD:local + FIELD + 4], "little")
        if value:
            target = value * 16
            if target in targets:
                covered.add(target)
    return covered


def summarize_rows(rows):
    parents = defaultdict(list)
    by_family = Counter(row[4] for row in rows)
    blank = sum(not row[1] for row in rows)
    nonblank = len(rows) - blank
    for row in rows:
        if row[1]:
            parents[row[1]].append(row)
    parent_suffixes = Counter(pathlib.PurePosixPath(parent).suffix for parent in parents)
    return {
        "rows": len(rows), "blank_parent_rows": blank, "nonblank_parent_rows": nonblank,
        "unique_nonblank_parents": len(parents), "families": dict(sorted(by_family.items())),
        "parent_suffixes": dict(sorted(parent_suffixes.items())), "parents": parents,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", type=pathlib.Path, required=True)
    ap.add_argument("--tail-size", type=lambda s: int(s, 0), default=0x11A50)
    ap.add_argument("--show-shared", type=int, default=20)
    args = ap.parse_args()
    size = args.archive.expanduser().stat().st_size
    if not 4 <= args.tail_size <= min(size, MAX_TAIL):
        ap.error(f"--tail-size must be 4..0x{min(size, MAX_TAIL):x}")
    if not 0 <= args.show_shared <= 100:
        ap.error("--show-shared must be 0..100")

    rows = load_rows(args.sidecar.expanduser(), size)
    tail_start = size - args.tail_size
    with args.archive.expanduser().open("rb") as stream:
        stream.seek(tail_start)
        data = stream.read(args.tail_size)
    if len(data) != args.tail_size:
        raise OSError("short tail read")
    covered = covered_offsets(data, tail_start, rows)
    covered_rows = [row for row in rows if row[0] in covered]
    uncovered_rows = [row for row in rows if row[0] not in covered]
    cov = summarize_rows(covered_rows)
    uncov = summarize_rows(uncovered_rows)

    print("LA_NOIRE_BIG_NX_PARENT_COVERAGE_CENSUS_READ_ONLY")
    print(f"ARCHIVE_BYTES {size}")
    print(f"SIDECAR_ROWS {len(rows)}")
    print(f"COVERED_ROWS {cov['rows']} UNCOVERED_ROWS {uncov['rows']}")
    for label, item in (("COVERED", cov), ("UNCOVERED", uncov)):
        print(f"{label}_BLANK_PARENT_ROWS {item['blank_parent_rows']}")
        print(f"{label}_NONBLANK_PARENT_ROWS {item['nonblank_parent_rows']}")
        print(f"{label}_UNIQUE_NONBLANK_PARENTS {item['unique_nonblank_parents']}")
        print(f"{label}_FAMILY_COUNTS {item['families']}")
        print(f"{label}_PARENT_SUFFIXES {item['parent_suffixes']}")

    covered_parents = cov["parents"]
    uncovered_parents = uncov["parents"]
    shared = sorted(set(covered_parents) & set(uncovered_parents),
                    key=lambda parent: len(covered_parents[parent]) + len(uncovered_parents[parent]),
                    reverse=True)
    print(f"SHARED_PARENTS_WITH_BOTH_COVERED_AND_UNCOVERED {len(shared)}")
    for parent in shared[:args.show_shared]:
        crows, urows = covered_parents[parent], uncovered_parents[parent]
        print(f"PARENT {parent} covered={len(crows)} uncovered={len(urows)} "
              f"covered_families={dict(Counter(row[4] for row in crows))} "
              f"uncovered_families={dict(Counter(row[4] for row in urows))}")
        for row in (crows[:2] + urows[:2]):
            print(f"  {'COVERED' if row in crows else 'UNCOVERED'} line={row[3]} "
                  f"offset=0x{row[0]:x} family={row[4]} member={row[2]}")
    if len(shared) > args.show_shared:
        print(f"SHARED_PARENTS_TRUNCATED {len(shared)-args.show_shared}")
    print("LIMITATION parent labels are textual grouping only, not physical container boundaries.")
    print("LIMITATION no payload interpretation, extraction, decompression, or writes.")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
