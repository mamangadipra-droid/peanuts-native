#!/usr/bin/env python3
"""Read-only, bounded survey of selected BIG.NX indexed member headers.

This script reads the sidecar for classification and sampling, then reads at
most --header-size bytes from each chosen archive offset. It never infers
member length from a neighboring index row or candidate field, and it never
extracts/decompresses or writes archive bytes.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import pathlib
import re
import sys

ROW = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?:(?P<container>[^:]*?)\s*:\s*)?"
    r"(?P<member>.+?)\s*$"
)
DEFAULT_SUFFIXES = (
    ".graphics.pvscell.chunk.nx",
    ".physics.chunk.nx",
    ".chunk.nx",
)
MAX_HEADER = 0x1000
MAX_SAMPLES_PER_CLASS = 8


class SurveyError(ValueError):
    pass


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
                raise SurveyError(f"offset outside archive at sidecar line {line_no}: {offset}")
            if offset in seen:
                raise SurveyError(f"duplicate offset {offset:#x} at sidecar line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    if unparsed:
        raise SurveyError(
            f"{len(unparsed)} non-empty sidecar lines did not parse; "
            f"first lines: {unparsed[:12]}"
        )
    if not rows:
        raise SurveyError("sidecar contains no parsed rows")
    if rows != sorted(rows, key=lambda row: row[0]):
        raise SurveyError("sidecar offsets are not in ascending order")
    return rows


def classify(member: str) -> str:
    name = member.lower()
    if name.endswith(".graphics.pvscell.chunk.nx"):
        return "graphics_pvscell"
    if name.endswith(".physics.chunk.nx"):
        return "physics"
    if name.endswith(".env.chunk.nx"):
        return "env"
    if name.endswith(".chunkpack.nx"):
        return "chunkpack"
    if name.endswith(".chunk.nx"):
        return "generic_chunk"
    return "other"


def deterministic_sample(rows, category: str, count: int):
    candidates = [row for row in rows if classify(row[2]) == category]
    if not candidates or count <= 0:
        return []
    if count >= len(candidates):
        return candidates
    if count == 1:
        return [candidates[len(candidates) // 2]]
    last = len(candidates) - 1
    denominator = count - 1
    indexes = [(i * last + denominator // 2) // denominator for i in range(count)]
    return [candidates[index] for index in indexes]


def signature_positions(data: bytes):
    signatures = (
        b"\x03\xc5\x51\xf1",
        b"TAG0", b"SDKV", b"DATA", b"WDAT", b"XDAT", b"HDAT",
        b"ptM#", b"GLSLC", b"BNSH", b"BAHS",
        b"\x03\x02\x23\x07",
        b"PK\x03\x04", b"\x28\xb5\x2f\xfd", b"\x04\x22\x4d\x18",
    )
    found = {}
    for sig in signatures:
        locations = []
        pos = 0
        while True:
            pos = data.find(sig, pos)
            if pos < 0:
                break
            locations.append(pos)
            pos += 1
        if locations:
            try:
                label = sig.decode("ascii")
            except UnicodeDecodeError:
                label = sig.hex()
            found[label] = locations
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--header-size", type=lambda x: int(x, 0), default=0x100)
    parser.add_argument("--samples", type=int, default=4,
                        help="deterministic samples per class (maximum 8)")
    parser.add_argument("--category", action="append",
                        choices=("generic_chunk", "graphics_pvscell", "physics", "env", "chunkpack"),
                        default=[],
                        help="restrict output categories (repeatable)")
    args = parser.parse_args(argv)

    if not 0x40 <= args.header_size <= MAX_HEADER:
        parser.error("--header-size must be 0x40..0x1000")
    if not 1 <= args.samples <= MAX_SAMPLES_PER_CLASS:
        parser.error("--samples must be 1..8")

    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    try:
        archive_size = archive.stat().st_size
        rows = parse_rows(sidecar, archive_size)
        categories = args.category or [
            "generic_chunk", "graphics_pvscell", "physics", "env", "chunkpack"
        ]
        counts = collections.Counter(classify(row[2]) for row in rows)

        print("LA_NOIRE_BIG_NX_CLASS_HEADER_SURVEY_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{archive_size}")
        print(f"SIDECAR_BYTES\t{sidecar.stat().st_size}")
        print(f"SIDECAR_PARSED_ROWS\t{len(rows)}")
        print("SIDECAR_CATEGORY_COUNTS")
        for category in sorted(counts):
            print(f"  {category}\t{counts[category]}")
        print("DIRECT_SUFFIX_NOTE\tCategory counts describe literal indexed path suffixes only; they do not identify nested paths.")
        print(f"HEADER_READ_SIZE\t{args.header_size}")
        print("SAMPLES")

        selected_total = 0
        with archive.open("rb") as stream:
            for category in categories:
                selected = deterministic_sample(rows, category, args.samples)
                print(f"\nCATEGORY\t{category}\tAVAILABLE={counts.get(category, 0)}\tSELECTED={len(selected)}")
                for offset, container, member, line_no in selected:
                    if offset + args.header_size > archive_size:
                        print(f"SAMPLE\t0x{offset:x}\tEOF_BOUNDS_REJECTED")
                        continue
                    stream.seek(offset)
                    data = stream.read(args.header_size)
                    if len(data) != args.header_size:
                        raise OSError(f"short read at {offset:#x}")
                    positions = signature_positions(data)
                    print(f"SAMPLE\t0x{offset:x}")
                    print(f"  SIDECAR_LINE\t{line_no}")
                    print(f"  CONTAINER\t{container or '(none)'}")
                    print(f"  MEMBER\t{member}")
                    print(f"  FIRST16\t{data[:16].hex()}")
                    print(f"  SHA256\t{hashlib.sha256(data).hexdigest()}")
                    print(f"  SIGNATURES\t{positions}")
                    print(f"  RAW_HEX\t{data.hex()}")
                    selected_total += 1
        print(f"\nSAMPLES_READ\t{selected_total}")
        print("LIMITATION\tOnly fixed header windows were read; no size-derived reads.")
        print("LIMITATION\tNo member boundaries, lengths, container schema, or codec inferred.")
        print("LIMITATION\tNo extraction, decompression, or writes performed.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, SurveyError) as exc:
        print(f"SURVEY_ERROR\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
