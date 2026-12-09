#!/usr/bin/env python3
"""Read-only raw/LE16/BE16 survey after candidate gridtextures tables.

This does not assign field meanings, infer member extents, or decode payloads.
It selects one indexed gridtextures sample for each distinct candidate count
(up to --samples), then prints raw bytes and both u16 interpretations.
"""
from __future__ import annotations

import argparse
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


def load_rows(sidecar: pathlib.Path, archive_size: int):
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
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets != sorted(offsets):
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))}")
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--bytes", type=lambda value: int(value, 0), default=0x60)
    ap.add_argument("--samples", type=int, default=12)
    args = ap.parse_args(argv)
    if not 2 <= args.bytes <= 0x400 or args.bytes % 2:
        ap.error("--bytes must be even and between 2 and 0x400")
    if not 1 <= args.samples <= 32:
        ap.error("--samples must be 1..32")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    size = archive.stat().st_size
    rows = load_rows(sidecar, size)
    selected = [row for row in rows if row[2].lower().endswith(SUFFIX)]
    if len(selected) != 349:
        raise ValueError(f"gridtextures census mismatch: {len(selected)}")

    representatives = {}
    with archive.open("rb") as stream:
        for offset, container, member, line_no in selected:
            if offset + 4 > size:
                raise ValueError(f"header crosses archive EOF at sidecar line {line_no}")
            stream.seek(offset)
            header = stream.read(4)
            if len(header) != 4:
                raise OSError(f"short header read at 0x{offset:x}")
            tag, count = struct.unpack("<HH", header)
            if tag != 4:
                continue
            table_end = 4 + count * 4
            if count > 4096 or table_end + args.bytes > 0x10000:
                continue
            if offset + table_end + args.bytes > size:
                continue
            representatives.setdefault(count, (offset, container, member, line_no, table_end))

        chosen_counts = sorted(representatives)
        if len(chosen_counts) > args.samples:
            if args.samples == 1:
                chosen_counts = [chosen_counts[len(chosen_counts) // 2]]
            else:
                indexes = [round(i * (len(chosen_counts) - 1) / (args.samples - 1))
                           for i in range(args.samples)]
                chosen_counts = [chosen_counts[i] for i in sorted(set(indexes))]

        print("LA_NOIRE_GRIDTEXTURES_POST_TABLE_ENDIAN_SURVEY_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"GRIDTEXTURES_ROWS\t{len(selected)}")
        print(f"DISTINCT_TAG4_COUNTS\t{len(representatives)}")
        print(f"SELECTED_COUNTS\t{chosen_counts}")
        for count in chosen_counts:
            offset, container, member, line_no, table_end = representatives[count]
            stream.seek(offset + table_end)
            raw = stream.read(args.bytes)
            if len(raw) != args.bytes:
                raise OSError(f"short post-table read at archive offset 0x{offset+table_end:x}")
            n = len(raw) // 2
            le = struct.unpack("<" + "H" * n, raw)
            be = struct.unpack(">" + "H" * n, raw)
            print(f"\nSAMPLE\tline={line_no}\toffset=0x{offset:x}\ttag=4"
                  f"\tcount={count}\ttable_end=0x{table_end:x}")
            print(f"MEMBER\t{member}")
            print(f"CONTAINER\t{container}")
            print("RAW")
            for pos in range(0, len(raw), 16):
                print(f"{table_end+pos:08x} " + raw[pos:pos+16].hex(" "))
            print("OFFSET\tLE16\tBE16")
            for i, (a, b) in enumerate(zip(le, be)):
                print(f"0x{table_end+i*2:04x}\t{a}\t{b}")
    print("\nLIMITATION\tCandidate table framing only; field meanings and endian rules remain unknown.")
    print("LIMITATION\tNo member extents, codec, extraction, decompression, or writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"GRIDTEXTURES_ENDIAN_SURVEY_REJECTED\t{exc}", file=sys.stderr)
        raise SystemExit(2)
