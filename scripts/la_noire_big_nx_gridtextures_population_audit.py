#!/usr/bin/env python3
"""Read-only population audit of candidate gridtextures table framing.

Candidate interpretation: u16_le tag, u16_le count, then count u32_le values.
The script measures bounded readability and literal-value properties. It does
not prove member extents, field semantics, codec, or payload boundaries.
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
    raise RuntimeError(f"cannot load canonical sidecar parser: {SCANNER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

EXPECTED_ROWS = 7722
EXPECTED_GRID = 349
GRID_SUFFIX = ".gridtextures.chunk.nx"
HARD_MAX_TABLE_BYTES = 0x1000
HARD_MAX_POST_BYTES = 0x40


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
    grid = [row for row in rows if row[2].lower().endswith(GRID_SUFFIX)]
    if len(grid) != EXPECTED_GRID:
        raise ValueError(f"gridtextures census mismatch rows={len(grid)}")
    return rows, grid


def inspect_header(stream, row, archive_size):
    offset, _container, member, line_no = row
    if offset > archive_size or 4 > archive_size - offset:
        raise ValueError(f"header crosses archive EOF at sidecar line {line_no}")
    stream.seek(offset)
    raw = stream.read(4)
    if len(raw) != 4:
        raise OSError(f"short header read at sidecar line {line_no}")
    tag, count = struct.unpack("<HH", raw)
    table_bytes = count * 4
    return {
        "offset": offset, "member": member, "line": line_no,
        "tag": tag, "count": count, "table_bytes": table_bytes,
        "table_start": offset + 4, "table_end": offset + 4 + table_bytes,
    }


def read_table(stream, item, archive_size, max_table_bytes):
    size = item["table_bytes"]
    if size > max_table_bytes:
        raise ValueError(f"table {size} exceeds cap {max_table_bytes}")
    start = item["table_start"]
    if start > archive_size or size > archive_size - start:
        raise ValueError("table crosses archive EOF")
    stream.seek(start)
    raw = stream.read(size)
    if len(raw) != size:
        raise OSError(f"short table read: {len(raw)} of {size}")
    values = struct.unpack("<" + "I" * item["count"], raw) if item["count"] else ()
    return raw, values


def read_post_window(stream, item, archive_size, post_bytes):
    start = item["table_end"]
    if start > archive_size or post_bytes > archive_size - start:
        raise ValueError("post-table candidate window crosses archive EOF")
    stream.seek(start)
    raw = stream.read(post_bytes)
    if len(raw) != post_bytes:
        raise OSError(f"short post-table window: {len(raw)} of {post_bytes}")
    return raw


def summarize(item, values, table_raw, post_raw):
    duplicates = len(values) - len(set(values))
    return {
        "strict": all(a < b for a, b in zip(values, values[1:])),
        "nondecreasing": all(a <= b for a, b in zip(values, values[1:])),
        "duplicates": duplicates,
        "table_sha256": hashlib.sha256(table_raw).hexdigest(),
        "post_sha256": hashlib.sha256(post_raw).hexdigest(),
        "post_zero_bytes": post_raw.count(0),
        "first_values": tuple(values[:8]),
        "last_values": tuple(values[-8:]) if values else (),
    }


def analyze(archive: pathlib.Path, rows, archive_size: int, max_table_bytes: int, post_bytes: int):
    results = []
    with archive.open("rb") as stream:
        for row in rows:
            item = inspect_header(stream, row, archive_size)
            record = dict(item)
            record["status"] = "REJECTED"
            record["summary"] = None
            try:
                table_raw, values = read_table(stream, record, archive_size, max_table_bytes)
                post_raw = read_post_window(stream, record, archive_size, post_bytes)
            except (ValueError, OSError) as exc:
                record["reason"] = str(exc)
            else:
                record["status"] = "READ_EXACT"
                record["reason"] = ""
                record["summary"] = summarize(record, values, table_raw, post_raw)
            results.append(record)
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--max-table-bytes", type=lambda v: int(v, 0), default=HARD_MAX_TABLE_BYTES)
    ap.add_argument("--post-bytes", type=lambda v: int(v, 0), default=0x20)
    ap.add_argument("--show", type=int, default=12)
    args = ap.parse_args(argv)
    if not 0 <= args.max_table_bytes <= HARD_MAX_TABLE_BYTES:
        ap.error(f"--max-table-bytes must be 0..0x{HARD_MAX_TABLE_BYTES:x}")
    if not 0 <= args.post_bytes <= HARD_MAX_POST_BYTES or args.post_bytes % 4:
        ap.error(f"--post-bytes must be 0..0x{HARD_MAX_POST_BYTES:x} and multiple of 4")
    if not 0 <= args.show <= EXPECTED_GRID:
        ap.error(f"--show must be 0..{EXPECTED_GRID}")
    archive, sidecar = args.archive.expanduser(), args.sidecar.expanduser()
    try:
        size = archive.stat().st_size
        rows, grid = load_rows(sidecar, size)
        results = analyze(archive, grid, size, args.max_table_bytes, args.post_bytes)
        statuses = collections.Counter(item["status"] for item in results)
        tags = collections.Counter(item["tag"] for item in results)
        counts = collections.Counter(item["count"] for item in results)
        good = [r for r in results if r["summary"] is not None]
        print("LA_NOIRE_GRIDTEXTURES_POPULATION_AUDIT_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"GRIDTEXTURES_ROWS\t{len(grid)}")
        print(f"TAG_COUNTS\t{dict(tags)}")
        print(f"COUNT_TOP\t{counts.most_common(24)}")
        print(f"TABLE_CAP_BYTES\t{args.max_table_bytes}")
        print(f"POST_WINDOW_BYTES\t{args.post_bytes}")
        print(f"READ_STATUS\t{dict(statuses)}")
        print(f"READABLE_STRICTLY_INCREASING\t{sum(r['summary']['strict'] for r in good)}/{len(good)}")
        print(f"READABLE_NONDECREASING\t{sum(r['summary']['nondecreasing'] for r in good)}/{len(good)}")
        print(f"READABLE_WITH_DUPLICATES\t{sum(r['summary']['duplicates'] > 0 for r in good)}/{len(good)}")
        print("SAMPLES")
        for item in good[:args.show]:
            s = item["summary"]
            print(f"SAMPLE\tline={item['line']}\toffset=0x{item['offset']:x}\ttag={item['tag']}\tcount={item['count']}\ttable_bytes={item['table_bytes']}\tcandidate_end=0x{item['table_end']:x}\tstrict={s['strict']}\tduplicates={s['duplicates']}")
            print(f"  MEMBER\t{item['member']}")
            print(f"  TABLE_SHA256\t{s['table_sha256']}")
            print(f"  POST_SHA256\t{s['post_sha256']} ZERO_BYTES={s['post_zero_bytes']}")
            print(f"  VALUES_FIRST8_LITERAL\t{s['first_values']}")
            print(f"  VALUES_LAST8_LITERAL\t{s['last_values']}")
        for item in results:
            if item["status"] != "READ_EXACT":
                print(f"REJECTED\tline={item['line']}\toffset=0x{item['offset']:x}\ttable_bytes={item['table_bytes']}\treason={item['reason']}")
        print("LIMITATION\tCandidate end is not a proven physical member boundary.")
        print("LIMITATION\tTable/post hashes describe raw bytes only.")
        print("LIMITATION\tLiteral values are never followed as pointers or offsets.")
        print("LIMITATION\tNo codec, decompression, extraction, or source writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError, struct.error) as exc:
        print(f"POPULATION_AUDIT_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
