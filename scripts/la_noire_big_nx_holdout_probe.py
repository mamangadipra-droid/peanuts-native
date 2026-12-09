#!/usr/bin/env python3
"""Read-only stratified gridtextures holdout and PTM prefix survey.

This tool validates a candidate counted-array layout on a deterministic holdout
subset of gridtextures members. It reports only structural consistency and
bounded prefix bytes; it does not follow candidate integers, infer archive
extents, decompress, extract, or write to source inputs.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import pathlib
import sys

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load canonical sidecar parser: {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

GRID_SUFFIX = ".gridtextures.chunk.nx"
MAX_WINDOW = 0x100
MAX_HOLDOUT = 349


def load_rows(path: pathlib.Path, archive_size: int):
    rows = []
    seen = set()
    unparsed = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                unparsed.append(line_no)
                continue
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}")
            if offset in seen:
                raise ValueError(f"duplicate sidecar offset at line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if unparsed:
        raise ValueError(f"unparsed non-empty sidecar lines: {unparsed[:8]}")
    if len(rows) != 7722 or len(seen) != 7722 or offsets != sorted(offsets):
        raise ValueError(
            f"sidecar census mismatch rows={len(rows)} unique={len(seen)} "
            f"ordered={offsets == sorted(offsets)}"
        )
    return rows


def stable_holdout(rows, every: int = 5, residue: int = 1):
    """Pick one deterministic fifth of gridtextures rows by sorted family ordinal."""
    if every < 2 or not 0 <= residue < every:
        raise ValueError("invalid holdout partition")
    family_rows = [row for row in rows if row[2].lower().endswith(GRID_SUFFIX)]
    if len(family_rows) != 349:
        raise ValueError(f"gridtextures census mismatch: {len(family_rows)}")
    selected = [row for index, row in enumerate(family_rows) if index % every == residue]
    if not selected:
        raise ValueError("holdout selection is empty")
    return family_rows, selected


def inspect_grid_member(stream, row, archive_size: int, window: int):
    offset, _container, member, line_no = row
    if offset > archive_size or window > archive_size - offset:
        raise ValueError(f"prefix window crosses EOF at sidecar line {line_no}")
    stream.seek(offset)
    prefix = stream.read(window)
    if len(prefix) != window:
        raise OSError(f"short prefix read at sidecar line {line_no}")
    if len(prefix) < 4:
        raise ValueError("window too small for candidate header")
    tag = int.from_bytes(prefix[:2], "little")
    count = int.from_bytes(prefix[2:4], "little")
    table_end = 4 + count * 4
    # This is only a candidate in-record array boundary. Do not follow any
    # array values or treat the result as the physical member end.
    complete_table_in_window = tag == 4 and table_end <= window
    entries = []
    if complete_table_in_window:
        for pos in range(4, table_end, 4):
            entries.append(int.from_bytes(prefix[pos:pos + 4], "little"))
    return {
        "line": line_no,
        "offset": offset,
        "member": member,
        "tag": tag,
        "count": count,
        "candidate_table_end": table_end,
        "complete_in_window": complete_table_in_window,
        "entries": entries,
        "prefix_sha256": hashlib.sha256(prefix).hexdigest(),
        "first32": prefix[:32].hex(" "),
    }


def fmt_counter(counter):
    return str(dict(sorted(counter.items())))


def run_holdout(archive: pathlib.Path, rows, archive_size: int, window: int):
    all_grid, holdout = stable_holdout(rows)
    # A disjoint complementary training subset is reported as census context
    # only. This command does not train/fit schema parameters on holdout rows.
    holdout_lines = {row[3] for row in holdout}
    train = [row for row in all_grid if row[3] not in holdout_lines]
    results = []
    with archive.open("rb") as stream:
        for row in holdout:
            results.append(inspect_grid_member(stream, row, archive_size, window))
    tag_counts = collections.Counter(item["tag"] for item in results)
    in_window = sum(item["complete_in_window"] for item in results)
    count_values = collections.Counter(item["count"] for item in results)
    table_ends = collections.Counter(
        item["candidate_table_end"] for item in results if item["complete_in_window"]
    )
    print("LA_NOIRE_GRIDTEXTURES_HOLDOUT_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{archive_size}")
    print(f"SIDECAR_ROWS\t{len(rows)}")
    print(f"GRIDTEXTURES_TOTAL\t{len(all_grid)}")
    print(f"TRAINING_CONTEXT_ROWS\t{len(train)}")
    print(f"HOLDOUT_ROWS\t{len(holdout)}")
    print(f"HOLDOUT_PARTITION\tindex_mod_5_eq_1")
    print(f"WINDOW_BYTES\t{window}")
    print(f"TAG_U16_LE_COUNTS\t{fmt_counter(tag_counts)}")
    print(f"CANDIDATE_COUNT_U16_LE_TOP\t{count_values.most_common(16)}")
    print(f"CANDIDATE_TABLE_COMPLETE_WITHIN_WINDOW\t{in_window}/{len(results)}")
    print(f"CANDIDATE_TABLE_END_POSITIONS\t{fmt_counter(table_ends)}")
    for item in results:
        print(
            f"HOLDOUT_MEMBER\tline={item['line']}\toffset=0x{item['offset']:x}"
            f"\ttag={item['tag']}\tcount={item['count']}"
            f"\tcandidate_table_end={item['candidate_table_end']}"
            f"\tcomplete_in_window={item['complete_in_window']}"
        )
        print(f"  MEMBER\t{item['member']}")
        print(f"  PREFIX_SHA256\t{item['prefix_sha256']}")
        print(f"  FIRST32\t{item['first32']}")
        if item["complete_in_window"]:
            print(f"  CANDIDATE_ARRAY_VALUES_U32_LE\t{item['entries']}")
    print("LIMITATION\tThe array layout is a candidate grammar, not a proven format.")
    print("LIMITATION\tCandidate table end is relative to this fixed prefix only, not member/archive extent.")
    print("LIMITATION\tNo candidate integers are followed as offsets; no codec, extraction, or writes.")
    print("DONE_READ_ONLY")


def run_ptm(archive: pathlib.Path, rows, archive_size: int, window: int):
    families = {
        "graphics_pvscell": lambda s: s.endswith(".graphics.pvscell.chunk.nx"),
        "scenecell": lambda s: "/scenecell/" in s and s.endswith(".chunk.nx"),
    }
    print("LA_NOIRE_PTM_STRATIFIED_PREFIX_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{archive_size}")
    for family, predicate in families.items():
        selected = [row for row in rows if predicate(row[2].lower())]
        if not selected:
            print(f"FAMILY\t{family}\tROWS=0")
            continue
        # Five deterministic quantiles span sidecar order without scanning
        # every member or implying that the text order is a physical layout.
        indices = sorted({round(i * (len(selected) - 1) / 4) for i in range(5)})
        print(f"FAMILY\t{family}\tROWS={len(selected)}\tSAMPLES={len(indices)}")
        with archive.open("rb") as stream:
            for index in indices:
                row = selected[index]
                offset, _container, member, line_no = row
                if window > archive_size - offset:
                    raise ValueError(f"PTM prefix crosses EOF at sidecar line {line_no}")
                stream.seek(offset)
                data = stream.read(window)
                if len(data) != window:
                    raise OSError(f"short PTM read at line {line_no}")
                print(
                    f"PTM_SAMPLE\tfamily={family}\tordinal={index}\tline={line_no}"
                    f"\toffset=0x{offset:x}\tfirst4={data[:4].hex()}"
                    f"\tptm_at_zero={data.startswith(b'ptM#')}"
                    f"\tsha256={hashlib.sha256(data).hexdigest()}"
                )
                print(f"  MEMBER\t{member}")
    print("LIMITATION\tStratified fixed prefixes only; no PTM grammar, member length, nesting, or codec inferred.")
    print("LIMITATION\tNo extraction, decompression, or writes.")
    print("DONE_READ_ONLY")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--mode", choices=("gridtextures-holdout", "ptm-prefix", "both"), default="both")
    ap.add_argument("--window", type=lambda value: int(value, 0), default=0x100)
    args = ap.parse_args(argv)
    if not 0x40 <= args.window <= MAX_WINDOW:
        ap.error("--window must be 0x40..0x100")
    archive, sidecar = args.archive.expanduser(), args.sidecar.expanduser()
    try:
        archive_size = archive.stat().st_size
        rows = load_rows(sidecar, archive_size)
        if args.mode in ("gridtextures-holdout", "both"):
            run_holdout(archive, rows, archive_size, args.window)
        if args.mode in ("ptm-prefix", "both"):
            run_ptm(archive, rows, archive_size, args.window)
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"AUDIT_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
