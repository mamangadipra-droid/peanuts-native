#!/usr/bin/env python3
"""Read-only fixed-window sampler for distinct BIG.NX member families.

A parent path is inspected only when that exact path also occurs as an indexed
member in the sidecar. This is evidence of an indexed parent candidate, not
proof of physical containment. No member lengths are inferred.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import struct
import sys

ROW = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?:(?P<container>[^:]*?)\s*:\s*)?"
    r"(?P<member>.+?)\s*$"
)
FAMILIES = ("physics", "graphics_pvscell", "gridtextures", "scenecell", "generic_chunk")
MAX_WINDOW = 0x100


def parse_rows(path: pathlib.Path, archive_size: int):
    rows, seen = [], set()
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = ROW.match(line.rstrip("\r\n"))
            if not match:
                raise ValueError(f"unparsed sidecar line {line_no}")
            raw = match.group("offset")
            offset = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
            container = (match.group("container") or "").strip()
            member = match.group("member").strip()
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset outside archive at line {line_no}")
            if offset in seen:
                raise ValueError(f"duplicate offset at line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    if not rows or rows != sorted(rows, key=lambda row: row[0]):
        raise ValueError("sidecar must be non-empty and sorted by unique offset")
    return rows


def category(member: str) -> str:
    name = member.lower()
    if name.endswith(".physics.chunk.nx"):
        return "physics"
    if name.endswith(".graphics.pvscell.chunk.nx"):
        return "graphics_pvscell"
    if name.endswith(".gridtextures.chunk.nx"):
        return "gridtextures"
    if "/scenecell/" in name and name.endswith(".chunk.nx"):
        return "scenecell"
    if name.endswith(".chunk.nx"):
        return "generic_chunk"
    return "other"


def choose(rows, wanted: str):
    candidates = [row for row in rows if category(row[2]) == wanted]
    return candidates[len(candidates) // 2] if candidates else None


def signatures(data: bytes):
    known = (
        b"\x03\xc5\x51\xf1", b"ptM#", b"TAG0", b"SDKV", b"DATA", b"HDAT",
        b"GLSLC", b"BNSH", b"BAHS", b"\x03\x02\x23\x07",
        b"PK\x03\x04", b"\x28\xb5\x2f\xfd", b"\x04\x22\x4d\x18",
    )
    found = {}
    for marker in known:
        positions, start = [], 0
        while True:
            position = data.find(marker, start)
            if position < 0:
                break
            positions.append(position)
            start = position + 1
        if positions:
            try:
                label = marker.decode("ascii")
            except UnicodeDecodeError:
                label = marker.hex()
            found[label] = positions
    return found


def integer_stats(data: bytes, width: int):
    usable = len(data) - len(data) % width
    values = struct.unpack("<" + ("H" if width == 2 else "I") * (usable // width), data[:usable])
    return {
        "count": len(values),
        "unique": len(set(values)),
        "min": min(values) if values else None,
        "max": max(values) if values else None,
        "increasing_steps": sum(b > a for a, b in zip(values, values[1:])),
        "decreasing_steps": sum(b < a for a, b in zip(values, values[1:])),
        "equal_steps": sum(b == a for a, b in zip(values, values[1:])),
    }


def read_window(stream, offset: int, window: int, archive_size: int):
    if offset < 0 or offset > archive_size or window > archive_size - offset:
        raise ValueError(f"fixed window crosses archive EOF at {offset:#x}")
    stream.seek(offset)
    data = stream.read(window)
    if len(data) != window:
        raise OSError(f"short read at {offset:#x}")
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--window", type=lambda value: int(value, 0), default=0x100)
    parser.add_argument("--family", action="append", choices=FAMILIES, default=[])
    args = parser.parse_args(argv)
    if not 0x40 <= args.window <= MAX_WINDOW:
        parser.error("--window must be 0x40..0x100")

    archive, sidecar = args.archive.expanduser(), args.sidecar.expanduser()
    try:
        archive_size = archive.stat().st_size
        rows = parse_rows(sidecar, archive_size)
        by_member = {}
        for row in rows:
            by_member.setdefault(row[2], []).append(row)
        families = args.family or list(FAMILIES)

        print("LA_NOIRE_BIG_NX_DISTINCT_FAMILY_PREFIX_READ_ONLY")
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
                offset, parent_path, member, line_no = row
                data = read_window(stream, offset, args.window, archive_size)
                print(f"SIDECAR_LINE\t{line_no}")
                print(f"OFFSET\t0x{offset:x}")
                print(f"MEMBER\t{member}")
                print(f"PARENT_TEXT\t{parent_path or '(blank)'}")
                print(f"FIRST32\t{data[:32].hex(' ')}")
                print(f"SHA256\t{hashlib.sha256(data).hexdigest()}")
                print(f"SIGNATURES\t{signatures(data)}")
                if family == "gridtextures":
                    print(f"U16_LE_STATS\t{integer_stats(data, 2)}")
                    print(f"U32_LE_STATS\t{integer_stats(data, 4)}")

                parent_rows = by_member.get(parent_path, []) if parent_path else []
                if not parent_rows:
                    print("PARENT_ROW\tNOT_INDEXED_AS_MEMBER")
                else:
                    # Report every exact path match; do not assume the first
                    # same-named row proves uniqueness or containment.
                    print(f"PARENT_ROW_MATCHES\t{len(parent_rows)}")
                    for parent_offset, _, parent_member, parent_line in parent_rows:
                        parent_data = read_window(stream, parent_offset, args.window, archive_size)
                        print(f"PARENT_SAMPLE\tline={parent_line}\toffset=0x{parent_offset:x}")
                        print(f"PARENT_MEMBER\t{parent_member}")
                        print(f"PARENT_FIRST32\t{parent_data[:32].hex(' ')}")
                        print(f"PARENT_SHA256\t{hashlib.sha256(parent_data).hexdigest()}")
                        print(f"PARENT_SIGNATURES\t{signatures(parent_data)}")

                print("WINDOW_HEX")
                for position in range(0, len(data), 16):
                    print(f"  +0x{position:04x}\t{data[position:position+16].hex(' ')}")

        print("\nLIMITATION\tFixed prefix only; no length, extent, codec, or payload schema inferred.")
        print("LIMITATION\tParent text is metadata; an indexed parent candidate does not prove physical nesting.")
        print("LIMITATION\tNo extraction, decompression, or writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"SAMPLE_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
