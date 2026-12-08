#!/usr/bin/env python3
"""Read-only field/anchor correlation probe for RefTextures sges records.

This tool does not extract, decompress, or modify the archive. It compares
little-endian 32-bit words in the first 32 bytes at selected text-index offsets
against nearby index offsets, adjacent-offset deltas, the archive size, and
the candidate word's absolute/record-relative interpretations.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import struct
import sys

ROW = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?P<container>[^:]+?)\s*:\s*(?P<member>.+?)\s*$"
)
SAMPLES = (0, 110592, 112496, 516016, 638976, 667616, 404695744)
SGES = b"sges"


def load_offsets(index: pathlib.Path) -> list[int]:
    offsets: list[int] = []
    with index.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            match = ROW.match(line)
            if not match:
                if line.strip():
                    raise ValueError(f"unparsed nonempty index row at line {line_no}")
                continue
            raw = match.group("offset")
            offsets.append(int(raw, 16) if raw.lower().startswith("0x") else int(raw))
    if not offsets:
        raise ValueError("no parsed index offsets")
    if offsets != sorted(offsets):
        raise ValueError("index offsets are not nondecreasing")
    if len(set(offsets)) != len(offsets):
        raise ValueError("duplicate index offsets")
    return offsets


def inspect_records(archive: pathlib.Path, index: pathlib.Path, selected_offsets: list[int], words_to_show: int = 8) -> int:
    if not 4 <= words_to_show <= 8:
        raise ValueError("words_to_show must be between 4 and 8")
    offsets = load_offsets(index)
    size = archive.stat().st_size
    position = {value: i for i, value in enumerate(offsets)}
    print("L.A. NOIRE SGES FIELD/ANCHOR PROBE — READ ONLY")
    print(f"ARCHIVE_BYTES\t{size}")
    print(f"INDEX_ROWS\t{len(offsets)}")
    print(f"INDEX_UNIQUE\t{len(position)}")
    print("INDEX_MONOTONIC\tTrue")

    with archive.open("rb") as stream:
        for off in selected_offsets:
            print(f"\nRECORD\t{off}\t0x{off:x}")
            if off < 0 or off + 4 > size:
                print("OUT_OF_RANGE")
                continue
            i = position.get(off)
            if i is None:
                print("NOT_AN_INDEX_OFFSET")
                continue
            next_off = offsets[i + 1] if i + 1 < len(offsets) else size
            prev_off = offsets[i - 1] if i > 0 else None
            stream.seek(off)
            raw = stream.read(min(32, size - off))
            if len(raw) < 32:
                print(f"SHORT_HEADER\tbytes={len(raw)}")
                continue
            words = struct.unpack("<8I", raw)
            magic = raw[:4]
            print(f"MAGIC\t{magic!r}\tSGES={magic == SGES}")
            print(f"VERSION_U16\t{struct.unpack_from('<H', raw, 4)[0]}")
            print(f"FIELD_U16\t{struct.unpack_from('<H', raw, 6)[0]}")
            print("U32\t" + " ".join(f"{x:08x}" for x in words))
            print(f"PREV_OFFSET\t{prev_off}")
            print(f"NEXT_OFFSET\t{next_off}")
            print(f"NEXT_DELTA\t{next_off - off}")
            print(f"NEXT_DELTA_HEX\t0x{next_off - off:x}")
            for j, value in enumerate(words[3:], 3):
                labels = []
                if value == off:
                    labels.append("CURRENT_ABSOLUTE")
                if value == next_off:
                    labels.append("NEXT_ABSOLUTE")
                if value == size:
                    labels.append("FILE_SIZE")
                if value == next_off - off:
                    labels.append("NEXT_DELTA")
                if off + value == next_off:
                    labels.append("RECORD_RELATIVE_NEXT")
                if off + value == size:
                    labels.append("RECORD_RELATIVE_EOF")
                in_file = 0 <= value < size
                print(
                    f"WORD_{j}_CANDIDATE\t0x{value:08x}"
                    f"\tIN_FILE={in_file}"
                    f"\tMATCH={','.join(labels) if labels else '-'}"
                )
            if next_off > off and next_off < size:
                stream.seek(next_off)
                marker = stream.read(4)
                print(f"NEXT_OFFSET_MAGIC\t{marker!r}\tSGES={marker == SGES}")
            elif next_off == size:
                print("NEXT_OFFSET_MAGIC\tEOF")
            else:
                print("NEXT_OFFSET_MAGIC\tINVALID_NEXT_OFFSET")

    print("\nLIMITATION\tThis is a correlation probe, not a format parser.")
    print("LIMITATION\tNo field semantics, record boundaries, codec, or payload type are inferred.")
    print("LIMITATION\tNo archive bytes are written or extracted.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--index", type=pathlib.Path)
    parser.add_argument("--offsets", type=lambda x: int(x, 0), nargs="*", default=list(SAMPLES))
    parser.add_argument("--words", type=int, default=8)
    args = parser.parse_args()
    archive = args.archive.expanduser().resolve()
    if not archive.is_file():
        parser.error(f"archive not found: {archive}")
    index = args.index or archive.with_name(archive.name + ".offsets.txt")
    try:
        return inspect_records(archive, index, args.offsets, args.words)
    except (OSError, ValueError) as exc:
        print(f"INDEX_ERROR\t{exc}", file=sys.stderr)
        return 2


def main_for_test(archive: pathlib.Path, index: pathlib.Path, offsets: list[int]) -> int:
    return inspect_records(archive, index, offsets)


if __name__ == "__main__":
    raise SystemExit(main())
