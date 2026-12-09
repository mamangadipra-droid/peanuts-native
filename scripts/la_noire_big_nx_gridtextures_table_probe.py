#!/usr/bin/env python3
"""Bounded follow-up windows for candidate gridtextures counted arrays.

Reads only the first 4-byte candidate header and, for a deterministic capped
subset, exactly the candidate table bytes implied by u16_le tag/count. The
candidate values are printed as literals and are never followed as offsets.
This is a structural probe only: it does not establish member extents, decode
payloads, decompress data, or write to source files.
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
EXPECTED_ROWS = 7722
EXPECTED_GRID = 349
HOLDOUT_MODULUS = 5
HOLDOUT_RESIDUE = 1
DEFAULT_MAX_SAMPLES = 12
HARD_MAX_SAMPLES = 24
DEFAULT_MAX_TABLE_BYTES = 0x400
HARD_MAX_TABLE_BYTES = 0x1000


def load_rows(path: pathlib.Path, archive_size: int):
    rows, seen, unparsed = [], set(), []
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
                raise ValueError(f"offset outside archive at line {line_no}")
            if offset in seen:
                raise ValueError(f"duplicate offset at line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if unparsed:
        raise ValueError(f"unparsed non-empty sidecar lines: {unparsed[:8]}")
    if len(rows) != EXPECTED_ROWS or len(seen) != EXPECTED_ROWS or offsets != sorted(offsets):
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(seen)}")
    return rows


def holdout_rows(rows):
    family = [r for r in rows if r[2].lower().endswith(GRID_SUFFIX)]
    if len(family) != EXPECTED_GRID:
        raise ValueError(f"gridtextures census mismatch: {len(family)}")
    return [r for i, r in enumerate(family) if i % HOLDOUT_MODULUS == HOLDOUT_RESIDUE]


def select_samples(results, max_samples: int):
    eligible = [r for r in results if r["tag"] == 4 and r["table_bytes"] > 0]
    # Sort by candidate byte size then sidecar ordinal so the cap samples
    # several small/medium sizes deterministically rather than the first rows.
    eligible.sort(key=lambda r: (r["table_bytes"], r["ordinal"]))
    if len(eligible) <= max_samples:
        return eligible
    indices = sorted({round(i * (len(eligible) - 1) / (max_samples - 1)) for i in range(max_samples)})
    return [eligible[i] for i in indices]


def read_candidate_header(stream, row, archive_size):
    offset, _container, member, line_no = row
    if offset < 0 or offset > archive_size or 4 > archive_size - offset:
        raise ValueError(f"candidate header crosses EOF at line {line_no}")
    stream.seek(offset)
    header = stream.read(4)
    if len(header) != 4:
        raise OSError(f"short candidate header at line {line_no}")
    tag = int.from_bytes(header[:2], "little")
    count = int.from_bytes(header[2:], "little")
    table_bytes = count * 4
    total_candidate_bytes = 4 + table_bytes
    return {
        "offset": offset, "member": member, "line": line_no,
        "tag": tag, "count": count, "table_bytes": table_bytes,
        "total_candidate_bytes": total_candidate_bytes,
        "candidate_end": offset + total_candidate_bytes,
    }


def read_exact_candidate_table(stream, info, archive_size, max_table_bytes):
    size = info["table_bytes"]
    if size > max_table_bytes:
        raise ValueError(f"candidate table {size} exceeds cap {max_table_bytes}")
    start = info["offset"] + 4
    if start > archive_size or size > archive_size - start:
        raise ValueError("candidate table read crosses archive EOF")
    stream.seek(start)
    raw = stream.read(size)
    if len(raw) != size:
        raise OSError(f"short candidate table read: {len(raw)} of {size}")
    values = [
        int.from_bytes(raw[pos:pos + 4], "little")
        for pos in range(0, len(raw), 4)
    ]
    return raw, values


def analyze(archive, rows, archive_size, max_samples, max_table_bytes):
    holdout = holdout_rows(rows)
    first_pass = []
    with archive.open("rb") as stream:
        for ordinal, row in enumerate(holdout):
            info = read_candidate_header(stream, row, archive_size)
            info["ordinal"] = ordinal
            first_pass.append(info)
        chosen = select_samples(first_pass, max_samples)
        results = []
        for info in chosen:
            row = next(r for r in holdout if r[3] == info["line"])
            record = dict(info)
            record["read_status"] = "NOT_READ_CAP"
            record["values"] = []
            record["table_sha256"] = None
            try:
                raw, values = read_exact_candidate_table(
                    stream, record, archive_size, max_table_bytes
                )
            except (ValueError, OSError) as exc:
                record["read_status"] = f"REJECTED:{exc}"
            else:
                record["read_status"] = "READ_EXACT"
                record["values"] = values
                record["table_sha256"] = hashlib.sha256(raw).hexdigest()
            results.append(record)
    return holdout, first_pass, results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--max-samples", type=int, default=DEFAULT_MAX_SAMPLES)
    ap.add_argument("--max-table-bytes", type=lambda x: int(x, 0), default=DEFAULT_MAX_TABLE_BYTES)
    args = ap.parse_args(argv)
    if not 1 <= args.max_samples <= HARD_MAX_SAMPLES:
        ap.error(f"--max-samples must be 1..{HARD_MAX_SAMPLES}")
    if not 0 <= args.max_table_bytes <= HARD_MAX_TABLE_BYTES:
        ap.error(f"--max-table-bytes must be 0..{HARD_MAX_TABLE_BYTES}")
    archive, sidecar = args.archive.expanduser(), args.sidecar.expanduser()
    try:
        size = archive.stat().st_size
        rows = load_rows(sidecar, size)
        holdout, all_headers, results = analyze(
            archive, rows, size, args.max_samples, args.max_table_bytes
        )
        tags = collections.Counter(item["tag"] for item in all_headers)
        counts = collections.Counter(item["count"] for item in all_headers)
        print("LA_NOIRE_GRIDTEXTURES_CANDIDATE_TABLE_BOUNDED_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"HOLDOUT_ROWS\t{len(holdout)}")
        print(f"HOLDOUT_TAGS\t{dict(tags)}")
        print(f"HOLDOUT_COUNT_TOP\t{counts.most_common(20)}")
        print(f"SELECTED_TABLE_SAMPLES\t{len(results)}")
        print(f"MAX_TABLE_BYTES\t{args.max_table_bytes}")
        status_counts = collections.Counter(item["read_status"].split(":")[0] for item in results)
        print(f"TABLE_READ_STATUS\t{dict(status_counts)}")
        for item in results:
            print(
                f"SAMPLE\tordinal={item['ordinal']}\tline={item['line']}"
                f"\toffset=0x{item['offset']:x}\ttag={item['tag']}\tcount={item['count']}"
                f"\ttable_bytes={item['table_bytes']}\tcandidate_end=0x{item['candidate_end']:x}"
                f"\tstatus={item['read_status']}"
            )
            print(f"  MEMBER\t{item['member']}")
            if item["table_sha256"]:
                print(f"  TABLE_SHA256\t{item['table_sha256']}")
                print(f"  VALUES_U32_LE_LITERAL_ONLY\t{item['values']}")
        print("LIMITATION\tCandidate end is not a proven physical member end.")
        print("LIMITATION\tValues are literal integers only; never followed as pointers or offsets.")
        print("LIMITATION\tNo codec, decompression, payload extraction, or source writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"PROBE_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
