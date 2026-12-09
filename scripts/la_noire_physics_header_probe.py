#!/usr/bin/env python3
"""Read-only correlation probe for the observed L.A. Noire physics chunk header.

The current evidence is empirical: selected physics members begin with
03 C5 51 F1, a candidate u32 at +4, and visible TAG0 / SDKV20150100 /
WDATA|DATA|XDATA|HDATA markers. This probe reports relative positions and
candidate lengths without assigning field semantics or decoding payloads.

It verifies each requested offset against the supplied sidecar, ensures every
read remains within the archive, hashes only the bounded header window, and
never writes to the archive or sidecar.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import struct
import sys
from typing import NamedTuple

ROW = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?P<container>[^:]*?)\s*:\s*(?P<member>.+?)\s*$"
)
MAGIC = bytes.fromhex("03 c5 51 f1")
KNOWN_MARKERS = (b"TAG0", b"SDKV20150100", b"WDATA", b"DATA", b"XDATA", b"HDATA")
SECTION_SIGNATURES = (
    b"TAG0", b"SDKV", b"DATA", b"TYPE", b"INDX", b"ITEM", b"PTCH",
    b"TCRF", b"TPTR", b"TSTR", b"TNAM", b"TNA1", b"TBOD", b"FSTR",
)


class SectionCandidate(NamedTuple):
    signature: bytes
    start: int
    size_word: int
    flags: int
    size: int
    end: int



class ProbeError(ValueError):
    pass


def parse_index(path: pathlib.Path, archive_size: int):
    rows = {}
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = ROW.match(line.rstrip("\n"))
            if not match:
                # Accept the no-outer-container variant too.
                simple = re.match(
                    r"^\s*(0x[0-9a-fA-F]+|[0-9]+)\s*:\s*:\s*(.+?)\s*$",
                    line.rstrip("\n"),
                )
                if not simple:
                    raise ProbeError(f"unparsed nonempty sidecar line {line_no}")
                raw = simple.group(1)
                off = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
                member = simple.group(2)
            else:
                raw = match.group("offset")
                off = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
                member = match.group("member")
            if not 0 <= off < archive_size:
                raise ProbeError(f"sidecar offset out of bounds at line {line_no}: {off}")
            if off in rows:
                raise ProbeError(f"duplicate sidecar offset at line {line_no}: {off}")
            rows[off] = (member.strip(), line_no)
    if not rows:
        raise ProbeError("sidecar contains no valid rows")
    return rows


def find_all(data: bytes, needle: bytes):
    out = []
    at = 0
    while True:
        at = data.find(needle, at)
        if at < 0:
            return out
        out.append(at)
        at += 1


def find_section_candidates(data: bytes) -> list[SectionCandidate]:
    """Find known section signatures and decode the preceding big-endian size word.

    This reports candidates only. Candidate ends are relative to the bounded
    read window, not proven member boundaries. A signature and size word do not
    establish a complete section or resource schema.
    """
    candidates = []
    for signature in SECTION_SIGNATURES:
        for signature_offset in find_all(data, signature):
            start = signature_offset - 4
            if start < 0:
                continue
            size_word = struct.unpack_from(">I", data, start)[0]
            section_size = size_word & 0x3FFFFFFF
            candidates.append(SectionCandidate(
                signature=signature,
                start=start,
                size_word=size_word,
                flags=size_word & 0xC0000000,
                size=section_size,
                end=start + section_size,
            ))
    return sorted(candidates, key=lambda item: (item.start, item.signature))


def select_physics_offsets(rows: dict[int, tuple[str, int]], count: int) -> list[int]:
    """Select a deterministic, evenly spaced sample of physics members."""
    if count <= 0:
        raise ProbeError("physics sample count must be positive")
    offsets = [
        off for off, (member, _line_no) in sorted(rows.items())
        if member.lower().endswith(".physics.chunk.nx")
    ]
    if not offsets:
        raise ProbeError("sidecar contains no .physics.chunk.nx members")
    if count >= len(offsets):
        return offsets
    if count == 1:
        return [offsets[len(offsets) // 2]]
    last = len(offsets) - 1
    denominator = count - 1
    indexes = [(i * last + denominator // 2) // denominator for i in range(count)]
    return [offsets[index] for index in indexes]


def next_indexed_offset(rows: dict[int, tuple[str, int]], offset: int) -> int | None:
    """Return the next indexed archive offset after offset, if any."""
    candidates = [candidate for candidate in rows if candidate > offset]
    return min(candidates) if candidates else None


def inspect(archive: pathlib.Path, sidecar: pathlib.Path, offsets: list[int], header_size: int):
    size = archive.stat().st_size
    rows = parse_index(sidecar, size)
    print("LA_NOIRE_PHYSICS_HEADER_PROBE_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"SIDECAR_UNIQUE_ROWS\t{len(rows)}")
    print(f"HEADER_READ_SIZE\t{header_size}")

    with archive.open("rb") as stream:
        for off in offsets:
            print(f"\nSAMPLE\t0x{off:x}")
            if off < 0 or off >= size:
                print("OFFSET_OUT_OF_ARCHIVE\tYES")
                continue
            item = rows.get(off)
            if item is None:
                print("SIDECAR_MATCH\tNO")
                continue
            member, line_no = item
            print(f"SIDECAR_MATCH\tYES")
            print(f"SIDECAR_LINE\t{line_no}")
            print(f"MEMBER\t{member}")
            if not member.lower().endswith(".physics.chunk.nx"):
                print("MEMBER_CLASS\tNOT_PHYSICS_SUFFIX")
            if off + header_size > size:
                print("HEADER\tTRUNCATED_AT_EOF")
                continue
            stream.seek(off)
            data = stream.read(header_size)
            if len(data) != header_size:
                raise OSError(f"short read at 0x{off:x}")
            print(f"HEADER_SHA256\t{hashlib.sha256(data).hexdigest()}")
            print(f"FIRST16\t{data[:16].hex()}")
            print(f"MAGIC_03C551F1\t{data[:4] == MAGIC}")
            sections = find_section_candidates(data)
            print("SECTION_CANDIDATES")
            for section in sections:
                print(
                    f"  {section.signature.decode('ascii')} "
                    f"start=0x{section.start:x} size_word_be=0x{section.size_word:08x} "
                    f"flags=0x{section.flags:08x} size=0x{section.size:x} "
                    f"end=0x{section.end:x} within_header={section.end <= len(data)} " +
                    ("size_status=WINDOW_BOUNDED_CANDIDATE" if section.end <= len(data) else "size_status=EXCEEDS_READ_WINDOW_UNVALIDATED")
                )
            tag0 = next((item for item in sections if item.signature == b"TAG0"), None)
            next_offset = next_indexed_offset(rows, off)
            print(
                f"NEXT_INDEXED_OFFSET\t"
                f"{'none' if next_offset is None else hex(next_offset)}"
            )
            if tag0 is not None and len(data) >= 8:
                outer_word = struct.unpack_from("<I", data, 4)[0]
                print(
                    f"ROOT_SIZE_MINUS_U32_LE_REL_0x04"
                    f"\t0x{(tag0.size - outer_word) & 0xFFFFFFFF:08x}"
                )
            if next_offset is not None:
                print(
                    "BOUNDARY_CHECK_LIMITATION\t"
                    "Next sidecar entry may be nested, not a physical section boundary."
                )
            for section in sections:
                if section.end <= len(data):
                    section_end_absolute = off + section.end
                    print(
                        f"SECTION_END_ABS_WINDOW_BOUNDED_{section.signature.decode('ascii')}\t"
                        f"{hex(section_end_absolute)}"
                    )
                else:
                    print(
                        f"SECTION_END_ABS_{section.signature.decode('ascii')}\t"
                        "UNVALIDATED_OUTSIDE_HEADER_WINDOW"
                    )
                if next_offset is not None:
                    delta = section.end - (next_offset - off)
                    print(
                        f"SECTION_TO_NEXT_INDEXED_DELTA_{section.signature.decode('ascii')}\t"
                        f"{delta:+d} COMPARISON_ONLY_NOT_A_MEMBER_BOUNDARY"
                    )
            sdkv = next((item for item in sections if item.signature == b"SDKV"), None)
            if sdkv is not None and sdkv.start + 16 <= len(data):
                version = data[sdkv.start + 8:sdkv.start + 16]
                print(f"SDKV_VERSION_BYTES\t{version!r}")
            fields = []
            for rel in range(4, 0x40, 4):
                if rel + 4 <= len(data):
                    v = struct.unpack_from("<I", data, rel)[0]
                    fields.append((rel, v))
            # Candidate values are not lengths merely because they fit inside
            # this much larger archive. Keep interpretation labels conservative.
            value_at = {rel: value for rel, value in fields}
            candidate = value_at.get(0x04)
            for rel, value in fields:
                labels = []
                if rel == 0x04:
                    labels.append("OBSERVED_HEADER_FIELD_CANDIDATE")
                if rel == 0x10:
                    labels.append("DUPLICATED_SIZE_WORD_CANDIDATE")
                if value == 0x400:
                    labels.append("COMMON_VALUE_0x400")
                if rel == 0x10 and candidate is not None:
                    if value == candidate + 0x10:
                        labels.append("FIELD_PLUS_0x10")
                    elif value == candidate:
                        labels.append("FIELD_EQUALS_PLUS_0x04")
                print(f"U32_REL_0x{rel:02x}\t0x{value:08x}\t{','.join(labels) or '-'}")
            for marker in KNOWN_MARKERS:
                positions = find_all(data, marker)
                print(f"ASCII_SUBSTRING_{marker.decode('ascii')}\t{[hex(x) for x in positions]}")
            secondary_marker = data[0x2C:0x30] if len(data) >= 0x30 else b""
            if secondary_marker in (b"DATA", b"HDAT", b"WDAT", b"XDAT"):
                print(f"SECONDARY_MARKER_AT_REL_0x2c\t{secondary_marker.decode('ascii')}")
            else:
                print(f"SECONDARY_MARKER_AT_REL_0x2c\tUNRECOGNIZED:{secondary_marker.hex()}")
            print("HEADER_HEX")
            for pos in range(0, min(0x80, len(data)), 16):
                chunk = data[pos:pos + 16]
                print(f"  +0x{pos:04x}\t{chunk.hex(' ')}")

    print("\nLIMITATION\tCorrelations only; no field semantics, codec or format is inferred.")
    print("LIMITATION\tNo decompression or extraction is performed.")
    print("DONE_READ_ONLY")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--offset", action="append", type=lambda x: int(x, 0), default=[],
                    help="explicit archive offset (repeatable)")
    ap.add_argument("--sample-physics", type=int, default=0,
                    help="also inspect an evenly spaced sample of N physics members")
    ap.add_argument("--header-size", type=lambda x: int(x, 0), default=0x200)
    ap.add_argument("--require-physics-suffix", action="store_true",
                    help="fail if an explicit offset is not indexed as a .physics.chunk.nx member")
    args = ap.parse_args(argv)
    if args.header_size < 0x80 or args.header_size > 0x10000:
        ap.error("--header-size must be between 0x80 and 0x10000")
    if args.sample_physics < 0:
        ap.error("--sample-physics cannot be negative")
    if not args.offset and args.sample_physics == 0:
        ap.error("provide --offset at least once or use --sample-physics N")
    try:
        archive = args.archive.expanduser()
        sidecar = args.sidecar.expanduser()
        offsets = list(args.offset)
        if args.sample_physics:
            rows = parse_index(sidecar, archive.stat().st_size)
            offsets.extend(select_physics_offsets(rows, args.sample_physics))
        offsets = list(dict.fromkeys(offsets))
        if args.require_physics_suffix:
            invalid = [
                off for off in offsets
                if off not in rows or not rows[off][0].lower().endswith(".physics.chunk.nx")
            ]
            if invalid:
                raise ProbeError(
                    "requested offsets are not indexed physics members: "
                    + ", ".join(hex(off) for off in invalid[:20])
                )
        inspect(archive, sidecar, offsets, args.header_size)
    except (OSError, ProbeError) as exc:
        print(f"PROBE_ERROR\t{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
