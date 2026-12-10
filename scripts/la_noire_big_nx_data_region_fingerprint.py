#!/usr/bin/env python3
"""Bounded, read-only fingerprinting of bytes after TRM v1 headers.

This tool does not decode, decompress, or extract member payloads. It reads a
small explicitly capped window after the 0x18-byte TRM header for each member,
then reports byte statistics, entropy, aligned word samples, and known markers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import struct
from collections import Counter
from dataclasses import asdict, dataclass

HEADER_SIZE = 0x18
DEFAULT_WINDOW = 128
MAX_WINDOW = 512
MAX_MEMBERS = 16
MAX_TOTAL_READ = 4096
KNOWN = (b"trM#", b"sges", b"ptM#", b"ATB", b"SGES")


class FingerprintError(ValueError):
    """Invalid input or bounded read violation."""


@dataclass(frozen=True)
class MemberSpec:
    label: str
    offset: int
    packed_size: int


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fingerprint(data: bytes, *, absolute_offset: int) -> dict:
    counts = Counter(data)
    length = len(data)
    entropy = 0.0
    if length:
        entropy = -sum((n / length) * math.log2(n / length) for n in counts.values())
    markers = []
    for marker in KNOWN:
        start = 0
        while True:
            found = data.find(marker, start)
            if found < 0:
                break
            markers.append({"marker": marker.decode("ascii"), "offset": found})
            start = found + 1
    words = []
    usable = length - (length % 4)
    for pos in range(0, min(usable, 64), 4):
        words.append({
            "relative_offset": pos,
            "u32_le": struct.unpack_from("<I", data, pos)[0],
        })
    return {
        "absolute_offset": absolute_offset,
        "bytes_read": length,
        "sha256": hashlib.sha256(data).hexdigest(),
        "hex": data.hex(),
        "byte_entropy_bits": round(entropy, 5),
        "unique_byte_values": len(counts),
        "zero_byte_count": counts.get(0, 0),
        "most_common_bytes": [
            {"byte": f"{value:02x}", "count": count}
            for value, count in counts.most_common(8)
        ],
        "markers": sorted(markers, key=lambda item: (item["offset"], item["marker"])),
        "u32_le_first_16": words,
    }


def inspect_regions(
    archive: pathlib.Path,
    members: list[MemberSpec],
    *,
    window_bytes: int = DEFAULT_WINDOW,
    total_read_cap: int = MAX_TOTAL_READ,
) -> dict:
    if not archive.is_file():
        raise FingerprintError(f"archive not found: {archive}")
    if not 1 <= len(members) <= MAX_MEMBERS:
        raise FingerprintError(f"member count must be 1..{MAX_MEMBERS}")
    if not 1 <= window_bytes <= MAX_WINDOW:
        raise FingerprintError(f"window bytes must be 1..{MAX_WINDOW}")
    if total_read_cap < window_bytes:
        raise FingerprintError("total read cap must permit at least one full window")
    if total_read_cap > MAX_TOTAL_READ:
        raise FingerprintError(f"total read cap exceeds hard cap {MAX_TOTAL_READ}")
    archive_size = archive.stat().st_size
    total = 0
    results = []
    seen = set()
    with archive.open("rb") as stream:
        for spec in members:
            if not spec.label or spec.label in seen:
                raise FingerprintError("member labels must be nonempty and unique")
            seen.add(spec.label)
            if spec.offset < 0 or spec.packed_size < HEADER_SIZE:
                raise FingerprintError(f"{spec.label}: invalid member boundary")
            if spec.offset > archive_size or spec.packed_size > archive_size - spec.offset:
                raise FingerprintError(f"{spec.label}: member extent outside archive")
            available = spec.packed_size - HEADER_SIZE
            read_size = min(window_bytes, available)
            if read_size <= 0:
                raise FingerprintError(f"{spec.label}: no post-header bytes available")
            if total + read_size > total_read_cap:
                raise FingerprintError("requested samples exceed total read cap")
            stream.seek(spec.offset)
            header = stream.read(HEADER_SIZE)
            if len(header) != HEADER_SIZE or header[:4] != b"trM#" or struct.unpack_from("<I", header, 4)[0] != 1:
                raise FingerprintError(f"{spec.label}: not a complete trM# v1 header")
            stream.seek(spec.offset + HEADER_SIZE)
            payload_window = stream.read(read_size)
            if len(payload_window) != read_size:
                raise FingerprintError(f"{spec.label}: short post-header read")
            total += read_size
            results.append({
                "label": spec.label,
                "member_offset": spec.offset,
                "packed_size": spec.packed_size,
                "post_header_offset": HEADER_SIZE,
                "fingerprint": fingerprint(payload_window, absolute_offset=spec.offset + HEADER_SIZE),
            })
    return {
        "mode": "READ_ONLY_TRM_POST_HEADER_FINGERPRINT_NO_DECOMPRESSION_NO_EXTRACTION",
        "archive_size": archive_size,
        "archive_sha256": sha256_file(archive),
        "header_size": HEADER_SIZE,
        "window_bytes_requested": window_bytes,
        "total_bytes_read": total,
        "total_read_cap": total_read_cap,
        "member_count": len(results),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument(
        "--member", action="append", nargs=3, metavar=("LABEL", "OFFSET", "PACKED_SIZE"),
        required=True, help="repeat for each member; integers accept decimal or 0x-prefixed hex",
    )
    parser.add_argument("--window-bytes", type=int, default=DEFAULT_WINDOW)
    parser.add_argument("--total-read-cap", type=int, default=MAX_TOTAL_READ)
    parser.add_argument("--json", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        specs = [
            MemberSpec(label, int(offset, 0), int(size, 0))
            for label, offset, size in args.member
        ]
        report = inspect_regions(
            args.archive.expanduser(), specs,
            window_bytes=args.window_bytes, total_read_cap=args.total_read_cap,
        )
        out = args.json.expanduser()
        if out.exists():
            raise FingerprintError(f"refusing to overwrite existing report: {out}")
        rendered = json.dumps(report, indent=2, sort_keys=True)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rendered + "\n", encoding="utf-8")
    except (OSError, UnicodeError, ValueError, FingerprintError) as exc:
        print(f"FINGERPRINT_REJECTED\t{exc}")
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    print(f"REPORT_WRITTEN\t{out}")
    print("DONE_POST_HEADER_FINGERPRINT_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
