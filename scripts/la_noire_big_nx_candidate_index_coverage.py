#!/usr/bin/env python3
"""Read-only coverage audit for the candidate BIG.NX 0x14-byte sidecar index.

Tests the explicit hypothesis: record_base + n*0x14 + 0x0c contains a LE u32
which, multiplied by 16, equals a sidecar member offset. Reports covered and
uncovered rows by member family, path, and sidecar line. This is a coverage
auditor only: no other words interpreted, no target reads, no lengths/codecs,
no extraction/decompression, and no source writes.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import struct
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
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}")
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722:
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))}")
    return rows


def audit(data: bytes, rows, alignment: int):
    targets = {row[0]: row for row in rows}
    covered = {}
    count = 0
    for local in range(alignment, len(data) - STRIDE + 1, STRIDE):
        words = struct.unpack_from("<5I", data, local)
        count += 1
        value = words[FIELD // 4]
        row = targets.get(value * 16) if value else None
        if row is not None:
            covered[value * 16] = (local, row, words)
    missing = [row for row in rows if row[0] not in covered]
    matched = [entry[1] for entry in sorted(covered.values(), key=lambda x: x[0])]
    return {
        "record_count": count, "covered": covered, "missing": missing,
        "matched": matched,
        "offsets_increasing": all(a[0] < b[0] for a, b in zip(matched, matched[1:])),
        "lines_increasing": all(a[3] < b[3] for a, b in zip(matched, matched[1:])),
    }


def group(rows):
    buckets = defaultdict(list)
    for row in rows:
        buckets[family(row[2])].append(row)
    return buckets


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda s: int(s, 0), default=0x11A50)
    ap.add_argument("--alignment", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--show-missing", type=int, default=20)
    ap.add_argument("--show-boundaries", type=int, default=8)
    args = ap.parse_args()

    archive = args.archive.expanduser()
    size = archive.stat().st_size
    if not 4 <= args.tail_size <= min(size, MAX_TAIL):
        ap.error(f"--tail-size must be 4..0x{min(size, MAX_TAIL):x}")
    if not 0 <= args.alignment < STRIDE:
        ap.error("--alignment must be 0..0x13")
    if not 0 <= args.show_missing <= 200 or not 0 <= args.show_boundaries <= 50:
        ap.error("--show-missing 0..200 and --show-boundaries 0..50")

    rows = load_rows(args.sidecar.expanduser(), size)
    tail_start = size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        data = stream.read(args.tail_size)
    if len(data) != args.tail_size:
        raise OSError("short tail read")
    result = audit(data, rows, args.alignment)
    covered = [entry[1] for entry in result["covered"].values()]
    missing = result["missing"]
    print("LA_NOIRE_BIG_NX_CANDIDATE_INDEX_COVERAGE_READ_ONLY")
    print(f"ARCHIVE_BYTES {size}")
    print(f"SIDECAR_ROWS {len(rows)}")
    print(f"TAIL_START 0x{tail_start:x} TAIL_BYTES 0x{len(data):x}")
    print(f"RECORD_STRIDE 0x{STRIDE:x} OFFSET_FIELD 0x{FIELD:x} TRANSFORM units16")
    print(f"ALIGNMENT 0x{args.alignment:x} RECORDS_SCANNED {result['record_count']}")
    print(f"COVERED_ROWS {len(covered)} UNIQUE_TARGETS {len(result['covered'])}")
    print(f"UNCOVERED_ROWS {len(missing)}")
    print(f"MATCHED_OFFSETS_INCREASING {result['offsets_increasing']}")
    print(f"MATCHED_LINES_INCREASING {result['lines_increasing']}")
    for label, subset in (("COVERED", covered), ("UNCOVERED", missing)):
        print(f"{label}_FAMILY_COUNTS {dict(sorted((name, len(items)) for name, items in group(subset).items()))}")
    print("UNCOVERED_FAMILY_SUFFIXES")
    for kind, items in sorted(group(missing).items()):
        print(f"  {kind}: {dict(Counter(pathlib.PurePosixPath(row[2]).suffix for row in items))}")
    print("FIRST_UNCOVERED")
    for off, parent, member, line in missing[:args.show_missing]:
        print(f"  line={line} offset=0x{off:x} family={family(member)} parent={parent or '-'} member={member}")
    print("COVERAGE_BOUNDARIES")
    ordered_covered = sorted(covered, key=lambda row: row[3])
    ordered_missing = sorted(missing, key=lambda row: row[3])
    for label, subset in (("covered_first", ordered_covered[:args.show_boundaries]),
                          ("covered_last", ordered_covered[-args.show_boundaries:] if args.show_boundaries else []),
                          ("missing_first", ordered_missing[:args.show_boundaries]),
                          ("missing_last", ordered_missing[-args.show_boundaries:] if args.show_boundaries else [])):
        print(f"  {label}")
        for row in subset:
            print(f"    line={row[3]} offset=0x{row[0]:x} family={family(row[2])} member={row[2]}")
    print("LIMITATION candidate offset field is not a decoded size or codec; no target bytes read.")
    print("LIMITATION no extraction, decompression, or writes.")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
