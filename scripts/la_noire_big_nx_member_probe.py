#!/usr/bin/env python3
"""Read-only bounded member probe for selected L.A. Noire BIG.NX samples.

The five sample offsets/spans are fixed research observations. The probe checks
exact sidecar-offset membership, hashes and prints bounded header/tail windows,
and scans at most 1 MiB per sample for selected signatures. It does not infer
container grammar, follow offsets, decompress, extract, or write archive data.
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import sys

SAMPLES = (
    ("physics_1", 0x237C80, 0x28188),
    ("scenecell_1", 0x1359DF0, 0xA1C0),
    ("physics_2", 0x16C7AB0, 0x58550),
    ("physics_3", 0x19EACA0, 0x2D344),
    ("physics_4", 0x1C94B10, 0x32E38),
)
SIGNATURES = (
    ("ptM", b"ptM#"),
    ("GLSLC", bytes.fromhex("91688619")),
    ("BNSH", b"BNSH"),
    ("BAHS", b"BAHS"),
    ("SPIRV", bytes.fromhex("03022307")),
)
MAX_SCAN_BYTES = 1024 * 1024
MAX_WINDOW_BYTES = 256
MAX_HITS = 8


def parse_offset(raw: str) -> int:
    value = raw.strip()
    try:
        return int(value, 0)
    except ValueError:
        return int(value, 10)


def load_sidecar(path: pathlib.Path, archive_size: int):
    rows = {}
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parts = line.rstrip("\r\n").split(":", 2)
            if len(parts) != 3:
                continue
            try:
                offset = parse_offset(parts[0])
            except ValueError:
                continue
            if not 0 <= offset < archive_size:
                raise ValueError(f"sidecar offset outside archive at line {line_no}: {offset:#x}")
            rows[offset] = (parts[2].strip(), line_no)
    return rows


def dump(data: bytes, base: int) -> None:
    for i in range(0, min(len(data), MAX_WINDOW_BYTES // 2), 16):
        chunk = data[i:i + 16]
        hexdump = " ".join(f"{byte:02x}" for byte in chunk)
        printable = "".join(chr(byte) if 32 <= byte < 127 else "." for byte in chunk)
        print(f"{base + i:012x}  {hexdump:<47}  {printable}")


def find_hits(data: bytes, signature: bytes):
    hits = []
    position = 0
    while len(hits) < MAX_HITS:
        position = data.find(signature, position)
        if position < 0:
            break
        hits.append(hex(position))
        position += 1
    return hits


def inspect(archive: pathlib.Path, sidecar: pathlib.Path) -> int:
    archive_size = archive.stat().st_size
    rows = load_sidecar(sidecar, archive_size)
    print("LA_NOIRE_BIG_NX_MEMBER_PROBE_READ_ONLY")
    print(f"ARCHIVE_BYTES\t{archive_size}")
    print(f"SIDECAR_ENTRIES\t{len(rows)}")
    print(f"MAX_SCAN_BYTES_PER_SAMPLE\t{MAX_SCAN_BYTES}")

    with archive.open("rb") as stream:
        for name, offset, span in SAMPLES:
            print(f"\n=== {name} ===")
            print(f"OFFSET=0x{offset:x} SPAN=0x{span:x}")
            if offset not in rows:
                print("SIDECAR_MATCH=NO")
                continue
            member, line_no = rows[offset]
            print(f"SIDECAR_MATCH=YES LINE={line_no}")
            print(f"MEMBER\t{member}")
            if span <= 0 or offset > archive_size or span > archive_size - offset:
                print("BOUNDS=INVALID")
                continue

            stream.seek(offset)
            header = stream.read(min(MAX_WINDOW_BYTES, span))
            if len(header) != min(MAX_WINDOW_BYTES, span):
                raise OSError(f"short header read at {offset:#x}")
            print(f"HEADER_SHA256\t{hashlib.sha256(header).hexdigest()}")
            print("HEADER:")
            dump(header[:128], offset)

            tail_size = min(128, span)
            tail_offset = offset + span - tail_size
            stream.seek(tail_offset)
            tail = stream.read(tail_size)
            if len(tail) != tail_size:
                raise OSError(f"short tail read at {tail_offset:#x}")
            print("TAIL:")
            dump(tail, tail_offset)

            scan_size = min(span, MAX_SCAN_BYTES)
            stream.seek(offset)
            data = stream.read(scan_size)
            if len(data) != scan_size:
                raise OSError(f"short bounded scan read at {offset:#x}")
            print(f"SCANNED_BYTES\t{len(data)}")
            for label, signature in SIGNATURES:
                print(f"{label}_HITS\t{find_hits(data, signature)}")

    print("\nLIMITATION\tA sidecar offset match is not proof of a physical member extent.")
    print("LIMITATION\tSignature hits are raw-byte observations, not decoded shader evidence.")
    print("LIMITATION\tOnly the first 1 MiB per selected sample is scanned.")
    print("LIMITATION\tNo offsets are followed; no decompression, extraction, or source writes.")
    print("DONE_READ_ONLY")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive",
        type=pathlib.Path,
        default=pathlib.Path("~/la-noire-work/populated-bd/extracted/populated.bd.big.nx").expanduser(),
    )
    parser.add_argument(
        "--sidecar",
        type=pathlib.Path,
        default=pathlib.Path("~/la-noire-dump-package/populated.bd.big.nx.offsets.txt").expanduser(),
    )
    args = parser.parse_args(argv)
    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    for path in (archive, sidecar):
        if not path.is_file():
            print(f"FILE_NOT_FOUND\t{path}", file=sys.stderr)
            return 2
    try:
        return inspect(archive, sidecar)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"MEMBER_PROBE_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
