#!/usr/bin/env python3
"""Read-only aligned-word field census in selected BIG.NX tail windows.

Scans only 4-byte-aligned LE u32 values inside a bounded tail region (default
0x11A50). It checks exact and 16-byte-scaled correspondence with sidecar
offsets, reporting hit positions, target uniqueness, member families, and
sidecar line deltas. No record stride is assumed, no target is read/followed,
and no archive bytes are extracted, decompressed, or modified.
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


def load_rows(path: pathlib.Path, archive_size: int):
    rows = []
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is None:
                continue
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset out of bounds at line {line_no}")
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722:
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(set(offsets))}")
    return rows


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


def summarize(hits):
    if not hits:
        return {"count": 0, "unique_targets": 0, "unique_lines": 0,
                "families": {}, "line_deltas": {}}
    ordered = sorted(hits, key=lambda item: item[0])
    lines = [hit[2][3] for hit in ordered]
    return {
        "count": len(hits),
        "unique_targets": len({hit[1] for hit in hits}),
        "unique_lines": len(set(lines)),
        "families": dict(sorted(Counter(family(hit[2][2]) for hit in hits).items())),
        "line_deltas": dict(sorted(Counter(b - a for a, b in zip(lines, lines[1:])).items())),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--tail-size", type=lambda value: int(value, 0), default=0x11A50)
    ap.add_argument("--region", choices=("all", "head", "tail"), default="all")
    ap.add_argument("--head-bytes", type=lambda value: int(value, 0), default=0x100)
    ap.add_argument("--tail-context", type=lambda value: int(value, 0), default=0x100)
    ap.add_argument("--show-hits", type=int, default=40)
    args = ap.parse_args()

    archive = args.archive.expanduser()
    size = archive.stat().st_size
    if not 4 <= args.tail_size <= min(size, MAX_TAIL):
        ap.error(f"--tail-size must be 4..0x{min(size, MAX_TAIL):x}")
    if not 4 <= args.head_bytes <= 0x100 or args.head_bytes > args.tail_size:
        ap.error("--head-bytes must be 4..0x100 and <= tail-size")
    if not 4 <= args.tail_context <= 0x100 or args.tail_context > args.tail_size - 4:
        ap.error("--tail-context must be 4..0x100 and <= tail-size-4")
    if not 0 <= args.show_hits <= 500:
        ap.error("--show-hits must be 0..500")

    rows = load_rows(args.sidecar.expanduser(), size)
    targets = {row[0]: row for row in rows}
    tail_start = size - args.tail_size
    ranges = []
    if args.region in ("all", "head"):
        ranges.append(("HEAD", tail_start, args.head_bytes))
    if args.region in ("all", "tail"):
        ranges.append(("PRE_TRAILER", size - 4 - args.tail_context, args.tail_context))

    exact_hits = []
    scaled_hits = []
    position_counts = defaultdict(lambda: {"absolute": 0, "units16": 0})
    with archive.open("rb") as stream:
        print("LA_NOIRE_BIG_NX_TAIL_U32_FIELD_CENSUS_READ_ONLY")
        print(f"ARCHIVE_BYTES {size}")
        print(f"SIDECAR_ROWS {len(rows)}")
        print(f"TAIL_START 0x{tail_start:x} TAIL_SIZE 0x{args.tail_size:x}")
        for label, start, length in ranges:
            stream.seek(start)
            data = stream.read(length)
            if len(data) != length:
                raise OSError(f"short read for {label}")
            print(f"REGION {label} START=0x{start:x} BYTES={length}")
            for pos in range(0, length - 3, 4):
                value = struct.unpack_from("<I", data, pos)[0]
                if value == 0:
                    continue
                absolute_row = targets.get(value)
                if absolute_row is not None:
                    hit = (start + pos, value, absolute_row, label, pos)
                    exact_hits.append(hit)
                    position_counts[(label, pos)]["absolute"] += 1
                scaled = value * 16
                scaled_row = targets.get(scaled)
                if scaled_row is not None:
                    hit = (start + pos, scaled, scaled_row, label, pos)
                    scaled_hits.append(hit)
                    position_counts[(label, pos)]["units16"] += 1

    for label, hits in (("ABSOLUTE", exact_hits), ("UNITS16", scaled_hits)):
        print(f"SUMMARY {label} {summarize(hits)}")
        for absolute, target, row, region, pos in hits[:args.show_hits]:
            _off, _container, member, line_no = row
            print(f"HIT {label} region={region} absolute=0x{absolute:x} local=+0x{pos:x} "
                  f"target=0x{target:x} sidecar_line={line_no} family={family(member)} member={member}")
        if len(hits) > args.show_hits:
            print(f"HITS_TRUNCATED {len(hits) - args.show_hits}")

    print("POSITION_COUNTS")
    for (label, pos), counts in sorted(position_counts.items()):
        print(f"  region={label} local=+0x{pos:x} absolute={counts['absolute']} units16={counts['units16']}")
    print("LIMITATION aligned u32 scan only; no stride, schema, extent, or codec inferred")
    print("LIMITATION candidate target bytes are not read; no extraction, decompression, or writes")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
