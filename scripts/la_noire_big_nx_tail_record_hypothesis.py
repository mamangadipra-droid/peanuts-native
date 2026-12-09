#!/usr/bin/env python3
"""Read-only whole-tail test of candidate 0x14-byte BIG.NX index records.

For every alignment in [0, 0x13], test each candidate u32 field in the first
0x14 bytes and compare exact / 16-byte-scaled values against sidecar offsets.
No field is presumed semantic. The report gives candidate coverage, duplicates,
monotonicity, sidecar line deltas, family coverage, and raw matched/nonmatched
record words. It never extracts, decompresses, follows target values, or writes.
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

MAX_TAIL = 0x40000
STRIDE = 0x14
WORD_OFFSETS = (0x00, 0x04, 0x08, 0x0c, 0x10)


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
            off, container, member = parsed
            if not 0 <= off < archive_size:
                raise ValueError(f"sidecar offset out of bounds at line {line_no}")
            rows.append((off, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722:
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))}")
    return rows


def evaluate(data: bytes, tail_start: int, rows, field: int, alignment: int,
             transform: str):
    targets = {row[0]: row for row in rows}
    records = []
    matched = []
    for local in range(alignment, len(data) - STRIDE + 1, STRIDE):
        words = struct.unpack_from("<5I", data, local)
        value = words[field // 4]
        candidate = value if transform == "absolute" else value * 16
        row = targets.get(candidate) if value else None
        records.append((local, words, candidate, row))
        if row is not None:
            matched.append((local, words, candidate, row))
    ordered = sorted(matched, key=lambda item: item[0])
    line_numbers = [item[3][3] for item in ordered]
    targets_hit = [item[2] for item in ordered]
    families = Counter(family(item[3][2]) for item in ordered)
    return {
        "field": field, "alignment": alignment, "transform": transform,
        "records": records, "matched": matched,
        "unique_targets": len(set(targets_hit)),
        "duplicate_hits": len(targets_hit) - len(set(targets_hit)),
        "monotonic_offsets": all(a < b for a, b in zip(targets_hit, targets_hit[1:])),
        "monotonic_lines": all(a < b for a, b in zip(line_numbers, line_numbers[1:])),
        "consecutive_lines": sum(b == a + 1 for a, b in zip(line_numbers, line_numbers[1:])),
        "line_delta_top": Counter(b - a for a, b in zip(line_numbers, line_numbers[1:])).most_common(8),
        "families": dict(sorted(families.items())),
        "coverage": {key: (families[key], sum(1 for row in rows if family(row[2]) == key))
                     for key in sorted({family(row[2]) for row in rows})},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda value: int(value, 0), default=0x11A50)
    ap.add_argument("--show", type=int, default=16)
    ap.add_argument("--show-nonmatches", type=int, default=8)
    ap.add_argument("--all-alignments", action="store_true",
                    help="test every alignment from 0 through 0x13 (default)")
    ap.add_argument("--field", type=lambda value: int(value, 0), action="append",
                    help="optional candidate word offset; repeatable (default: all five u32 words)")
    args = ap.parse_args()

    archive = args.archive.expanduser()
    size = archive.stat().st_size
    if not 4 <= args.tail_size <= min(size, MAX_TAIL):
        ap.error(f"--tail-size must be 4..0x{min(size, MAX_TAIL):x}")
    if not 0 <= args.show <= 100 or not 0 <= args.show_nonmatches <= 100:
        ap.error("--show and --show-nonmatches must be 0..100")
    fields = tuple(args.field) if args.field else WORD_OFFSETS
    if any(field not in WORD_OFFSETS for field in fields):
        ap.error("--field must be one of 0x00, 0x04, 0x08, 0x0c, 0x10")

    rows = load_rows(args.sidecar.expanduser(), size)
    tail_start = size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        data = stream.read(args.tail_size)
    if len(data) != args.tail_size:
        raise OSError("short tail read")

    print("LA_NOIRE_BIG_NX_WHOLE_TAIL_RECORD_HYPOTHESIS_READ_ONLY")
    print(f"ARCHIVE_BYTES {size}")
    print(f"SIDECAR_ROWS {len(rows)}")
    print(f"TAIL_START 0x{tail_start:x} TAIL_BYTES 0x{len(data):x}")
    print(f"CANDIDATE_STRIDE 0x{STRIDE:x}")
    print(f"CANDIDATE_FIELDS {[hex(field) for field in fields]}")
    results = []
    for alignment in range(STRIDE):
        if len(data) - alignment < STRIDE:
            continue
        for field in fields:
            for transform in ("absolute", "units16"):
                result = evaluate(data, tail_start, rows, field, alignment, transform)
                results.append(result)

    results.sort(key=lambda result: (result["unique_targets"], len(result["matched"]),
                                     result["monotonic_lines"], result["consecutive_lines"]),
                 reverse=True)
    for result in results[:20]:
        matched = result["matched"]
        records_count = len(result["records"])
        print(
            f"CANDIDATE field=0x{result['field']:02x} alignment=0x{result['alignment']:02x} "
            f"transform={result['transform']} records={records_count} hits={len(matched)} "
            f"unique={result['unique_targets']} duplicates={result['duplicate_hits']} "
            f"coverage={result['families']} monotonic_offsets={result['monotonic_offsets']} "
            f"monotonic_lines={result['monotonic_lines']} consecutive_lines={result['consecutive_lines']} "
            f"line_delta_top={result['line_delta_top']}"
        )
        print(f"  FAMILY_COVERAGE {result['coverage']}")
        for local, words, candidate, row in matched[:args.show]:
            print(f"  MATCH local=0x{local:x} absolute=0x{tail_start+local:x} "
                  f"words={','.join(f'{word:08x}' for word in words)} "
                  f"target=0x{candidate:x} line={row[3]} family={family(row[2])} member={row[2]}")
        shown = 0
        for local, words, candidate, row in result["records"]:
            if row is not None:
                continue
            print(f"  NONMATCH local=0x{local:x} absolute=0x{tail_start+local:x} "
                  f"words={','.join(f'{word:08x}' for word in words)} "
                  f"candidate=0x{candidate:x}")
            shown += 1
            if shown >= args.show_nonmatches:
                break
    print("LIMITATION candidate stride/fields/transforms are hypotheses; top correlations do not establish schema.")
    print("LIMITATION no target bytes followed; no member lengths, boundaries, codecs, or extraction inferred.")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
