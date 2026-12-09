#!/usr/bin/env python3
"""Read-only reconciliation of BIG.NX tail-record candidates by sidecar family.

The candidate tail record is treated as a hypothesis only. This tool reports
which sidecar rows are and are not reached by the observed 0x14/+0x0c/u32*16
correlation, then describes candidate record fields for matched/unmatched
rows. It never follows a target, calculates an extraction length, or writes.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import pathlib
import struct
import sys

SCANNER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", SCANNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {SCANNER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

STRIDE = 0x14
FIELD = 0x0C
DEFAULT_TAIL = 0x11A50
MAX_TAIL = 0x40000


def family(member: str) -> str:
    name = member.lower()
    if name.endswith(".physics.chunk.nx"):
        return "physics"
    if name.endswith(".graphics.pvscell.chunk.nx"):
        return "graphics_pvscell"
    if name.endswith(".gridtextures.chunk.nx"):
        return "gridtextures"
    if "/scenecell/" in name and name.endswith(".chunk.nx"):
        return "scenecell"
    if name.endswith(".chunk.nx"):
        return "generic_chunk"
    if name.endswith(".chunkpack.nx"):
        return "chunkpack"
    if name.endswith(".env.chunk.nx"):
        return "env"
    return "other"


def load_sidecar(path: pathlib.Path, archive_size: int):
    rows = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                raise ValueError(f"unparsed non-empty sidecar line {line_no}")
            offset, parent, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset outside archive at line {line_no}")
            rows.append((offset, parent, member, line_no, family(member)))
    offsets = [r[0] for r in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))} zero={offsets.count(0)}")
    if offsets != sorted(offsets):
        raise ValueError("sidecar offsets are not monotonically increasing")
    return rows


def collect_candidates(tail: bytes, tail_start: int, rows, unit: int):
    by_offset = {r[0]: r for r in rows}
    record_count = (len(tail) // STRIDE)
    candidates = []
    matched_rows = {}
    for index in range(record_count):
        local = index * STRIDE
        words = struct.unpack_from("<5I", tail, local)
        raw = words[FIELD // 4]
        target = raw * unit if raw else None
        row = by_offset.get(target) if target is not None else None
        item = {
            "index": index,
            "record_offset": tail_start + local,
            "local_offset": local,
            "words": words,
            "target": target,
            "row": row,
        }
        candidates.append(item)
        if row is not None:
            matched_rows[row[0]] = item
    return candidates, matched_rows


def field_summary(items):
    result = {}
    for wi in range(5):
        values = [item["words"][wi] for item in items]
        nonzero = [v for v in values if v]
        result[f"word{wi}"] = {
            "count": len(values),
            "nonzero": len(nonzero),
            "unique_all": len(set(values)),
            "min_nonzero": min(nonzero) if nonzero else None,
            "max_nonzero": max(nonzero) if nonzero else None,
            "top": collections.Counter(values).most_common(8),
        }
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda value: int(value, 0), default=DEFAULT_TAIL)
    ap.add_argument("--unit", type=int, default=16)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--show-records", type=int, default=12)
    args = ap.parse_args(argv)
    if not 4 <= args.tail_size <= MAX_TAIL:
        ap.error("--tail-size must be 4..0x40000")
    if args.unit <= 0 or not 1 <= args.samples <= 32 or not 0 <= args.show_records <= 100:
        ap.error("invalid unit/samples/show-records")

    archive = args.archive.expanduser()
    size = archive.stat().st_size
    if args.tail_size > size:
        ap.error("tail window exceeds archive")
    rows = load_sidecar(args.sidecar.expanduser(), size)
    tail_start = size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        tail = stream.read(args.tail_size)
    if len(tail) != args.tail_size:
        raise OSError("short tail read")

    candidates, matched = collect_candidates(tail, tail_start, rows, args.unit)
    covered = [r for r in rows if r[0] in matched]
    uncovered = [r for r in rows if r[0] not in matched]

    print("LA_NOIRE_BIG_NX_FAMILY_RECORD_AUDIT_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"TAIL_START\t0x{tail_start:x}")
    print(f"TAIL_BYTES\t0x{len(tail):x}")
    print(f"CANDIDATE_RECORDS\t{len(candidates)}")
    print(f"COVERED_ROWS\t{len(covered)}")
    print(f"UNCOVERED_ROWS\t{len(uncovered)}")
    print(f"UNIT_MULTIPLIER\t{args.unit}")
    print("COVERAGE_BY_FAMILY")
    for label in sorted({r[4] for r in rows}):
        all_n = sum(r[4] == label for r in rows)
        covered_n = sum(r[4] == label for r in covered)
        print(f"  {label}\tcovered={covered_n}\ttotal={all_n}\tuncovered={all_n-covered_n}")

    print("MATCH_INTEGRITY")
    targets = [item["target"] for item in candidates if item["row"] is not None]
    lines = [item["row"][3] for item in candidates if item["row"] is not None]
    print(f"  MATCHES\t{len(targets)}")
    print(f"  UNIQUE_TARGETS\t{len(set(targets))}")
    print(f"  DUPLICATES\t{len(targets)-len(set(targets))}")
    print(f"  TARGETS_STRICTLY_INCREASING\t{all(a < b for a,b in zip(targets,targets[1:]))}")
    print(f"  SIDE_LINES_MONOTONIC\t{all(a < b for a,b in zip(lines,lines[1:]))}")

    print("MATCHED_WORD_SUMMARIES")
    summary = field_summary([item for item in candidates if item["row"] is not None])
    for name, values in summary.items():
        print(f"  {name}\t{values}")
    print("UNMATCHED_WORD_SUMMARIES")
    summary = field_summary([item for item in candidates if item["row"] is None])
    for name, values in summary.items():
        print(f"  {name}\t{values}")

    print("UNCOVERED_FAMILY_SAMPLES")
    for label in sorted({r[4] for r in uncovered}):
        subset = [r for r in uncovered if r[4] == label]
        if not subset:
            continue
        stride = max(1, len(subset) // args.samples)
        chosen = subset[::stride][:args.samples]
        print(f"  FAMILY {label} samples={len(chosen)}")
        for offset, parent, member, line_no, _ in chosen:
            print(f"    line={line_no}\toffset=0x{offset:x}\tparent={parent or '(blank)'}\tmember={member}")

    print("MATCHED_RECORD_SAMPLES")
    shown = 0
    for item in candidates:
        if item["row"] is None:
            continue
        row = item["row"]
        print(f"  rec=0x{item['record_offset']:x}\twords={','.join(f'{w:08x}' for w in item['words'])}\ttarget=0x{item['target']:x}\tline={row[3]}\tfamily={row[4]}")
        shown += 1
        if shown >= args.show_records:
            break

    print("LIMITATION\tThe tail correlation is a candidate mapping, not a validated table schema.")
    print("LIMITATION\tNo target was followed; word4 is not used as a member length.")
    print("LIMITATION\tNo parent boundary, payload codec, extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
