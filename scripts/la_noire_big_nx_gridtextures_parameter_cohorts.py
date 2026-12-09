#!/usr/bin/env python3
"""Read-only cohort statistics for candidate gridtextures post-table bytes."""
from __future__ import annotations

import argparse
import collections
import importlib.util
import pathlib
import struct
import sys

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)
SUFFIX = ".gridtextures.chunk.nx"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--bytes", type=lambda x: int(x, 0), default=0x60)
    ap.add_argument("--examples", type=int, default=3)
    args = ap.parse_args(argv)
    if args.bytes != 0x60:
        ap.error("this cohort report currently requires --bytes 0x60")
    if not 1 <= args.examples <= 12:
        ap.error("--examples must be between 1 and 12")
    archive, sidecar = args.archive.expanduser(), args.sidecar.expanduser()
    archive_size = archive.stat().st_size
    rows = []
    with sidecar.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                raise ValueError(f"unparsed sidecar line {line_no}")
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset outside archive at line {line_no}")
            if member.lower().endswith(SUFFIX):
                rows.append((offset, member, line_no))
    if len(rows) != 349 or len({r[0] for r in rows}) != 349:
        raise ValueError(f"expected 349 unique gridtextures rows, got {len(rows)}")

    records = []
    with archive.open("rb") as stream:
        for offset, member, line_no in rows:
            stream.seek(offset)
            header = stream.read(4)
            if len(header) != 4:
                raise OSError(f"short header at 0x{offset:x}")
            tag, count = struct.unpack("<HH", header)
            if tag != 4 or count > 4096:
                raise ValueError(f"candidate header mismatch at line {line_no}: tag={tag} count={count}")
            table_end = 4 + count * 4
            if offset + table_end + 0x60 > archive_size:
                raise ValueError(f"window past archive end at line {line_no}")
            stream.seek(offset + table_end)
            raw = stream.read(0x60)
            if len(raw) != 0x60:
                raise OSError(f"short window at line {line_no}")
            words = struct.unpack("<24I", raw)
            halfwords = struct.unpack("<48H", raw)
            records.append({"count": count, "offset": offset, "member": member,
                            "raw": raw, "w": words, "h": halfwords, "line": line_no})

    print("LA_NOIRE_GRIDTEXTURES_PARAMETER_COHORTS_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{archive_size}")
    print(f"MEMBERS\t{len(records)}")
    print("PAIR_0C_10_BY_COUNT")
    pair_by_count = collections.defaultdict(collections.Counter)
    for r in records:
        pair_by_count[r["count"]][(r["w"][3], r["w"][4])] += 1
    for count in sorted(pair_by_count):
        pairs = pair_by_count[count]
        print(f"count={count}\tn={sum(pairs.values())}\tpairs={pairs.most_common(5)}")
    print("PAIR_FREQUENCIES")
    for pair, n in collections.Counter((r["w"][3], r["w"][4]) for r in records).most_common():
        counts = collections.Counter(r["count"] for r in records if (r["w"][3], r["w"][4]) == pair)
        print(f"pair={pair}\tn={n}\tcount_classes={counts.most_common(10)}")

    cohorts = collections.defaultdict(list)
    for r in records:
        cohorts[r["count"]].append(r)
    print("COHORT_ALIGNED_WORDS")
    for count in sorted(cohorts):
        cohort = cohorts[count]
        if count > 32 and len(cohort) < 2:
            continue
        print(f"COUNT_COHORT count={count} members={len(cohort)}")
        for wi in range(24):
            vals = collections.Counter(r["w"][wi] for r in cohort)
            print(f"  u32@{wi*4:02x} unique={len(vals)} common={vals.most_common(4)}")
        for hi in range(48):
            vals = collections.Counter(r["h"][hi] for r in cohort)
            if len(vals) <= 8:
                print(f"  u16@{hi*2:02x} unique={len(vals)} common={vals.most_common(8)}")

    print("REPRESENTATIVE_RAW_WINDOWS")
    chosen = sorted(records, key=lambda r: (r["count"], r["offset"]))
    emitted = 0
    for r in chosen:
        if emitted >= args.examples * 4:
            break
        if r["count"] not in {1, 2, 3, 8, 11, 13, 32, 53, 85, 144, 205, 248, 283, 321, 344, 371, 390, 421}:
            continue
        print(f"SAMPLE count={r['count']} offset=0x{r['offset']:x} member={r['member']}")
        for pos in range(0, len(r["raw"]), 16):
            print(f"  +0x{pos:02x} " + " ".join(f"{b:02x}" for b in r["raw"][pos:pos+16]))
        emitted += 1
    print("LIMITATION\tFixed-window cohort statistics only; no field labels, member extents, codec, decoding, extraction, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"GRIDTEXTURES_COHORTS_REJECTED\t{exc}", file=sys.stderr)
        raise SystemExit(2)
