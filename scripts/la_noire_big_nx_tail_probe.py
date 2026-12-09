#!/usr/bin/env python3
"""Read-only candidate correlation and bounded raw-context inspection.

This tool does not decode BIG.NX records or infer field semantics. It correlates
candidate numeric values with a trusted sidecar, collapses equivalent scans,
and can display raw bytes around selected candidate and non-candidate records.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import struct
from collections import defaultdict
from typing import NamedTuple

SCRIPT = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_shader_scan", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {SCRIPT}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


class Candidate(NamedTuple):
    width: int
    stride: int
    field: int
    alignment: int
    transform: str
    hits: tuple[tuple[int, int, int, str], ...]  # record start, target, sidecar line, category

    @property
    def unique_targets(self) -> int:
        return len({hit[1] for hit in self.hits})

    @property
    def duplicates(self) -> int:
        return len(self.hits) - self.unique_targets

    @property
    def monotonic(self) -> bool:
        ordered = sorted(self.hits, key=lambda hit: hit[0])
        return all(a[2] < b[2] for a, b in zip(ordered, ordered[1:]))

    @property
    def consecutive_transitions(self) -> int:
        ordered = sorted(self.hits, key=lambda hit: hit[0])
        return sum(b[2] == a[2] + 1 for a, b in zip(ordered, ordered[1:]))

    @property
    def signature(self) -> tuple:
        return tuple(sorted((hit[1], hit[2], hit[3]) for hit in self.hits))


def load_rows(sidecar: pathlib.Path, archive_size: int):
    rows = []
    with sidecar.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is not None:
                off, container, member = parsed
                if not 0 <= off < archive_size:
                    raise ValueError(f"sidecar offset out of bounds at line {line_no}: {off}")
                rows.append((off, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(
            f"unexpected sidecar census rows={len(rows)} unique={len(set(offsets))} "
            f"zero={offsets.count(0)}"
        )
    return rows


def member_category(member: str) -> str | None:
    lowered = member.lower()
    if "graphics2" in lowered:
        return "graphics2"
    if "gridtextures" in lowered:
        return "gridtextures"
    return None


def transform_value(value: int, transform: str, tail_start: int) -> int | None:
    if value == 0:
        return None
    if transform == "units16":
        return value * 16
    if transform == "tail_relative":
        return tail_start + value
    if transform in ("absolute", "archive_relative"):
        return value
    raise ValueError(f"unknown transform: {transform}")


def scan_candidates(tail: bytes, tail_start: int, targets: dict[int, tuple[int, str]],
                    min_matches: int = 3) -> list[Candidate]:
    candidates = []
    for width, unpack in ((4, "<I"), (8, "<Q")):
        for stride in range(0x10, 0x41, 4):
            if stride < width:
                continue
            for alignment in range(stride):
                for field in range(0, stride - width + 1, 4):
                    for transform in ("absolute", "units16", "tail_relative"):
                        hits = []
                        for record_start in range(alignment, len(tail) - stride + 1, stride):
                            value = struct.unpack_from(unpack, tail, record_start + field)[0]
                            target = transform_value(value, transform, tail_start)
                            row = targets.get(target) if target is not None else None
                            if row is not None:
                                line_no, category = row
                                hits.append((record_start, target, line_no, category))
                        candidate = Candidate(width, stride, field, alignment, transform, tuple(hits))
                        if candidate.unique_targets >= min_matches:
                            candidates.append(candidate)
    return candidates


def collapse_equivalent(candidates: list[Candidate]) -> list[tuple[Candidate, int]]:
    groups: dict[tuple, list[Candidate]] = defaultdict(list)
    for candidate in candidates:
        groups[candidate.signature].append(candidate)
    representatives = []
    for group in groups.values():
        representative = min(
            group,
            key=lambda c: (c.alignment != 0, c.stride, c.field, c.alignment, c.width),
        )
        representatives.append((representative, len(group)))
    representatives.sort(
        key=lambda item: (
            item[0].unique_targets,
            item[0].monotonic,
            -item[0].duplicates,
            item[0].consecutive_transitions,
        ),
        reverse=True,
    )
    return representatives


def inspect_record_context(stream, archive_size: int, absolute_record_start: int,
                           stride: int, radius: int) -> tuple[int, bytes]:
    if radius < 0 or stride <= 0:
        raise ValueError("radius must be nonnegative and stride positive")
    start = max(0, absolute_record_start - radius)
    end = min(archive_size, absolute_record_start + stride + radius)
    if end <= start:
        raise ValueError("empty record context")
    stream.seek(start)
    data = stream.read(end - start)
    if len(data) != end - start:
        raise OSError(f"short read at 0x{start:x}: expected {end-start}, got {len(data)}")
    return start, data


def format_context(label: str, start: int, data: bytes) -> str:
    lines = [f"CONTEXT {label} START=0x{start:x} BYTES={len(data)}"]
    for line_offset in range(0, len(data), 16):
        chunk = data[line_offset:line_offset + 16]
        hex_bytes = " ".join(f"{value:02x}" for value in chunk)
        ascii_bytes = "".join(chr(value) if 32 <= value < 127 else "." for value in chunk)
        lines.append(f"  0x{start + line_offset:016x}  {hex_bytes:<47}  {ascii_bytes}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda x: int(x, 0), default=0x11A50)
    ap.add_argument("--min-matches", type=int, default=3)
    ap.add_argument("--category", choices=("graphics2", "gridtextures", "both"), default="both")
    ap.add_argument("--show", type=int, default=12)
    ap.add_argument("--contexts", type=int, default=0,
                    help="show up to N matched record contexts and N nearby non-match contexts for the top candidate")
    ap.add_argument("--context-radius", type=lambda x: int(x, 0), default=0x20)
    args = ap.parse_args()

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    archive_size = archive.stat().st_size
    if args.tail_size < 4 or args.tail_size > archive_size:
        ap.error("--tail-size must be within archive bounds")
    if args.min_matches < 2 or args.show < 0 or args.contexts < 0:
        ap.error("--min-matches must be >= 2; --show and --contexts must be nonnegative")
    if args.context_radius > 0x1000:
        ap.error("--context-radius is capped at 0x1000")

    rows = load_rows(sidecar, archive_size)
    targets: dict[int, tuple[int, str]] = {}
    category_counts = defaultdict(int)
    for offset, _container, member, line_no in rows:
        category = member_category(member)
        if category is None or (args.category != "both" and category != args.category):
            continue
        targets[offset] = (line_no, category)
        category_counts[category] += 1

    tail_start = archive_size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        tail = stream.read(args.tail_size)
    if len(tail) != args.tail_size:
        raise OSError("short tail read")

    raw_candidates = scan_candidates(tail, tail_start, targets, args.min_matches)
    grouped = collapse_equivalent(raw_candidates)
    print(f"ARCHIVE_SIZE\t{archive_size}")
    print(f"TAIL_START\t0x{tail_start:x}")
    print(f"TAIL_SIZE\t{len(tail)}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"TARGET_ROWS\t{len(targets)}")
    print(f"TARGET_CATEGORY_COUNTS\t{dict(sorted(category_counts.items()))}")
    print(f"RAW_CANDIDATE_FORMULAS\t{len(raw_candidates)}")
    print(f"EQUIVALENT_GROUPS\t{len(grouped)}")
    print("NOTE\tabsolute and archive-relative are the same coordinate space for this file")
    print("NOTE\tno candidate establishes a table schema without independent structural corroboration")
    for candidate, equivalent_count in grouped[:args.show]:
        ordered = sorted(candidate.hits, key=lambda hit: hit[0])
        print(
            f"CANDIDATE unique={candidate.unique_targets} monotonic={candidate.monotonic} "
            f"duplicates={candidate.duplicates} consecutive_sidecar={candidate.consecutive_transitions} "
            f"equivalent_formulas={equivalent_count} width={candidate.width} "
            f"stride=0x{candidate.stride:x} alignment=0x{candidate.alignment:x} "
            f"field=0x{candidate.field:x} transform={candidate.transform}"
        )
        for record_start, target, line_no, category in ordered[:args.show]:
            print(
                f"  RECORD=0x{tail_start + record_start:x} TARGET=0x{target:x} "
                f"LINE={line_no} CATEGORY={category}"
            )

    if args.contexts and grouped:
        best = grouped[0][0]
        matched_starts = {tail_start + hit[0] for hit in best.hits}
        all_starts = list(range(tail_start + best.alignment,
                                tail_start + len(tail) - best.stride + 1,
                                best.stride))
        nonmatches = [start for start in all_starts if start not in matched_starts]
        print(f"CONTEXT_MODE\tstride=0x{best.stride:x} alignment=0x{best.alignment:x} "
              f"field=0x{best.field:x} width={best.width} transform={best.transform}")
        with archive.open("rb") as stream:
            for index, start in enumerate(sorted(matched_starts)[:args.contexts], 1):
                base, data = inspect_record_context(
                    stream, archive_size, start, best.stride, args.context_radius
                )
                print(format_context(f"MATCH_{index}", base, data))
            for index, start in enumerate(nonmatches[:args.contexts], 1):
                base, data = inspect_record_context(
                    stream, archive_size, start, best.stride, args.context_radius
                )
                print(format_context(f"NONMATCH_{index}", base, data))

    if not grouped:
        print("STATUS\tNO_SECOND_INDEX_CANDIDATE")
    elif not any(candidate.monotonic for candidate, _count in grouped):
        print("STATUS\tNO_MONOTONIC_SECOND_INDEX_CANDIDATE")
    else:
        print("STATUS\tMONOTONIC_NUMERIC_CANDIDATE_ONLY")
    print("LIMITATION\tNo field semantics, member lengths, chunkpack codec, or shader payload are inferred.")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
