#!/usr/bin/env python3
"""Bounded full packed-member raw inspection for candidate BIG.NX 0x14 tables.

Selected members are read completely, but only when each packed_size and the
aggregate fit explicit caps. This tool does not decompress, extract, or alter
the source archive or sidecar. Reports and copied raw samples go to a new
caller-selected output directory; existing directories are never overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import struct
from collections import Counter

RECORD_SIZE = 0x14
FIELDS_SIZE = 0x0C
TRAILER_SIZE = 4
OFFSET_UNIT = 0x10
DEFAULT_MEMBER_CAP = 65536
DEFAULT_TOTAL_CAP = 131072
DEFAULT_MEMBER_COUNT_CAP = 8
KNOWN = (
    b"sges", b"trM#", b"ptM#", b"ATB", b"SGES", b"TAG0",
    b"SDKV", b"DATA", b"GLSLC", bytes.fromhex("03022307"),
    bytes.fromhex("28b52ffd"),
)


class InspectError(ValueError):
    """Malformed input, invalid bounds, or sampling cap violation."""


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_sidecar(path: pathlib.Path, archive_size: int, max_rows: int):
    rows = []
    previous = -1
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            raw = line.rstrip("\r\n")
            if not raw.strip():
                continue
            if ":" not in raw:
                raise InspectError(f"malformed sidecar line {line_no}")
            token, description = raw.split(":", 1)
            token = token.strip()
            try:
                offset = int(token, 16) if token.lower().startswith("0x") else int(token, 10)
            except ValueError as exc:
                raise InspectError(f"invalid offset at sidecar line {line_no}") from exc
            if not 0 <= offset < archive_size:
                raise InspectError(f"sidecar offset out of bounds at line {line_no}")
            if offset <= previous:
                raise InspectError("sidecar offsets must be strictly increasing and unique")
            rows.append((offset, description.strip()))
            previous = offset
            if len(rows) > max_rows:
                raise InspectError(f"sidecar row count exceeds cap {max_rows}")
    if not rows:
        raise InspectError("empty sidecar")
    return rows


def build_manifest(archive: pathlib.Path, sidecar: pathlib.Path, max_rows: int):
    size = archive.stat().st_size
    if size < 16:
        raise InspectError("archive too small")
    rows = parse_sidecar(sidecar, size, max_rows)
    trailer_start = size - TRAILER_SIZE
    with archive.open("rb") as stream:
        stream.seek(trailer_start)
        trailer = stream.read(TRAILER_SIZE)
        if len(trailer) != TRAILER_SIZE:
            raise InspectError("short trailer")
        distance = struct.unpack("<I", trailer)[0]
        if distance < FIELDS_SIZE + TRAILER_SIZE or distance > size:
            raise InspectError("candidate trailer distance out of range")
        table_start = size - distance + FIELDS_SIZE
        table_end = table_start + (len(rows) - 1) * RECORD_SIZE + FIELDS_SIZE
        if table_start < 0 or table_end > trailer_start:
            raise InspectError("candidate table outside archive bounds")
        records = []
        extents = []
        for index, (side_offset, description) in enumerate(rows):
            stream.seek(table_start + index * RECORD_SIZE)
            fields = stream.read(FIELDS_SIZE)
            if len(fields) != FIELDS_SIZE:
                raise InspectError(f"short candidate record {index}")
            units, packed_size, raw_size = struct.unpack("<III", fields)
            offset = units * OFFSET_UNIT
            if offset != side_offset:
                raise InspectError(f"sidecar offset mismatch at index {index}")
            if offset > size or packed_size > size - offset:
                raise InspectError(f"packed extent out of archive bounds at index {index}")
            end = offset + packed_size
            if packed_size:
                if offset < trailer_start and end > table_start:
                    raise InspectError(f"payload intersects candidate table at index {index}")
                extents.append((offset, end, index))
            records.append({
                "index": index,
                "archive_offset": offset,
                "packed_size": packed_size,
                "raw_size": raw_size,
                "description": description,
            })
    extents.sort()
    previous_end = -1
    for start, end, index in extents:
        if start < previous_end:
            raise InspectError(f"packed payload overlap near index {index}")
        previous_end = max(previous_end, end)
    return {
        "archive_size": size,
        "archive_sha256": sha256_file(archive),
        "sidecar_sha256": sha256_file(sidecar),
        "record_count": len(records),
        "candidate_table_start": table_start,
        "candidate_table_end_exclusive": table_end,
        "trailer_start": trailer_start,
        "records": records,
    }


def marker_hits(data: bytes):
    hits = []
    for marker in KNOWN:
        start = 0
        while True:
            position = data.find(marker, start)
            if position < 0:
                break
            try:
                label = marker.decode("ascii")
            except UnicodeDecodeError:
                label = marker.hex()
            hits.append({"marker": label, "offset": position})
            start = position + 1
    return sorted(hits, key=lambda item: (item["offset"], item["marker"]))


def inspect_bytes(data: bytes):
    counts = Counter(data)
    length = len(data)
    entropy = (
        -sum((count / length) * math.log2(count / length) for count in counts.values())
        if length else 0.0
    )
    words = []
    usable = length - (length % 4)
    for offset in range(0, min(usable, 128), 4):
        words.append({
            "relative_offset": offset,
            "u32_le": struct.unpack_from("<I", data, offset)[0],
        })
    return {
        "bytes_read": length,
        "sha256": hashlib.sha256(data).hexdigest(),
        "byte_entropy_bits": round(entropy, 5),
        "unique_byte_values": len(counts),
        "zero_byte_count": counts.get(0, 0),
        "most_common_bytes": [
            {"byte": f"{value:02x}", "count": count}
            for value, count in counts.most_common(12)
        ],
        "markers": marker_hits(data),
        "u32_le_first_32": words,
        "prefix_hex": data[:128].hex(),
        "suffix_hex": data[-64:].hex(),
    }


def inspect_members(
    archive: pathlib.Path,
    sidecar: pathlib.Path,
    indices: list[int],
    output_dir: pathlib.Path,
    *,
    per_member_cap: int = DEFAULT_MEMBER_CAP,
    total_cap: int = DEFAULT_TOTAL_CAP,
    member_count_cap: int = DEFAULT_MEMBER_COUNT_CAP,
    max_rows: int = 100_000,
):
    if not archive.is_file() or not sidecar.is_file():
        raise InspectError("archive and matching sidecar must both exist")
    if not 1 <= len(indices) <= member_count_cap:
        raise InspectError(f"select 1..{member_count_cap} member indices")
    if len(set(indices)) != len(indices):
        raise InspectError("duplicate indices selected")
    if per_member_cap <= 0 or total_cap <= 0 or max_rows <= 0:
        raise InspectError("all caps must be positive")

    manifest = build_manifest(archive, sidecar, max_rows)
    records = manifest["records"]
    chosen = []
    total = 0
    for index in indices:
        if not 0 <= index < len(records):
            raise InspectError(f"index out of range: {index}")
        record = records[index]
        if record["archive_offset"] == 0:
            raise InspectError("selected index points at archive offset zero, not a nested member")
        amount = record["packed_size"]
        if amount <= 0:
            raise InspectError(f"index {index} has zero packed_size")
        if amount > per_member_cap:
            raise InspectError(
                f"index {index} packed_size {amount} exceeds per-member cap {per_member_cap}"
            )
        total += amount
        if total > total_cap:
            raise InspectError(
                f"selected full members require {total} bytes, over total cap {total_cap}"
            )
        chosen.append(record)

    output_dir = output_dir.expanduser()
    if output_dir.exists():
        raise InspectError(f"output directory exists; refusing overwrite: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=False)

    results = []
    with archive.open("rb") as stream:
        for record in chosen:
            stream.seek(record["archive_offset"])
            data = stream.read(record["packed_size"])
            if len(data) != record["packed_size"]:
                raise InspectError(f"short full-member read at index {record['index']}")
            output_name = f"member-{record['index']:05d}.packed.bin"
            (output_dir / output_name).write_bytes(data)
            results.append({
                **record,
                "inspection": inspect_bytes(data),
                "output_file": output_name,
            })

    report = {
        "mode": "READ_ONLY_FULL_PACKED_MEMBER_RAW_INSPECTION_NO_DECOMPRESSION_NO_EXTRACTION",
        "archive_size": manifest["archive_size"],
        "archive_sha256": manifest["archive_sha256"],
        "sidecar_sha256": manifest["sidecar_sha256"],
        "record_count": manifest["record_count"],
        "candidate_table_start": manifest["candidate_table_start"],
        "candidate_table_end_exclusive": manifest["candidate_table_end_exclusive"],
        "trailer_start": manifest["trailer_start"],
        "selected_indices": indices,
        "per_member_cap": per_member_cap,
        "total_read_cap": total_cap,
        "total_bytes_read": total,
        "results": results,
    }
    report_path = output_dir / "full-member-report.json"
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--indices", required=True, help="comma-separated outer manifest indices")
    parser.add_argument("--output-dir", required=True, type=pathlib.Path)
    parser.add_argument("--per-member-cap", type=int, default=DEFAULT_MEMBER_CAP)
    parser.add_argument("--total-cap", type=int, default=DEFAULT_TOTAL_CAP)
    parser.add_argument("--member-count-cap", type=int, default=DEFAULT_MEMBER_COUNT_CAP)
    parser.add_argument("--max-rows", type=int, default=100_000)
    args = parser.parse_args()
    try:
        indices = [int(value.strip(), 10) for value in args.indices.split(",") if value.strip()]
        report = inspect_members(
            args.archive.expanduser(),
            args.sidecar.expanduser(),
            indices,
            args.output_dir.expanduser(),
            per_member_cap=args.per_member_cap,
            total_cap=args.total_cap,
            member_count_cap=args.member_count_cap,
            max_rows=args.max_rows,
        )
    except (OSError, UnicodeError, ValueError, InspectError) as exc:
        print(f"FULL_MEMBER_INSPECT_REJECTED\t{exc}")
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    print(f"REPORT_WRITTEN\t{args.output_dir.expanduser() / 'full-member-report.json'}")
    print("DONE_READ_ONLY_FULL_MEMBER_INSPECTION")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
