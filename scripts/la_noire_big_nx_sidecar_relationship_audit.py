#!/usr/bin/env python3
"""Read-only whole-sidecar path relationship audit for the L.A. Noire BIG.NX index.

This tool parses the sidecar's offset, optional container path, and member path.
It reports path metadata and relationships only. It never opens the archive,
computes member sizes, extracts bytes, or decompresses data.
"""
from __future__ import annotations

import argparse
import collections
import pathlib
import re
import sys

ROW = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?:(?P<container>[^:]*?)\s*:\s*)?"
    r"(?P<member>.+?)\s*$"
)


def classify(path: str) -> str:
    name = path.lower()
    suffixes = (
        (".graphics.pvscell.chunk.nx", "graphics_pvscell"),
        (".physics.chunk.nx", "physics"),
        (".gridtextures.chunk.nx", "gridtextures"),
        (".env.chunk.nx", "env"),
        (".chunkpack.nx", "chunkpack"),
        (".chunk.nx", "generic_chunk"),
    )
    for suffix, category in suffixes:
        if name.endswith(suffix):
            return category
    return "other"


def parse(path: pathlib.Path):
    rows = []
    seen_offsets = set()
    unparsed = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = ROW.match(line.rstrip("\r\n"))
            if not match:
                unparsed.append(line_no)
                continue
            raw = match.group("offset")
            offset = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
            container = (match.group("container") or "").strip()
            member = match.group("member").strip()
            if offset in seen_offsets:
                raise ValueError(f"duplicate offset {offset:#x} at line {line_no}")
            seen_offsets.add(offset)
            rows.append((offset, container, member, line_no))
    if unparsed:
        raise ValueError(f"unparsed non-empty lines: {unparsed[:20]} (total {len(unparsed)})")
    if rows != sorted(rows, key=lambda row: row[0]):
        raise ValueError("sidecar offsets are not in ascending order")
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sidecar", type=pathlib.Path)
    ap.add_argument("--top", type=int, default=25,
                    help="maximum number of parent groups to print (default 25)")
    args = ap.parse_args(argv)
    if not 1 <= args.top <= 100:
        ap.error("--top must be in 1..100")

    try:
        rows = parse(args.sidecar.expanduser())
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"AUDIT_REJECTED\t{exc}", file=sys.stderr)
        return 2

    container_counts = collections.Counter(
        classify(row[1]) for row in rows if row[1]
    )
    member_counts = collections.Counter(classify(row[2]) for row in rows)
    parents = collections.defaultdict(list)
    exact_pairs = collections.Counter()
    member_paths = collections.Counter(row[2] for row in rows)
    container_paths = collections.Counter(row[1] for row in rows if row[1])

    for offset, container, member, line_no in rows:
        if container:
            parents[container].append((offset, member, line_no))
            exact_pairs[(container, member)] += 1

    child_histogram = collections.Counter(len(children) for children in parents.values())
    reused_children = sum(count > 1 for count in member_paths.values())
    repeated_pairs = [(pair, count) for pair, count in exact_pairs.items() if count > 1]
    parent_appears_as_member = sorted(
        path for path in container_paths if path in member_paths
    )
    parent_suffixes = collections.Counter(classify(path) for path in parents)

    print("LA_NOIRE_BIG_NX_SIDECAR_RELATIONSHIP_AUDIT_READ_ONLY")
    print(f"SIDECAR\t{args.sidecar}")
    print(f"PARSED_ROWS\t{len(rows)}")
    print(f"UNIQUE_OFFSETS\t{len({row[0] for row in rows})}")
    print(f"UNIQUE_MEMBER_PATHS\t{len(member_paths)}")
    print(f"BLANK_CONTAINER_ROWS\t{sum(not row[1] for row in rows)}")
    print(f"NONBLANK_CONTAINER_ROWS\t{sum(bool(row[1]) for row in rows)}")
    print(f"UNIQUE_CONTAINER_PATHS\t{len(container_paths)}")
    print(f"UNIQUE_PARENT_PATHS_WITH_CHILDREN\t{len(parents)}")
    print(f"REPEATED_MEMBER_PATH_VALUES\t{reused_children}")
    print(f"REPEATED_PARENT_CHILD_PAIRS\t{len(repeated_pairs)}")
    print(f"CONTAINER_PATHS_ALSO_MEMBER_PATHS\t{len(parent_appears_as_member)}")
    print("CONTAINER_SUFFIX_COUNTS")
    for name, count in sorted(container_counts.items()):
        print(f"  {name}\t{count}")
    print("MEMBER_SUFFIX_COUNTS")
    for name, count in sorted(member_counts.items()):
        print(f"  {name}\t{count}")
    print("PARENT_PATH_SUFFIX_COUNTS")
    for name, count in sorted(parent_suffixes.items()):
        print(f"  {name}\t{count}")
    print("CHILDREN_PER_PARENT_HISTOGRAM")
    for count, groups in sorted(child_histogram.items()):
        print(f"  children={count}\tparents={groups}")
    print(f"TOP_{args.top}_PARENTS_BY_CHILD_COUNT")
    top_parents = sorted(
        parents.items(),
        key=lambda item: (-len(item[1]), item[0])
    )[:args.top]
    for parent, children in top_parents:
        print(f"PARENT\t{len(children)}\t{parent}")
        for offset, member, line_no in children[:8]:
            print(f"  CHILD\tline={line_no}\toffset=0x{offset:x}\t{member}")
        if len(children) > 8:
            print(f"  CHILDREN_OMITTED\t{len(children) - 8}")
    print("REPEATED_PARENT_CHILD_PAIRS_SAMPLE")
    for (parent, child), count in repeated_pairs[:args.top]:
        print(f"  count={count}\t{parent}\t{child}")
    print("PARENT_PATHS_ALSO_PRESENT_AS_MEMBER_PATHS_SAMPLE")
    for path in parent_appears_as_member[:args.top]:
        print(f"  {path}")
    print("LIMITATION\tThis is a textual sidecar path relationship audit only.")
    print("LIMITATION\tNo physical member lengths, boundaries, or container byte ranges inferred.")
    print("LIMITATION\tNo archive reads, extraction, decompression, or writes performed.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
