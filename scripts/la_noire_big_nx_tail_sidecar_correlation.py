#!/usr/bin/env python3
"""Read-only correlation of selected BIG.NX tail words with sidecar offsets.

Only examines two bounded regions: the first 0x100 bytes of the configured
tail window, and the fixed pre-trailer context. It checks aligned LE u32/u64
values as exact archive offsets or 16-byte units. Hits are correlations only;
no candidate is followed, no schema/record stride is inferred, and no data is
extracted or decompressed.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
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
MAX_CONTEXT = 0x100
MAX_HITS = 32


def load_sidecar(path: pathlib.Path, archive_size: int):
    rows = []
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is None:
                continue
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}")
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(set(offsets)) != 7722:
        raise ValueError(f"unexpected sidecar census rows={len(rows)} unique={len(set(offsets))}")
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


def inspect_region(label: str, start: int, data: bytes, targets: dict[int, tuple]):
    found = []
    counts = Counter()
    for width, fmt in ((4, "<I"), (8, "<Q")):
        usable = len(data) - (len(data) % width)
        for pos in range(0, usable, width):
            value = struct.unpack_from(fmt, data, pos)[0]
            if value == 0:
                continue
            for transform, candidate in (("absolute", value), ("units16", value * 16)):
                row = targets.get(candidate)
                if row is not None:
                    counts[(width, transform)] += 1
                    found.append((pos, width, transform, value, candidate, row))
    print(f"REGION {label} START=0x{start:x} BYTES={len(data)} SHA256={hashlib.sha256(data).hexdigest()}")
    for width, transform in ((4, "absolute"), (4, "units16"), (8, "absolute"), (8, "units16")):
        print(f"  HITS width={width} transform={transform} count={counts[(width, transform)]}")
    by_family = defaultdict(list)
    for hit in found:
        by_family[family(hit[5][2])].append(hit)
    for kind, hits in sorted(by_family.items()):
        print(f"  FAMILY {kind} hits={len(hits)} unique_targets={len({x[4] for x in hits})}")
    for pos, width, transform, value, candidate, row in found[:MAX_HITS]:
        off, container, member, line_no = row
        print(f"  HIT local=+0x{pos:x} word_bytes={width} transform={transform} raw=0x{value:x} target=0x{candidate:x} sidecar_line={line_no} family={family(member)} member={member}")
    if len(found) > MAX_HITS:
        print(f"  HITS_TRUNCATED {len(found)-MAX_HITS}")
    print("  NOTE raw values are tested only against sidecar offsets; no target bytes are read.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", type=pathlib.Path, required=True)
    ap.add_argument("--tail-size", type=lambda x: int(x, 0), default=0x11A50)
    ap.add_argument("--start-window", type=lambda x: int(x, 0), default=0x100)
    ap.add_argument("--trailer-context", type=lambda x: int(x, 0), default=0x80)
    args = ap.parse_args()

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    size = archive.stat().st_size
    if not 4 <= args.tail_size <= min(size, MAX_TAIL):
        ap.error(f"--tail-size must be 4..0x{min(size, MAX_TAIL):x}")
    if not 0x10 <= args.start_window <= MAX_CONTEXT or args.start_window > args.tail_size:
        ap.error("--start-window must be 0x10..0x100 and <= tail-size")
    if not 0x10 <= args.trailer_context <= MAX_CONTEXT:
        ap.error("--trailer-context must be 0x10..0x100")

    rows = load_sidecar(sidecar, size)
    targets = {row[0]: row for row in rows}
    tail_start = size - args.tail_size
    trailer_start = size - 4
    trailer_context_start = max(tail_start, trailer_start - args.trailer_context)

    with archive.open("rb") as stream:
        stream.seek(tail_start)
        start_data = stream.read(args.start_window)
        if len(start_data) != args.start_window:
            raise OSError("short tail-start read")
        stream.seek(trailer_context_start)
        trailer_data = stream.read(trailer_start - trailer_context_start)
        if len(trailer_data) != trailer_start - trailer_context_start:
            raise OSError("short pre-trailer read")
        trailer = stream.read(4)
    if len(trailer) != 4:
        raise OSError("short final trailer read")

    print("LA_NOIRE_BIG_NX_TAIL_SIDECAR_CORRELATION_READ_ONLY")
    print(f"ARCHIVE_BYTES {size}")
    print(f"SIDECAR_ROWS {len(rows)}")
    print(f"TAIL_START 0x{tail_start:x}")
    print(f"TRAILER_U32_LE 0x{struct.unpack('<I', trailer)[0]:x}")
    print(f"TRAILER_BYTES {trailer.hex()}")
    inspect_region("TAIL_BEGIN", tail_start, start_data, targets)
    inspect_region("PRE_TRAILER", trailer_context_start, trailer_data, targets)
    print("LIMITATION no schema, stride, record boundaries, member lengths, or codec inferred")
    print("LIMITATION no candidate target followed; no extraction, decompression, or writes")
    print("DONE_READ_ONLY")


if __name__ == "__main__":
    main()
