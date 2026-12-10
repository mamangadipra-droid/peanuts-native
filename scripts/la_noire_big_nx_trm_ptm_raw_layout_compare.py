#!/usr/bin/env python3
"""Read-only raw TRM/PTM layout comparison for preserved BIG.NX member samples.

Reports bytes and explicitly located little-endian fields only. It does not
resolve or follow pointers, infer codecs, decompress, extract, or modify input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct

TRM_HEADER_SIZE = 0x18
PTM_HEADER_SIZE = 0x0C
DEFAULT_MAX_FILES = 8
DEFAULT_MAX_FILE = 2 * 1024 * 1024
DEFAULT_MAX_TOTAL = 4 * 1024 * 1024
DEFAULT_CONTEXT = 16
MAX_CONTEXT = 64
TAGS = (b"ptM#", b"TAG0", b"SDKV", b"DATA")


class LayoutError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def occurrences(data: bytes, marker: bytes) -> list[int]:
    found = []
    cursor = 0
    while True:
        offset = data.find(marker, cursor)
        if offset < 0:
            return found
        found.append(offset)
        cursor = offset + 1


def inspect_sample(path: pathlib.Path, *, context_bytes: int) -> dict:
    data = path.read_bytes()
    if len(data) < TRM_HEADER_SIZE:
        raise LayoutError(f"{path.name}: shorter than TRM header")
    if data[:4] != b"trM#":
        raise LayoutError(f"{path.name}: missing trM# at offset 0")
    version, size1, size2, padding, count = struct.unpack_from("<IIIII", data, 4)
    if version != 1:
        raise LayoutError(f"{path.name}: unsupported TRM version {version}")
    table_end = TRM_HEADER_SIZE + count * 12
    if table_end > len(data):
        raise LayoutError(f"{path.name}: declared TRM record table exceeds sample")
    records = []
    for index in range(count):
        offset = TRM_HEADER_SIZE + index * 12
        name_hash, size, stored_offset = struct.unpack_from("<III", data, offset)
        records.append({
            "index": index,
            "record_offset": offset,
            "raw_hex": data[offset:offset + 12].hex(),
            "name_hash_u32_le": name_hash,
            "size_u32_le": size,
            "stored_offset_u32_le": stored_offset,
        })

    markers = []
    for marker in TAGS:
        for offset in occurrences(data, marker):
            left = max(0, offset - context_bytes)
            right = min(len(data), offset + len(marker) + context_bytes)
            markers.append({
                "marker": marker.decode("ascii"),
                "offset": offset,
                "context_start": left,
                "context_end": right,
                "context_hex": data[left:right].hex(),
            })
    ptm_headers = []
    for offset in occurrences(data, b"ptM#"):
        available = len(data) - offset
        record = {"offset": offset, "available_bytes": available}
        if available >= PTM_HEADER_SIZE:
            ptm_version, main_offset = struct.unpack_from("<II", data, offset + 4)
            record.update({
                "header_complete": True,
                "version_u32_le": ptm_version,
                "main_offset_u32_le": main_offset,
                "header_hex": data[offset:offset + PTM_HEADER_SIZE].hex(),
                "main_offset_within_sample": main_offset <= available,
            })
        else:
            record.update({
                "header_complete": False,
                "header_hex": data[offset:].hex(),
            })
        ptm_headers.append(record)

    return {
        "file": path.name,
        "file_bytes": len(data),
        "file_sha256": sha256(data),
        "trm_header": {
            "magic": "trM#",
            "version": version,
            "size1_u32_le": size1,
            "size2_u32_le": size2,
            "padding_u32_le": padding,
            "entry_count_u32_le": count,
            "header_raw_hex": data[:TRM_HEADER_SIZE].hex(),
            "table_start": TRM_HEADER_SIZE,
            "table_end": table_end,
            "entry_record_size": 12,
        },
        "trm_entries_raw": records,
        "ptm_candidate_headers": ptm_headers,
        "tag_occurrences": sorted(markers, key=lambda item: (item["offset"], item["marker"])),
    }


def compare(paths: list[pathlib.Path], *, context_bytes: int,
            max_files: int, max_file_bytes: int, max_total_bytes: int) -> dict:
    if not paths or len(paths) > max_files:
        raise LayoutError(f"sample count must be 1..{max_files}")
    if not 0 <= context_bytes <= MAX_CONTEXT:
        raise LayoutError(f"context bytes must be 0..{MAX_CONTEXT}")
    seen = set()
    total = 0
    results = []
    for path in paths:
        resolved = path.expanduser()
        if not resolved.is_file():
            raise LayoutError(f"sample not found: {resolved}")
        key = str(resolved.resolve())
        if key in seen:
            raise LayoutError(f"duplicate sample path: {key}")
        seen.add(key)
        size = resolved.stat().st_size
        if size > max_file_bytes:
            raise LayoutError(f"{resolved.name}: file exceeds cap {max_file_bytes}")
        if total + size > max_total_bytes:
            raise LayoutError("aggregate sample bytes exceed configured cap")
        total += size
        results.append(inspect_sample(resolved, context_bytes=context_bytes))
    return {
        "mode": "READ_ONLY_TRM_PTM_RAW_LAYOUT_COMPARISON_NO_POINTER_FOLLOWING_NO_DECOMPRESSION_NO_EXTRACTION",
        "sample_count": len(results),
        "total_sample_bytes": total,
        "max_file_bytes": max_file_bytes,
        "max_total_bytes": max_total_bytes,
        "context_bytes": context_bytes,
        "samples": results,
        "interpretation_limit": (
            "TRM records and PTM header-like bytes are reported as raw fields only. "
            "No offset is resolved or followed; no codec, resource extent, or payload meaning is inferred."
        ),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", nargs="+", type=pathlib.Path)
    parser.add_argument("--context-bytes", type=int, default=DEFAULT_CONTEXT)
    parser.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES)
    parser.add_argument("--max-file-bytes", type=int, default=DEFAULT_MAX_FILE)
    parser.add_argument("--max-total-bytes", type=int, default=DEFAULT_MAX_TOTAL)
    parser.add_argument("--json", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = compare(
            args.samples,
            context_bytes=args.context_bytes,
            max_files=args.max_files,
            max_file_bytes=args.max_file_bytes,
            max_total_bytes=args.max_total_bytes,
        )
        out = args.json.expanduser()
        if out.exists():
            raise LayoutError(f"refusing to overwrite existing report: {out}")
        out.parent.mkdir(parents=True, exist_ok=True)
        rendered = json.dumps(report, indent=2, sort_keys=True)
        out.write_text(rendered + "\n", encoding="utf-8")
    except (OSError, ValueError, LayoutError) as exc:
        print(f"LAYOUT_COMPARE_REJECTED\t{exc}")
        return 2
    print(f"SAMPLES\t{report['sample_count']}")
    print(f"TOTAL_BYTES\t{report['total_sample_bytes']}")
    print(f"REPORT_WRITTEN\t{out}")
    print("DONE_READ_ONLY_RAW_LAYOUT_COMPARISON")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
