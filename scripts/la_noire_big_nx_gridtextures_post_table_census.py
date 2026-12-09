#!/usr/bin/env python3
"""Read-only fixed-window census of candidate gridtextures post-table bytes.

The candidate tag/count/table framing is provisional. This script reports
byte-level distributions only; it does not infer field meanings, member ends,
codec, or payload layout.
"""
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
    args = ap.parse_args(argv)
    if not 0x20 <= args.bytes <= 0x400 or args.bytes % 4:
        ap.error("--bytes must be a multiple of 4 between 0x20 and 0x400")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    size = archive.stat().st_size
    rows = []
    with sidecar.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                raise ValueError(f"unparsed sidecar line {line_no}")
            offset, container, member = parsed
            if not 0 <= offset < size:
                raise ValueError(f"offset outside archive at line {line_no}")
            if member.lower().endswith(SUFFIX):
                rows.append((offset, container, member, line_no))
    if len(rows) != 349 or len({r[0] for r in rows}) != 349:
        raise ValueError(f"gridtextures census mismatch: rows={len(rows)} unique={len({r[0] for r in rows})}")

    records = []
    with archive.open("rb") as stream:
        for offset, container, member, line_no in rows:
            stream.seek(offset)
            head = stream.read(4)
            if len(head) != 4:
                raise OSError(f"short header at 0x{offset:x}")
            tag, count = struct.unpack("<HH", head)
            if tag != 4 or count > 4096:
                raise ValueError(f"unexpected candidate header at sidecar line {line_no}: tag={tag} count={count}")
            table_end = 4 + count * 4
            if offset + table_end + args.bytes > size:
                raise ValueError(f"bounded window crosses archive EOF at sidecar line {line_no}")
            stream.seek(offset + table_end)
            raw = stream.read(args.bytes)
            if len(raw) != args.bytes:
                raise OSError(f"short window at sidecar line {line_no}")
            u32 = struct.unpack("<" + "I" * (len(raw)//4), raw)
            u16 = struct.unpack("<" + "H" * (len(raw)//2), raw)
            zero_run = 0
            for pos in range(0, len(raw), 4):
                if raw[pos:pos+4] == b"\\x00"*4:
                    zero_run += 4
                else:
                    break
            records.append((count, offset, table_end, raw, u32, u16, zero_run, line_no, member))

    print("LA_NOIRE_GRIDTEXTURES_POST_TABLE_CENSUS_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"GRIDTEXTURES_MEMBERS\t{len(records)}")
    print(f"WINDOW_BYTES\t{args.bytes}")
    for idx, label in enumerate(("u32@00", "u32@04", "u32@08", "u32@0c", "u32@10", "u32@14", "u32@18", "u32@1c")):
        vals = [r[4][idx] for r in records]
        common = collections.Counter(vals).most_common(8)
        print(f"{label}\tunique={len(set(vals))}\tcommon={common}")
    print("COUNT_CORRELATION")
    print(f"u32@04_equals_count\t{sum(r[4][1] == r[0] for r in records)}/{len(records)}")
    print(f"u32@08_low16_equals_count\t{sum((r[4][2] & 0xffff) == r[0] for r in records)}/{len(records)}")
    print(f"u32@08_equals_count\t{sum(r[4][2] == r[0] for r in records)}/{len(records)}")
    print(f"adjacent_duplicate_u32_pairs_at_0x10\t{sum(r[4][4] == r[4][5] for r in records)}/{len(records)}")
    print(f"adjacent_duplicate_u32_pairs_at_0x18\t{sum(r[4][6] == r[4][7] for r in records)}/{len(records)}")
    print("ZERO_PREFIX_BYTES_DISTRIBUTION")
    print(collections.Counter(r[6] for r in records).most_common())
    print("WINDOW_SHA256_UNIQUE")
    import hashlib
    print(len({hashlib.sha256(r[3]).digest() for r in records}))
    print("SAMPLE_RECORDS count offset table_end u32_0..u32_7 zero_prefix")
    for r in sorted(records, key=lambda x: x[0])[:20]:
        print(r[0], hex(r[1]), hex(r[2]), ",".join(hex(x) for x in r[4]), r[6])
    print("LIMITATION\tFixed windows only; no member extents, schema, codec, decoding, extraction, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"GRIDTEXTURES_CENSUS_REJECTED\t{exc}", file=sys.stderr)
        raise SystemExit(2)
