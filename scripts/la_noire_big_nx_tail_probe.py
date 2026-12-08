#!/usr/bin/env python3
"""Read-only candidate correlation for populated.bd.big.nx tail metadata.

This probe is deliberately diagnostic only: it does not claim a table layout,
extract members, or infer member sizes. It compares plausible 32/64-bit field
representations against the trusted text sidecar and reports unique identities.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import struct
from collections import defaultdict

SCRIPT = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_shader_scan", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {SCRIPT}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


def load_rows(sidecar: pathlib.Path, archive_size: int):
    rows = []
    with sidecar.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is not None:
                off, container, member = parsed
                if off < 0 or off >= archive_size:
                    raise ValueError(f"sidecar offset out of bounds at line {line_no}: {off}")
                rows.append((off, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722:
        raise ValueError(
            f"unexpected sidecar census rows={len(rows)} unique={len(set(offsets))}"
        )
    if offsets.count(0) != 1:
        raise ValueError(f"expected exactly one legitimate zero offset; got {offsets.count(0)}")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda x: int(x, 0), default=0x11A50)
    ap.add_argument("--min-matches", type=int, default=3)
    args = ap.parse_args()

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    archive_size = archive.stat().st_size
    if args.tail_size < 4 or args.tail_size > archive_size:
        ap.error("--tail-size must be within archive bounds")

    rows = load_rows(sidecar, archive_size)
    offsets_to_rows = defaultdict(list)
    for row in rows:
        if row[0] > 0:
            offsets_to_rows[row[0]].append(row)

    tail_start = archive_size - args.tail_size
    with archive.open("rb") as stream:
        stream.seek(tail_start)
        tail = stream.read(args.tail_size)
    if len(tail) != args.tail_size:
        raise OSError("short tail read")

    final_u32 = struct.unpack_from("<I", tail, len(tail) - 4)[0]
    print(f"ARCHIVE_SIZE\\t{archive_size}")
    print(f"TAIL_START\\t0x{tail_start:x}")
    print(f"TAIL_BYTES\\t{len(tail)}")
    print(f"SIDECAR_ROWS\\t{len(rows)}")
    print(f"SIDECAR_UNIQUE\\t{len(offsets_to_rows) + 1}")
    print("SIDECAR_ZERO_OFFSETS\\t1")
    print(f"SIDECAR_POSITIVE_UNIQUE\\t{len(offsets_to_rows)}")
    print(f"FINAL_U32\\t0x{final_u32:x}")

    formulas = []
    for width, unpack in ((4, "<I"), (8, "<Q")):
        for stride in range(0x10, 0x41, width):
            for field in range(0, stride - width + 1, width):
                for alignment in range(stride):
                    for transform in ("absolute", "tail_relative", "archive_relative", "units16"):
                        found = {}
                        for record_start in range(alignment, len(tail) - stride + 1, stride):
                            value = struct.unpack_from(unpack, tail, record_start + field)[0]
                            if value == 0:
                                continue
                            if transform == "absolute":
                                candidate = value
                            elif transform == "tail_relative":
                                candidate = tail_start + value
                            elif transform == "archive_relative":
                                candidate = value
                            else:
                                candidate = value * 16
                            matching_rows = offsets_to_rows.get(candidate)
                            if matching_rows:
                                found[record_start] = (candidate, matching_rows)
                        distinct_offsets = {v[0] for v in found.values()}
                        if len(distinct_offsets) >= args.min_matches:
                            formulas.append(
                                (len(found), len(distinct_offsets), width, stride, field,
                                 alignment, transform, found)
                            )

    formulas.sort(key=lambda x: (x[1], x[0]), reverse=True)
    print("\\nCANDIDATE_MATCHES_NONZERO")
    if not formulas:
        print("NO_FORMULA_REACHED_MIN_MATCHES")
    for total, unique, width, stride, field, alignment, transform, found in formulas[:25]:
        print(
            f"FORMULA matches={total} unique_offsets={unique} width={width} "
            f"stride=0x{stride:x} field=0x{field:x} alignment=0x{alignment:x} "
            f"transform={transform}"
        )
        shown = 0
        for record_start, (candidate, matched_rows) in sorted(found.items()):
            for off, container, member, line_no in matched_rows:
                print(
                    f"  record=0x{tail_start + record_start:x} value=0x{candidate:x} "
                    f"sidecar_line={line_no} container={container!r} member={member!r}"
                )
                shown += 1
                if shown >= 10:
                    break
            if shown >= 10:
                break

    print("\\nLIMITATION\\tA mathematical match is only a candidate relation, not proof of a table schema.")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
