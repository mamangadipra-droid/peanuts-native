#!/usr/bin/env python3
"""Read-only null-control audit for sparse BIG.NX tail/sidecar correlations.

The audit tests one explicit candidate formula in two disjoint halves of a
bounded tail window, compares its hit count with deterministic random target
sets of equal size, and reports ordering/continuity. It does not infer schema,
follow targets, calculate lengths, decode, decompress, extract, or write.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import pathlib
import random
import struct
import sys

SCANNER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", SCANNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {SCANNER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

MAX_TAIL = 0x40000
VALID_STRIDES = tuple(range(0x10, 0x41, 4))
VALID_FIELDS = (0x00, 0x04, 0x08, 0x0C, 0x10)
VALID_TRANSFORMS = ("absolute", "units16", "tail_relative")


def family(member: str) -> str:
    low = member.lower()
    if "gridtextures" in low:
        return "gridtextures"
    if "graphics2" in low:
        return "graphics2"
    if "physics" in low:
        return "physics"
    if "scenecell" in low:
        return "scenecell"
    return "other"


def load_rows(path: pathlib.Path, archive_size: int, category: str):
    rows = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                raise ValueError(f"unparsed sidecar line {line_no}")
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}")
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))}")
    if offsets != sorted(offsets):
        raise ValueError("sidecar offsets are not strictly increasing")
    selected = [row for row in rows if family(row[2]) == category]
    if not selected:
        raise ValueError(f"no rows for category {category}")
    return rows, selected


def transform(value: int, kind: str, tail_start: int):
    if value == 0:
        return None
    if kind == "absolute":
        return value
    if kind == "units16":
        return value * 16
    if kind == "tail_relative":
        return tail_start + value
    raise ValueError(f"unsupported transform {kind}")


def formula_hits(data: bytes, tail_start: int, targets: set[int],
                 stride: int, alignment: int, field: int, kind: str):
    width = 4
    if stride not in VALID_STRIDES or field not in VALID_FIELDS or field + width > stride:
        raise ValueError("formula must use supported stride and aligned u32 field")
    if not 0 <= alignment < stride or field % 4:
        raise ValueError("invalid alignment or field")
    hits = []
    for start in range(alignment, len(data) - stride + 1, stride):
        value = struct.unpack_from("<I", data, start + field)[0]
        candidate = transform(value, kind, tail_start)
        if candidate in targets:
            hits.append((start, candidate))
    return hits


def summarize(hits, row_by_offset):
    ordered = sorted(hits)
    offsets = [target for _pos, target in ordered]
    lines = [row_by_offset[target][3] for target in offsets]
    return {
        "hits": len(hits),
        "unique_targets": len(set(offsets)),
        "duplicates": len(offsets) - len(set(offsets)),
        "monotonic_targets": all(a < b for a, b in zip(offsets, offsets[1:])),
        "monotonic_lines": all(a < b for a, b in zip(lines, lines[1:])),
        "consecutive_line_transitions": sum(b == a + 1 for a, b in zip(lines, lines[1:])),
        "line_delta_top": collections.Counter(b - a for a, b in zip(lines, lines[1:])).most_common(6),
    }


def null_distribution(data, tail_start, target_count, stride, alignment, field,
                      kind, iterations, seed, observed):
    rng = random.Random(seed)
    # Sample control values from sidecar offsets with replacement-free sets.
    # Each iteration preserves the same target-set cardinality.
    universe = set()
    width = len(data)
    for start in range(alignment, width - stride + 1, stride):
        value = struct.unpack_from("<I", data, start + field)[0]
        candidate = transform(value, kind, tail_start)
        if candidate is not None:
            universe.add(candidate)
    universe = sorted(universe)
    if target_count > len(universe):
        raise ValueError("target set larger than available candidate-value universe")
    # Random controls are drawn from values seen at the same positions, so the
    # null test preserves the candidate's value distribution and tests whether
    # sidecar membership is better than arbitrary equally-sized target subsets.
    counts = []
    for _ in range(iterations):
        chosen = set(rng.sample(universe, target_count))
        counts.append(sum(1 for start in range(alignment, width - stride + 1, stride)
                          if transform(struct.unpack_from("<I", data, start + field)[0],
                                       kind, tail_start) in chosen))
    counts.sort()
    ge = sum(count >= observed for count in counts)
    return {
        "iterations": iterations,
        "seed": seed,
        "mean": sum(counts) / len(counts),
        "p95": counts[min(len(counts) - 1, int(0.95 * len(counts)))],
        "max": counts[-1],
        "observed_ge_count": ge,
        "empirical_p_ge": (ge + 1) / (iterations + 1),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--category", choices=("graphics2", "gridtextures"), required=True)
    ap.add_argument("--stride", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--alignment", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--field", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--transform", choices=VALID_TRANSFORMS, required=True)
    ap.add_argument("--tail-size", type=lambda x: int(x, 0), default=0x11A50)
    ap.add_argument("--iterations", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261210)
    args = ap.parse_args(argv)

    if not 4 <= args.tail_size <= MAX_TAIL:
        ap.error("--tail-size must be 4..0x40000")
    if not 100 <= args.iterations <= 10000:
        ap.error("--iterations must be 100..10000")

    archive = args.archive.expanduser()
    size = archive.stat().st_size
    if args.tail_size > size:
        ap.error("tail size exceeds archive")
    all_rows, selected_rows = load_rows(args.sidecar.expanduser(), size, args.category)
    targets = {row[0] for row in selected_rows}
    row_by_offset = {row[0]: row for row in selected_rows}
    tail_start = size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        data = stream.read(args.tail_size)
    if len(data) != args.tail_size:
        raise OSError("short tail read")

    full_hits = formula_hits(data, tail_start, targets, args.stride,
                             args.alignment, args.field, args.transform)
    middle = len(data) // 2
    left, right = data[:middle], data[middle:]
    # Coordinate transforms remain anchored to the archive tail, not local half.
    left_hits = formula_hits(left, tail_start, targets, args.stride,
                             args.alignment, args.field, args.transform)
    right_alignment = (args.alignment - middle) % args.stride
    right_hits_local = formula_hits(right, tail_start + middle, targets,
                                    args.stride, right_alignment,
                                    args.field, args.transform)
    # Normalize right local positions to the full-tail coordinate.
    right_hits = [(pos + middle, target) for pos, target in right_hits_local]

    observed = summarize(full_hits, row_by_offset)
    null = null_distribution(data, tail_start, len(targets), args.stride,
                             args.alignment, args.field, args.transform,
                             args.iterations, args.seed, observed["hits"])
    print("LA_NOIRE_BIG_NX_CANDIDATE_NULL_AUDIT_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"SIDECAR_ROWS\t{len(all_rows)}")
    print(f"TAIL_START\t0x{tail_start:x}")
    print(f"TAIL_BYTES\t0x{len(data):x}")
    print(f"CATEGORY\t{args.category}")
    print(f"TARGET_ROWS\t{len(targets)}")
    print(f"FORMULA\tstride=0x{args.stride:x} alignment=0x{args.alignment:x} field=0x{args.field:x} transform={args.transform}")
    print(f"OBSERVED_FULL\t{observed}")
    print(f"OBSERVED_FIRST_HALF\t{summarize(left_hits, row_by_offset)}")
    print(f"OBSERVED_SECOND_HALF\t{summarize(right_hits, row_by_offset)}")
    print(f"NULL_CONTROL\t{null}")
    print("LIMITATION\tNull model samples equally-sized target sets from values produced by this formula; it is a diagnostic control, not a formal proof of randomness or schema.")
    print("LIMITATION\tSplit-half results are location-stability diagnostics; no field meaning or record framing is inferred.")
    print("LIMITATION\tNo candidate target bytes are followed; no sizes, boundaries, codecs, extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError, struct.error) as exc:
        print(f"AUDIT_REJECTED\t{exc}", file=sys.stderr)
        raise SystemExit(2)
