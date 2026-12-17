#!/usr/bin/env python3
"""Read-only cross-member census of repeated 4-byte sequences in gridtextures.

Reads one fixed-size prefix at each independently indexed gridtextures row.
It counts each 4-byte value at most once per member for member coverage, while
retaining all local positions and alignment residues. It never interprets
values as pointers, lengths, offsets, codecs, or member boundaries.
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
    raise RuntimeError(f"cannot load sidecar parser: {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

SUFFIX = ".gridtextures.chunk.nx"
MAX_WINDOW = 0x100


def load_rows(path: pathlib.Path, archive_size: int):
    rows = []
    seen = set()
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                raise ValueError(f"unparsed non-empty sidecar line {line_no}")
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}")
            if offset in seen:
                raise ValueError(f"duplicate sidecar offset at line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(seen) != 7722 or offsets != sorted(offsets):
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(seen)}")
    return rows


def scan_prefixes(archive: pathlib.Path, rows, window: int):
    selected = [row for row in rows if row[2].lower().endswith(SUFFIX)]
    if len(selected) != 349:
        raise ValueError(f"gridtextures row census mismatch: {len(selected)}")
    occurrence_members = collections.defaultdict(set)
    occurrence_positions = collections.defaultdict(list)
    prefix_hashes = collections.Counter()
    prefix_shapes = collections.Counter()
    examples = {}
    with archive.open("rb") as stream:
        for offset, _container, member, line_no in selected:
            if offset + window > archive.stat().st_size:
                raise ValueError(f"fixed prefix crosses EOF at line {line_no}")
            stream.seek(offset)
            data = stream.read(window)
            if len(data) != window:
                raise OSError(f"short read at {offset:#x}")
            prefix_hashes[hashlib.sha256(data).hexdigest()] += 1
            prefix_shapes[(data[:2].hex(), data[2:4].hex())] += 1
            per_member = collections.defaultdict(list)
            for pos in range(window - 3):
                value = data[pos:pos+4]
                per_member[value].append(pos)
            for value, positions in per_member.items():
                occurrence_members[value].add(line_no)
                occurrence_positions[value].extend((line_no, pos) for pos in positions)
            examples[line_no] = (offset, member, data[:32].hex(" "))
    return selected, occurrence_members, occurrence_positions, prefix_hashes, prefix_shapes, examples


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--window", type=lambda value: int(value, 0), default=0x100)
    ap.add_argument("--min-members", type=int, default=8)
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--show-examples", type=int, default=12)
    args = ap.parse_args(argv)
    if not 0x40 <= args.window <= MAX_WINDOW:
        ap.error("--window must be 0x40..0x100")
    if not 2 <= args.min_members <= 349 or not 1 <= args.top <= 200:
        ap.error("min-members must be 2..349 and top 1..200")
    if not 0 <= args.show_examples <= 32:
        ap.error("show-examples must be 0..32")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    try:
        size = archive.stat().st_size
        rows = load_rows(sidecar, size)
        selected, members, positions, hashes, shapes, examples = scan_prefixes(
            archive, rows, args.window
        )
        ranked = sorted(
            ((value, lines, positions[value]) for value, lines in members.items()
             if len(lines) >= args.min_members),
            key=lambda item: (-len(item[1]), item[0])
        )
        aligned = []
        for value, lines, hits in ranked:
            residues = collections.Counter(pos % 4 for _line, pos in hits)
            common_positions = collections.Counter(pos for _line, pos in hits)
            aligned.append((value, len(lines), len(hits), residues, common_positions))

        print("LA_NOIRE_BIG_NX_GRIDTEXTURES_SEQUENCE_CENSUS_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"GRIDTEXTURES_ROWS\t{len(selected)}")
        print(f"WINDOW_BYTES\t{args.window}")
        print(f"UNIQUE_PREFIX_SHA256\t{len(hashes)}")
        print(f"PREFIX_SHAPES_FIRST4\t{dict(shapes.most_common(16))}")
        print(f"SEQUENCES_MEETING_MIN_MEMBERS\t{len(ranked)}")
        print("REPEATED_4BYTE_SEQUENCES")
        for value, count, hit_count, residues, common in aligned[:args.top]:
            print(
                f"SEQ\t{value.hex()}\tmember_count={count}\toccurrences={hit_count}"
                f"\tposition_mod4={dict(sorted(residues.items()))}"
                f"\ttop_positions={common.most_common(8)}"
            )
        print("CONTROL_RARE_SEQUENCES")
        rare = sorted(
            ((len(lines), value, len(positions[value])) for value, lines in members.items()
             if 1 <= len(lines) <= 2),
            key=lambda item: (item[0], -item[2], item[1])
        )[:args.top]
        for count, value, hits in rare:
            print(f"RARE\t{value.hex()}\tmember_count={count}\toccurrences={hits}")
        print("REPRESENTATIVE_MEMBERS")
        for line_no in sorted(examples)[:args.show_examples]:
            offset, member, first = examples[line_no]
            print(f"MEMBER\tline={line_no}\toffset=0x{offset:x}\t{member}")
            print(f"FIRST32\t{first}")
        print("LIMITATION\tAll values are literal byte sequences, not decoded fields.")
        print("LIMITATION\tA common sequence does not imply an offset, pointer, length, or codec.")
        print("LIMITATION\tOnly fixed prefixes were read; no extraction/decompression/writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"CENSUS_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
