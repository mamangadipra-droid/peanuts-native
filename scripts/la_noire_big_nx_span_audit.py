#!/usr/bin/env python3
"""Read-only audit of candidate word4 extents in populated.bd BIG.NX.

The 0x14 tail record's +0x0c value maps to sidecar offsets in 16-byte units.
Word4 is treated only as a candidate span. This tool reports its gap to the
next indexed offset, alignment residues, per-category summaries, and bounded
payload edge bytes. It does not extract data or assign field semantics.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import struct
from collections import Counter, defaultdict
from typing import NamedTuple

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser from {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


class Span(NamedTuple):
    offset: int
    container: str
    category: str
    member: str
    line_no: int
    candidate_span: int
    end: int
    next_offset: int | None
    gap: int | None
    exact_next: bool
    bounded: bool


def read_sidecar(path: pathlib.Path, archive_size: int):
    rows = []
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is None:
                continue
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset out of bounds at line {line_no}: {offset}")
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(
            f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))} "
            f"zero={offsets.count(0)}"
        )
    return rows


def classify(member: str) -> tuple[str, str]:
    lowered = member.lower()
    if "/physics/" in lowered or lowered.startswith("physics/"):
        return "physics", "physics"
    if "/scenecell/" in lowered or lowered.startswith("scenecell/"):
        return "scenecell", "scenecell"
    if "graphics2" in lowered:
        return "graphics2", "graphics2"
    if "gridtextures" in lowered:
        return "gridtextures", "gridtextures"
    parts = member.split("/")
    return (parts[2] if len(parts) > 2 else "unknown",
            parts[3] if len(parts) > 3 else "unknown")


def collect_spans(rows, archive_size: int, tail: bytes, tail_start: int,
                  stride: int, alignment: int, field: int, unit: int):
    by_offset = {row[0]: row for row in rows if row[0] > 0}
    sorted_offsets = sorted(by_offset)
    import bisect

    spans = []
    for record_start in range(alignment, len(tail) - stride + 1, stride):
        if record_start + 20 > len(tail):
            continue
        words = struct.unpack_from("<5I", tail, record_start)
        if field % 4:
            continue
        value = words[field // 4]
        if not value:
            continue
        target = value * unit
        row = by_offset.get(target)
        if row is None:
            continue
        _offset, container_text, member, line_no = row
        pos = bisect.bisect_right(sorted_offsets, target)
        next_offset = sorted_offsets[pos] if pos < len(sorted_offsets) else None
        end = target + words[4]
        gap = next_offset - end if next_offset is not None else None
        container, category = classify(member)
        spans.append(Span(target, container_text or container, category, member,
                          line_no, words[4], end, next_offset, gap,
                          next_offset is not None and end == next_offset,
                          words[4] > 0 and end <= archive_size))
    return spans


def histogram(values: list[int], limit: int = 16) -> str:
    if not values:
        return "{}"
    counts = Counter(values)
    return str(counts.most_common(limit))


def gap_sample(stream, archive_size: int, start: int, gap: int,
               max_bytes: int = 0x100) -> bytes:
    """Read exactly the gap bytes, enforcing archive and per-sample bounds."""
    if max_bytes < 0 or max_bytes > 0x1000:
        raise ValueError("max_bytes must be between 0 and 0x1000")
    if gap < 0 or start < 0 or start > archive_size or start + gap > archive_size:
        raise ValueError("gap is outside archive bounds")
    if gap > max_bytes:
        raise ValueError("gap exceeds configured sample limit")
    if gap == 0:
        return b""
    stream.seek(start)
    data = stream.read(gap)
    if len(data) != gap:
        raise OSError(f"short gap read: {len(data)} of {gap}")
    return data


def select_gap_examples(spans, exact_sizes=(4, 8, 12, 28),
                        per_gap=4, large_threshold=0x10000):
    """Select deterministic examples across distinct member paths."""
    if per_gap < 1:
        raise ValueError("per_gap must be >= 1")
    selected = []
    used_offsets = set()
    for wanted in exact_sizes:
        candidates = [item for item in spans
                      if item.gap == wanted and item.category == "physics"]
        if len(candidates) < per_gap:
            candidates.extend(item for item in spans
                              if item.gap == wanted and item.category != "physics")
        seen_members = set()
        added = 0
        for item in candidates:
            if item.offset in used_offsets or item.member in seen_members:
                continue
            selected.append(item)
            used_offsets.add(item.offset)
            seen_members.add(item.member)
            added += 1
            if added >= per_gap:
                break
    scenecell = [item for item in spans
                 if item.category == "scenecell" and item.gap is not None and item.gap > 0]
    medium = next((item for item in scenecell
                   if 0x1000 <= item.gap < large_threshold), None)
    large = max(scenecell, key=lambda item: item.gap) if scenecell else None
    for item in (medium, large):
        if item is not None and item.offset not in used_offsets:
            selected.append(item)
            used_offsets.add(item.offset)
    return selected


def edge_sample(stream, archive_size: int, start: int, span: int,
                edge_bytes: int) -> tuple[bytes, bytes]:
    if span <= 0 or start < 0 or start + span > archive_size:
        raise ValueError("candidate span is not archive-bounded")
    count = min(edge_bytes, span)
    stream.seek(start)
    first = stream.read(count)
    stream.seek(start + span - count)
    last = stream.read(count)
    if len(first) != count or len(last) != count:
        raise OSError("short payload edge read")
    return first, last


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda x: int(x, 0), default=0x11A50)
    ap.add_argument("--record-stride", type=lambda x: int(x, 0), default=0x14)
    ap.add_argument("--alignment", type=lambda x: int(x, 0), default=0)
    ap.add_argument("--field", type=lambda x: int(x, 0), default=0x0c)
    ap.add_argument("--unit", type=int, default=16)
    ap.add_argument("--edge-bytes", type=lambda x: int(x, 0), default=0x40)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--gap-samples", action="store_true",
                    help="show bounded bytes between candidate end and next indexed offset")
    ap.add_argument("--max-gap-bytes", type=lambda x: int(x, 0), default=0x100,
                    help="maximum bytes read per gap sample (hard maximum 0x1000)")
    ap.add_argument("--gap-examples-per-size", type=int, default=4,
                    help="maximum distinct-member examples for each exact gap size")
    args = ap.parse_args()

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    size = archive.stat().st_size
    if not 0 < args.tail_size <= size:
        ap.error("--tail-size outside archive bounds")
    if args.record_stride < 20 or args.field < 0 or args.field + 4 > 20 or args.field % 4:
        ap.error("record stride must be >= 0x14 and field must select a u32 word in first 0x14 bytes")
    if not 0 <= args.alignment < args.record_stride or args.unit <= 0:
        ap.error("invalid alignment or unit")
    if not 1 <= args.edge_bytes <= 0x100 or args.samples < 0:
        ap.error("--edge-bytes must be 1..0x100 and --samples nonnegative")
    if not 0 <= args.max_gap_bytes <= 0x1000:
        ap.error("--max-gap-bytes must be 0..0x1000")
    if args.gap_examples_per_size < 1:
        ap.error("--gap-examples-per-size must be >= 1")

    rows = read_sidecar(sidecar, size)
    tail_start = size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        tail = stream.read(args.tail_size)
    if len(tail) != args.tail_size:
        raise OSError("short tail read")

    spans = collect_spans(rows, size, tail, tail_start, args.record_stride,
                          args.alignment, args.field, args.unit)
    gaps = [span.gap for span in spans if span.gap is not None]
    print(f"ARCHIVE_SIZE\t{size}")
    print(f"TAIL_START\t0x{tail_start:x}")
    print(f"TAIL_SIZE\t{len(tail)}")
    print(f"SIDECar_ROWS\t{len(rows)}".replace("SIDECar", "SIDECAR"))
    print(f"RECORDS_MATCHED\t{len(spans)}")
    print(f"UNIQUE_TARGETS\t{len({span.offset for span in spans})}")
    print(f"RECORD_STRIDE\t0x{args.record_stride:x}")
    print(f"RECORD_ALIGNMENT\t0x{args.alignment:x}")
    print(f"CANDIDATE_FIELD\t0x{args.field:x}")
    print(f"UNIT_MULTIPLIER\t{args.unit}")
    print(f"ARCHIVE_BOUNDED\t{sum(span.bounded for span in spans)}")
    print(f"EXACT_NEXT_INDEX\t{sum(span.exact_next for span in spans)}")
    print(f"GAP_AVAILABLE\t{len(gaps)}")
    print(f"GAP_ZERO\t{sum(gap == 0 for gap in gaps)}")
    print(f"GAP_POSITIVE\t{sum(gap > 0 for gap in gaps)}")
    print(f"GAP_NEGATIVE\t{sum(gap < 0 for gap in gaps)}")
    print(f"GAP_MIN\t{min(gaps) if gaps else 'none'}")
    print(f"GAP_MAX\t{max(gaps) if gaps else 'none'}")
    print(f"GAP_HISTOGRAM_TOP\t{histogram(gaps)}")
    print(f"GAP_MOD16\t{histogram([gap % 16 for gap in gaps])}")
    print(f"GAP_MOD4096\t{histogram([gap % 4096 for gap in gaps])}")
    print("CATEGORY_SUMMARY")
    categories = defaultdict(list)
    for span in spans:
        categories[span.category].append(span)
    for category, items in sorted(categories.items()):
        category_gaps = [item.gap for item in items if item.gap is not None]
        print(
            f"  {category}: count={len(items)} bounded={sum(x.bounded for x in items)} "
            f"exact_next={sum(x.exact_next for x in items)} "
            f"gap_zero={sum(g == 0 for g in category_gaps)} "
            f"gap_positive={sum(g > 0 for g in category_gaps)} "
            f"gap_negative={sum(g < 0 for g in category_gaps)} "
            f"gap_top={histogram(category_gaps, 8)}"
        )

    print("SPAN_EDGE_SAMPLES")
    with archive.open("rb") as stream:
        for span in spans[:args.samples]:
            print(
                f"SPAN offset=0x{span.offset:x} candidate=0x{span.candidate_span:x} "
                f"end=0x{span.end:x} next={None if span.next_offset is None else hex(span.next_offset)} "
                f"gap={span.gap} category={span.category} member={span.member}"
            )
            if span.bounded:
                first, last = edge_sample(stream, size, span.offset, span.candidate_span, args.edge_bytes)
                print(f"  FIRST_{len(first)}={first.hex()}")
                print(f"  LAST_{len(last)}={last.hex()}")
    if args.gap_samples:
        print("SPAN_GAP_BYTE_SAMPLES")
        selected = select_gap_examples(spans, per_gap=args.gap_examples_per_size)
        with archive.open("rb") as stream:
            for span in selected:
                if span.gap is None:
                    continue
                print(
                    f"GAP member={span.member} sidecar_line={span.line_no} "
                    f"candidate_start=0x{span.offset:x} candidate_span=0x{span.candidate_span:x} "
                    f"candidate_end=0x{span.end:x} next_global="
                    f"{None if span.next_offset is None else hex(span.next_offset)} gap={span.gap}"
                )
                try:
                    raw = gap_sample(stream, size, span.end, span.gap, args.max_gap_bytes)
                except (ValueError, OSError) as exc:
                    print(f"  GAP_READ_ERROR={exc}")
                    continue
                print(f"  GAP_BYTES={raw.hex()}")
                print(f"  GAP_ALL_ZERO={bool(raw) and not any(raw)}")
        print(f"GAP_SAMPLE_COUNT {len(selected)}")
        print(f"GAP_EXAMPLES_PER_SIZE {args.gap_examples_per_size}")
        print(f"GAP_SAMPLE_MAX_BYTES {args.max_gap_bytes}")

    print("LIMITATION\tword4 remains a candidate span, not a proven payload length; no data was extracted.")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
