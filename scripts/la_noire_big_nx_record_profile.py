#!/usr/bin/env python3
"""Summarize every candidate 0x14-byte record from populated.bd BIG.NX tail.

Read-only. It groups five little-endian u32 words per record, evaluates the
candidate 16-byte-unit values against the trusted sidecar, and checks ordering,
coverage, duplicate targets, and companion-field ranges. No field is declared
an offset or size by this exploratory tool.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import struct
from collections import Counter, defaultdict

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load parser from {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


def load_sidecar(path: pathlib.Path, archive_size: int):
    rows = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line_no, line in enumerate(handle, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is None:
                continue
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset out of bounds at line {line_no}: {offset}")
            rows.append((offset, container, member, line_no))
    offsets = [r[0] for r in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(
            f"sidecar census mismatch: rows={len(rows)} unique={len(set(offsets))} "
            f"zero={offsets.count(0)}"
        )
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda s: int(s, 0), default=0x11A50)
    ap.add_argument("--record-stride", type=lambda s: int(s, 0), default=0x14)
    ap.add_argument("--alignment", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--field", type=lambda s: int(s, 0), default=0x0c)
    ap.add_argument("--unit", type=lambda s: int(s, 0), default=16)
    args = ap.parse_args()

    size = args.archive.stat().st_size
    rows = load_sidecar(args.sidecar.expanduser(), size)
    by_offset = {r[0]: r for r in rows if r[0] > 0}
    tail_start = size - args.tail_size
    if args.tail_size <= 0 or args.tail_size > size:
        ap.error("tail size outside archive bounds")
    if args.record_stride < 4 or args.field < 0 or args.field + 4 > args.record_stride:
        ap.error("invalid stride/field")
    if not 0 <= args.alignment < args.record_stride:
        ap.error("alignment must be less than stride")
    if args.unit <= 0:
        ap.error("unit must be positive")

    with args.archive.open("rb") as handle:
        handle.seek(tail_start)
        tail = handle.read(args.tail_size)
    if len(tail) != args.tail_size:
        raise OSError("short tail read")

    records = []
    for start in range(args.alignment, len(tail) - args.record_stride + 1, args.record_stride):
        if start + 20 > len(tail):
            continue
        words = struct.unpack_from("<5I", tail, start)
        value = words[args.field // 4] if args.field % 4 == 0 else None
        target = value * args.unit if value is not None else None
        match = by_offset.get(target) if target else None
        records.append((start, words, target, match))

    matched = [(rstart, words, target, row) for rstart, words, target, row in records if row]
    hits = [r[2] for r in matched]
    sorted_hits = all(a < b for a, b in zip(hits, hits[1:]))
    consecutive_sidecar = sum(
        1 for a, b in zip(matched, matched[1:]) if b[3][3] == a[3][3] + 1
    )
    sidecar_lines = [r[3][3] for r in matched]
    line_deltas = Counter(b-a for a, b in zip(sidecar_lines, sidecar_lines[1:]))
    duplicate_target_count = len(hits) - len(set(hits))
    unmatched_records = len(records) - len(matched)

    # Word4 is only a candidate span/size field. Test archive bounds and
    # distance to the next known sidecar offset without assigning semantics.
    span_rows = []
    sorted_sidecar_offsets = sorted(r[0] for r in rows if r[0] > 0)
    import bisect
    category_offsets = defaultdict(list)
    for off, _container, member, _line_no in rows:
        parts = member.split("/")
        # Path layout: intermediate/chunks/<container>/<class>/<member>.chunk.nx
        # Keep container class and member category separate for honest grouping.
        container_class = parts[2] if len(parts) > 2 and parts[0] == "intermediate" and parts[1] == "chunks" else (parts[0] if parts else "unknown")
        member_category = parts[3] if len(parts) > 3 and parts[0] == "intermediate" and parts[1] == "chunks" else "unknown"
        if off > 0:
            category_offsets[container_class].append(off)
    for category in category_offsets:
        category_offsets[category].sort()

    for _start, words, target, row in matched:
        candidate_span = words[4]
        pos = bisect.bisect_right(sorted_sidecar_offsets, row[0])
        next_offset = sorted_sidecar_offsets[pos] if pos < len(sorted_sidecar_offsets) else None
        parts = row[2].split("/")
        container_class = parts[2] if len(parts) > 2 and parts[0] == "intermediate" and parts[1] == "chunks" else (parts[0] if parts else "unknown")
        member_category = parts[3] if len(parts) > 3 and parts[0] == "intermediate" and parts[1] == "chunks" else "unknown"
        same_category_offsets = category_offsets[container_class]
        cat_pos = bisect.bisect_right(same_category_offsets, row[0])
        next_category_offset = same_category_offsets[cat_pos] if cat_pos < len(same_category_offsets) else None
        end = row[0] + candidate_span
        bounded = candidate_span > 0 and end <= size
        before_next = next_offset is None or end <= next_offset
        exact_next = next_offset is not None and end == next_offset
        before_same_category = next_category_offset is None or end <= next_category_offset
        exact_same_category = next_category_offset is not None and end == next_category_offset
        span_rows.append((container_class, member_category, candidate_span, bounded, before_next, exact_next, row[0], end, next_offset, before_same_category, exact_same_category, next_category_offset))

    span_categories = defaultdict(list)
    for item in span_rows:
        span_categories[item[0]].append(item)

    print(f"ARCHIVE_SIZE\t{size}")
    print(f"TAIL_START\t0x{tail_start:x}")
    print(f"TAIL_SIZE\t{len(tail)}")
    print(f"RECORD_STRIDE\t0x{args.record_stride:x}")
    print(f"RECORD_ALIGNMENT\t0x{args.alignment:x}")
    print(f"CANDIDATE_FIELD\t0x{args.field:x}")
    print(f"UNIT_MULTIPLIER\t{args.unit}")
    print(f"RECORDS_SCANNED\t{len(records)}")
    print(f"NONZERO_SIDECAR_MATCHES\t{len(matched)}")
    print(f"UNIQUE_MATCHED_OFFSETS\t{len(set(hits))}")
    print(f"DUPLICATE_MATCHES\t{duplicate_target_count}")
    print(f"UNMATCHED_RECORDS\t{unmatched_records}")
    print(f"MATCH_TARGETS_STRICTLY_INCREASING\t{sorted_hits}")
    print(f"ADJACENT_SIDECAR_ROW_TRANSITIONS\t{consecutive_sidecar}")
    print(f"SIDECAR_LINE_DELTA_TOP\t{line_deltas.most_common(12)}")

    print(f"SIDECAR_INDEXED_OFFSETS\t{len(sorted_sidecar_offsets)}")
    print(f"WORD4_NONZERO_SPANS\t{len(span_rows)}")
    print(f"WORD4_ARCHIVE_BOUNDED\t{sum(x[2] for x in span_rows)}")
    print(f"WORD4_ENDS_BEFORE_NEXT_INDEXED_OFFSET\t{sum(x[3] for x in span_rows)}")
    print(f"WORD4_ENDS_EXACTLY_AT_NEXT_INDEXED_OFFSET\t{sum(x[4] for x in span_rows)}")
    print(f"WORD4_ENDS_BEFORE_NEXT_SAME_CATEGORY_OFFSET\t{sum(x[8] for x in span_rows)}")
    print(f"WORD4_ENDS_EXACTLY_AT_NEXT_SAME_CATEGORY_OFFSET\t{sum(x[9] for x in span_rows)}")
    print("WORD4_CONTAINER_CLASS_SPANS")
    for category, items in sorted(span_categories.items()):
        print(
            f"  {category}: count={len(items)} "
            f"bounded={sum(x[2] for x in items)} "
            f"before_global_next={sum(x[3] for x in items)} "
            f"exact_global_next={sum(x[4] for x in items)} "
            f"before_same_category={sum(x[8] for x in items)} "
            f"exact_same_category={sum(x[9] for x in items)}"
        )
    print("WORD4_SPAN_EXAMPLES")
    for item in span_rows[:16]:
        container_class, member_category, candidate_span, bounded, before_next, exact_next, start, end, next_offset, before_cat, exact_cat, next_cat = item
        print(
            f"  container={container_class} member_category={member_category} start=0x{start:x} "
            f"candidate_span=0x{candidate_span:x} end=0x{end:x} "
            f"next_global={None if next_offset is None else hex(next_offset)} "
            f"next_container={None if next_cat is None else hex(next_cat)} "
            f"bounded={bounded} before_global={before_next} exact_global={exact_next} "
            f"before_container={before_cat} exact_container={exact_cat}"
        )

    for index in range(5):
        values = [r[1][index] for r in records]
        nonzero = [v for v in values if v]
        print(
            f"WORD{index}_SUMMARY\tnonzero={len(nonzero)} "
            f"min={min(nonzero) if nonzero else 0} "
            f"max={max(nonzero) if nonzero else 0} "
            f"unique={len(set(values))} top={Counter(values).most_common(8)}"
        )

    print("\nMATCHED_RECORD_SAMPLES")
    for start, words, target, row in matched[:24]:
        off, container, member, line_no = row
        print(
            f"REC=0x{tail_start+start:x} WORDS="
            f"{','.join(f'{w:08x}' for w in words)} TARGET=0x{target:x} "
            f"SIDE_LINE={line_no} MEMBER={member}"
        )
    print("\nUNMATCHED_RECORD_SAMPLES")
    shown = 0
    for start, words, target, row in records:
        if row:
            continue
        print(
            f"REC=0x{tail_start+start:x} WORDS="
            f"{','.join(f'{w:08x}' for w in words)} CANDIDATE="
            f"{'none' if target is None else hex(target)}"
        )
        shown += 1
        if shown == 12:
            break
    print("LIMITATION\tA candidate numeric match does not establish record schema or field meaning.")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
