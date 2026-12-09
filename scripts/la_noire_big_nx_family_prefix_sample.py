#!/usr/bin/env python3
"""Read-only, fixed-window representative BIG.NX member-family sampler.

Selects one deterministic row for each requested literal member suffix and
prints sidecar metadata plus a fixed-size byte window at that indexed offset.
No member length is inferred. No extraction, decompression, or writes occur.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import sys

ROW = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?:(?P<container>[^:]*?)\s*:\s*)?"
    r"(?P<member>.+?)\s*$"
)
FAMILIES = {
    "graphics_pvscell": ".graphics.pvscell.chunk.nx",
    "physics": ".physics.chunk.nx",
    "generic_chunk": ".chunk.nx",
    "gridtextures": ".gridtextures.chunk.nx",
    "scenecell": "/scenecell/",
}
MAX_WINDOW = 0x100


def parse_rows(path: pathlib.Path, archive_size: int):
    rows = []
    seen = set()
    unparsed = []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = ROW.match(line.rstrip("\r\n"))
            if not match:
                unparsed.append(line_no)
                continue
            raw = match.group("offset")
            offset = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
            container = (match.group("container") or "").strip()
            member = match.group("member").strip()
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset out of archive at line {line_no}: {offset:#x}")
            if offset in seen:
                raise ValueError(f"duplicate offset at line {line_no}: {offset:#x}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    if unparsed:
        raise ValueError(f"unparsed non-empty lines: {unparsed[:12]}")
    if not rows or rows != sorted(rows, key=lambda row: row[0]):
        raise ValueError("empty or non-monotonic sidecar")
    return rows


def matches(family: str, member: str) -> bool:
    name = member.lower()
    suffix = FAMILIES[family]
    if family == "scenecell":
        return suffix in name and name.endswith(".chunk.nx")
    if family == "generic_chunk":
        return name.endswith(suffix) and not (
            name.endswith(".graphics.pvscell.chunk.nx")
            or name.endswith(".physics.chunk.nx")
            or name.endswith(".gridtextures.chunk.nx")
        )
    return name.endswith(suffix)


def choose(rows, family: str):
    candidates = [row for row in rows if matches(family, row[2])]
    if not candidates:
        return None
    # Deterministic middle row, independent of host filesystem state.
    return candidates[len(candidates) // 2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--window", type=lambda value: int(value, 0), default=0x100)
    ap.add_argument("--family", action="append",
                    choices=tuple(FAMILIES), default=[])
    args = ap.parse_args(argv)
    if not 0x40 <= args.window <= MAX_WINDOW:
        ap.error("--window must be 0x40..0x100")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    try:
        archive_size = archive.stat().st_size
        rows = parse_rows(sidecar, archive_size)
        families = args.family or list(FAMILIES)
        print("LA_NOIRE_BIG_NX_REPRESENTATIVE_FAMILY_SAMPLE_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{archive_size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"WINDOW_BYTES\t{args.window}")
        with archive.open("rb") as stream:
            for family in families:
                row = choose(rows, family)
                print(f"\nFAMILY\t{family}")
                if row is None:
                    print("RESULT\tNO_MATCHING_ROW")
                    continue
                offset, container, member, line_no = row
                if offset + args.window > archive_size:
                    print(f"RESULT\tEOF_BOUNDS_REJECTED\t0x{offset:x}")
                    continue
                stream.seek(offset)
                data = stream.read(args.window)
                if len(data) != args.window:
                    raise OSError(f"short read at {offset:#x}")
                print(f"SIDECAR_LINE\t{line_no}")
                print(f"OFFSET\t0x{offset:x}")
                print(f"CONTAINER\t{container or '(blank)'}")
                print(f"MEMBER\t{member}")
                print(f"FIRST32\t{data[:32].hex(' ')}")
                print(f"SHA256\t{hashlib.sha256(data).hexdigest()}")
                print("WINDOW_HEX")
                for pos in range(0, len(data), 16):
                    print(f"  +0x{pos:04x}\t{data[pos:pos+16].hex(' ')}")
        print("\nLIMITATION\tFixed-size prefix only; no member size or boundary inferred.")
        print("LIMITATION\tContainer path is sidecar text; physical parent framing is not proven.")
        print("LIMITATION\tNo extraction, decompression, or writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"SAMPLE_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
