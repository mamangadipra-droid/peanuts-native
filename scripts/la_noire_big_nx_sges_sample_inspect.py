#!/usr/bin/env python3
"""Read-only SGES v7 marker and header inspector for existing raw samples.

No archive input is opened. This utility analyzes only sample files already
created by la_noire_big_nx_payload_sample.py. It does not decompress data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct

MAX_SAMPLE_FILES = 16
MAX_SAMPLE_BYTES = 4096
SGES_MAGIC = b"sges"


def inspect(path: pathlib.Path) -> dict:
    if not path.is_file():
        raise ValueError(f"sample file not found: {path}")
    size = path.stat().st_size
    if size <= 0 or size > MAX_SAMPLE_BYTES:
        raise ValueError(f"sample size outside permitted range 1..{MAX_SAMPLE_BYTES}: {size}")
    data = path.read_bytes()
    result = {
        "file": path.name,
        "size": size,
        "sha256": hashlib.sha256(data).hexdigest(),
        "sges_magic_at_offset_0": data[:4] == SGES_MAGIC,
        "sges_marker_offsets": [
            i for i in range(len(data) - 3)
            if data[i:i + 4] == SGES_MAGIC
        ],
        "prefix_hex": data[:64].hex(),
    }
    if len(data) >= 12 and data[:4] == SGES_MAGIC:
        version, chunk_count = struct.unpack_from("<HH", data, 4)
        object_count = struct.unpack_from("<I", data, 8)[0]
        result.update({
            "candidate_version": version,
            "candidate_chunk_count": chunk_count,
            "candidate_object_count": object_count,
            "header_matches_documented_sges_v7": version == 7,
        })
        if version == 7 and chunk_count <= 256 and object_count <= 1024:
            descriptor_start = 12 + 4 * object_count
            descriptor_end = descriptor_start + 4 * chunk_count
            if descriptor_end <= len(data):
                descriptors = []
                for index in range(chunk_count):
                    offset = descriptor_start + 4 * index
                    short_size, flags, coefficient = struct.unpack_from("<HBB", data, offset)
                    descriptors.append({
                        "index": index,
                        "stored_size_low": short_size,
                        "size_coefficient": coefficient,
                        "candidate_stored_size": short_size + (coefficient << 16),
                        "flags": flags,
                        "documented_flag": flags in (0x00, 0x10, 0x11),
                    })
                result["descriptor_table_fits_sample"] = True
                result["descriptors_preview"] = descriptors[:16]
            else:
                result["descriptor_table_fits_sample"] = False
                result["required_descriptor_end"] = descriptor_end
                result["available_sample_bytes"] = len(data)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample_dir", type=pathlib.Path)
    parser.add_argument("--max-files", type=int, default=MAX_SAMPLE_FILES)
    args = parser.parse_args()
    root = args.sample_dir.expanduser()
    if not root.is_dir():
        parser.error(f"sample directory not found: {root}")
    if not 1 <= args.max_files <= MAX_SAMPLE_FILES:
        parser.error(f"--max-files must be between 1 and {MAX_SAMPLE_FILES}")
    files = sorted(root.glob("member-*.sample.bin"))
    if not files:
        parser.error("no member-*.sample.bin files found")
    if len(files) > args.max_files:
        parser.error(f"found {len(files)} sample files; cap is {args.max_files}")
    try:
        results = [inspect(path) for path in files]
    except (OSError, ValueError) as exc:
        print(f"SGES_SAMPLE_INSPECT_REJECTED\t{exc}")
        return 2
    report = {
        "mode": "READ_ONLY_EXISTING_SAMPLES_MARKER_SCAN_NO_DECOMPRESSION",
        "sample_dir": str(root),
        "sample_count": len(results),
        "results": results,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    print("DONE_SAMPLE_MARKER_INSPECTION")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
