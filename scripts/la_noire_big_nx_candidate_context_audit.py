#!/usr/bin/env python3
"""Read-only hit/non-hit byte-context audit for explicit BIG.NX tail formulas.

Reads only the configured bounded tail window. It compares fixed-size record
slots selected by an explicit formula against non-hit slots on the same record
grid. It never follows candidate target values or infers member extents.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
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

MAX_TAIL = 0x40000
MAX_CONTEXT = 0x100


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


def load_sidecar(path: pathlib.Path, archive_size: int):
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
                raise ValueError(f"sidecar offset out of archive at line {line_no}")
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))}")
    if offsets != sorted(offsets):
        raise ValueError("sidecar offsets not sorted")
    return rows


def transform(value: int, kind: str, tail_start: int):
    if value == 0:
        return None
    if kind == "absolute":
        return value
    if kind == "units16":
        return value * 16
    if kind == "tail_relative":
        return tail_start + value
    raise ValueError(f"unsupported transform: {kind}")


def collect_slots(data: bytes, tail_start: int, targets: set[int],
                  stride: int, alignment: int, field: int, kind: str):
    if stride < 0x10 or stride > 0x40 or stride % 4:
        raise ValueError("stride must be a 4-byte multiple in 0x10..0x40")
    if not 0 <= alignment < stride or field < 0 or field + 4 > stride or field % 4:
        raise ValueError("invalid alignment or u32 field")
    slots = []
    for start in range(alignment, len(data) - stride + 1, stride):
        raw = struct.unpack_from("<I", data, start + field)[0]
        candidate = transform(raw, kind, tail_start)
        slots.append((start, candidate, candidate in targets if candidate is not None else False))
    return slots


def window_stats(window: bytes):
    counts = collections.Counter(window)
    u32 = [struct.unpack_from("<I", window, i)[0]
           for i in range(0, len(window) - 3, 4)]
    return {
        "sha256": hashlib.sha256(window).hexdigest(),
        "zero_bytes": window.count(0),
        "unique_bytes": len(counts),
        "top_bytes": counts.most_common(6),
        "aligned_u32_unique": len(set(u32)),
        "aligned_u32_zero": sum(v == 0 for v in u32),
        "ascii_runs": sum(1 for i, b in enumerate(window)
                          if 32 <= b < 127 and (i == 0 or not 32 <= window[i-1] < 127)),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--category", choices=("graphics2", "gridtextures"), required=True)
    ap.add_argument("--stride", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--alignment", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--field", type=lambda x: int(x, 0), required=True)
    ap.add_argument("--transform", choices=("absolute", "units16", "tail_relative"), required=True)
    ap.add_argument("--tail-size", type=lambda x: int(x, 0), default=0x11A50)
    ap.add_argument("--radius", type=lambda x: int(x, 0), default=0x20)
    ap.add_argument("--samples", type=int, default=8)
    args = ap.parse_args(argv)
    if not 4 <= args.tail_size <= MAX_TAIL:
        ap.error("--tail-size must be 4..0x40000")
    if not 0 <= args.radius <= MAX_CONTEXT or not 1 <= args.samples <= 32:
        ap.error("--radius must be 0..0x100 and --samples 1..32")

    archive = args.archive.expanduser()
    size = archive.stat().st_size
    if args.tail_size > size:
        ap.error("tail exceeds archive")
    rows = load_sidecar(args.sidecar.expanduser(), size)
    category_rows = [row for row in rows if family(row[2]) == args.category]
    targets = {row[0] for row in category_rows}
    if not targets:
        raise ValueError(f"no sidecar targets for {args.category}")
    tail_start = size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        data = stream.read(args.tail_size)
    if len(data) != args.tail_size:
        raise OSError("short tail read")

    slots = collect_slots(data, tail_start, targets, args.stride,
                          args.alignment, args.field, args.transform)
    hits = [slot for slot in slots if slot[2]]
    misses = [slot for slot in slots if not slot[2]]
    if not hits:
        raise ValueError("formula produced no matching slots")
    # Deterministic evenly spaced hit samples and same-grid miss controls.
    selected_hits = hits if len(hits) <= args.samples else [
        hits[(i * (len(hits)-1)) // (args.samples-1)] for i in range(args.samples)
    ] if args.samples > 1 else [hits[len(hits)//2]]
    selected_misses = misses if len(misses) <= args.samples else [
        misses[(i * (len(misses)-1)) // (args.samples-1)] for i in range(args.samples)
    ] if args.samples > 1 else [misses[len(misses)//2]]

    print("LA_NOIRE_BIG_NX_CANDIDATE_CONTEXT_AUDIT_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"TAIL_START\t0x{tail_start:x}")
    print(f"TAIL_BYTES\t0x{len(data):x}")
    print(f"CATEGORY\t{args.category}")
    print(f"FORMULA\tstride=0x{args.stride:x} alignment=0x{args.alignment:x} field=0x{args.field:x} transform={args.transform}")
    print(f"SLOT_COUNTS\ttotal={len(slots)} hits={len(hits)} misses={len(misses)}")
    print(f"CONTEXT_BYTES\t{args.stride + 2*args.radius}")
    with archive.open("rb") as stream:
        for label, selected in (("HIT", selected_hits), ("MISS_CONTROL", selected_misses)):
            print(label)
            for index, (local, candidate, matched) in enumerate(selected, 1):
                absolute = tail_start + local
                begin = max(0, absolute - args.radius)
                end = min(size, absolute + args.stride + args.radius)
                stream.seek(begin)
                block = stream.read(end - begin)
                if len(block) != end - begin:
                    raise OSError(f"short read at 0x{begin:x}")
                rel = absolute - begin
                record = block[rel:rel+args.stride]
                print(f"  SAMPLE={index} RECORD_ABS=0x{absolute:x} CANDIDATE={None if candidate is None else hex(candidate)}")
                print(f"  RECORD_HEX={record.hex(' ')}")
                print(f"  RECORD_STATS={window_stats(record)}")
                print(f"  CONTEXT_SHA256={hashlib.sha256(block).hexdigest()} CONTEXT_START=0x{begin:x} CONTEXT_BYTES={len(block)}")
    print("LIMITATION\tHit and miss are defined only by the explicit candidate formula; neither is a semantic record classification.")
    print("LIMITATION\tTarget bytes are never read; no extents, codec, extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError, struct.error) as exc:
        print(f"CONTEXT_AUDIT_REJECTED\t{exc}", file=sys.stderr)
        raise SystemExit(2)
