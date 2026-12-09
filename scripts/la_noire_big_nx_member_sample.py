#!/usr/bin/env python3
"""Safely sample indexed member starts from populated.bd.big.nx.

This tool only copies a caller-selected number of bytes from an indexed offset
to a separate output file. It does not decompress, infer a member length, or
modify the source archive/sidecar. Use for PTM/TAG0 header inspection only.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import sys

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


def load_rows(sidecar: pathlib.Path, archive_size: int):
    rows = []
    with sidecar.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is None:
                continue
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}: {offset}")
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722 or offsets.count(0) != 1:
        raise ValueError(
            f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))} "
            f"zero={offsets.count(0)}"
        )
    for index, (left, right) in enumerate(zip(offsets, offsets[1:]), 1):
        if right <= left:
            raise ValueError(
                "sidecar offsets must be strictly increasing: "
                f"line {rows[index - 1][3]} offset=0x{left:x}, "
                f"line {rows[index][3]} offset=0x{right:x}"
            )
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--line", required=True, type=int, help="1-based sidecar line number")
    ap.add_argument("--bytes", type=lambda x: int(x, 0), default=0x100,
                    help="sample byte count (max 0x100000)")
    ap.add_argument("--output", required=True, type=pathlib.Path)
    args = ap.parse_args()

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    output = args.output.expanduser()
    size = archive.stat().st_size
    if not 1 <= args.bytes <= 0x100000:
        ap.error("--bytes must be between 1 and 0x100000")
    if args.line <= 0:
        ap.error("--line must be a positive 1-based line number")
    rows = load_rows(sidecar, size)
    selected = next((row for row in rows if row[3] == args.line), None)
    if selected is None:
        ap.error(f"sidecar line not found: {args.line}")
    offset, container, member, line_no = selected
    if offset + args.bytes > size:
        ap.error("requested sample would cross archive EOF")
    if output.resolve() in (archive.resolve(), sidecar.resolve()):
        ap.error("output must not overwrite source archive or sidecar")
    output.parent.mkdir(parents=True, exist_ok=True)

    with archive.open("rb") as src:
        src.seek(offset)
        data = src.read(args.bytes)
    if len(data) != args.bytes:
        raise OSError(f"short sample read: {len(data)} of {args.bytes}")
    with output.open("xb") as dst:
        dst.write(data)

    print("BIG_NX_MEMBER_SAMPLE — READ ONLY")
    print(f"SIDE_LINE\t{line_no}")
    print(f"OFFSET\t0x{offset:x}")
    print(f"BYTES\t{len(data)}")
    print(f"CONTAINER\t{container}")
    print(f"MEMBER\t{member}")
    print(f"OUTPUT\t{output}")
    print(f"FIRST_32\t{data[:32].hex()}")
    print("LIMITATION\tThis is a bounded prefix sample, not a decoded or complete member.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
