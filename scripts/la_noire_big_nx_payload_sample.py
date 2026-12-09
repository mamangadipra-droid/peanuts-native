#!/usr/bin/env python3
"""Bounded, read-only payload sampler for candidate 0x14 BIG.NX manifests.

This utility does not decompress, extract, or modify the source archive. It
reads only explicitly selected member payload ranges and writes byte samples
plus a JSON report beneath a new, caller-selected output directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
from dataclasses import asdict, dataclass

RECORD_SIZE = 0x14
FIELDS_SIZE = 0x0C
TRAILER_SIZE = 4
OFFSET_UNIT = 0x10
DEFAULT_MAX_SAMPLE = 256
DEFAULT_MAX_TOTAL = 4096
DEFAULT_MAX_MEMBERS = 8


class SampleError(ValueError):
    pass


@dataclass(frozen=True)
class Sample:
    index: int
    archive_offset: int
    packed_size: int
    raw_size: int
    bytes_read: int
    sha256: str
    output_file: str
    prefix_hex: str
    ascii_preview: str


def _sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _parse_sidecar(path: pathlib.Path, archive_size: int, max_rows: int) -> list[tuple[int, str]]:
    rows: list[tuple[int, str]] = []
    previous = -1
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_number, line in enumerate(stream, 1):
            stripped = line.rstrip("\r\n")
            if not stripped.strip():
                continue
            if ":" not in stripped:
                raise SampleError(f"malformed sidecar line {line_number}")
            token, description = stripped.split(":", 1)
            token = token.strip()
            try:
                offset = int(token, 16) if token.lower().startswith("0x") else int(token, 10)
            except ValueError as exc:
                raise SampleError(f"invalid offset on sidecar line {line_number}") from exc
            if not 0 <= offset < archive_size:
                raise SampleError(f"sidecar offset outside archive on line {line_number}")
            if offset <= previous:
                raise SampleError("sidecar offsets must be strictly increasing and unique")
            rows.append((offset, description.strip()))
            previous = offset
            if len(rows) > max_rows:
                raise SampleError(f"sidecar row count exceeds cap {max_rows}")
    if not rows:
        raise SampleError("empty sidecar")
    return rows


def _build_manifest(archive: pathlib.Path, sidecar: pathlib.Path, max_rows: int):
    size = archive.stat().st_size
    if size < 16:
        raise SampleError("archive too small")
    rows = _parse_sidecar(sidecar, size, max_rows)
    trailer_start = size - TRAILER_SIZE
    with archive.open("rb") as stream:
        stream.seek(trailer_start)
        trailer_bytes = stream.read(TRAILER_SIZE)
        if len(trailer_bytes) != TRAILER_SIZE:
            raise SampleError("short trailer")
        trailer_distance = struct.unpack("<I", trailer_bytes)[0]
        if trailer_distance < FIELDS_SIZE + TRAILER_SIZE or trailer_distance > size:
            raise SampleError("candidate trailer distance is out of range")
        table_start = size - trailer_distance + FIELDS_SIZE
        table_end = table_start + (len(rows) - 1) * RECORD_SIZE + FIELDS_SIZE
        if table_start < 0 or table_end > trailer_start:
            raise SampleError("candidate table falls outside archive bounds")
        records = []
        extents = []
        for index, (sidecar_offset, description) in enumerate(rows):
            table_offset = table_start + index * RECORD_SIZE
            stream.seek(table_offset)
            fields = stream.read(FIELDS_SIZE)
            if len(fields) != FIELDS_SIZE:
                raise SampleError(f"short table record {index}")
            page_units, packed_size, raw_size = struct.unpack("<III", fields)
            data_offset = page_units * OFFSET_UNIT
            if data_offset != sidecar_offset:
                raise SampleError(f"sidecar mismatch at record {index}")
            if data_offset > size or packed_size > size - data_offset:
                raise SampleError(f"payload out of bounds at record {index}")
            payload_end = data_offset + packed_size
            if packed_size:
                if data_offset < trailer_start and payload_end > table_start:
                    raise SampleError(f"payload intersects candidate table at record {index}")
                extents.append((data_offset, payload_end, index))
            records.append({
                "index": index,
                "archive_offset": data_offset,
                "packed_size": packed_size,
                "raw_size": raw_size,
                "description": description,
            })
    extents.sort()
    previous_end = -1
    for start, end, index in extents:
        if start < previous_end:
            raise SampleError(f"payload extents overlap near record {index}")
        previous_end = max(previous_end, end)
    return {
        "archive_size": size,
        "archive_sha256": _sha256_file(archive),
        "sidecar_sha256": _sha256_file(sidecar),
        "record_count": len(records),
        "record_size": RECORD_SIZE,
        "trailer_distance": trailer_distance,
        "table_start": table_start,
        "table_end_exclusive": table_end,
        "trailer_start": trailer_start,
        "records": records,
    }


def sample_payloads(
    archive: pathlib.Path,
    sidecar: pathlib.Path,
    output_dir: pathlib.Path,
    indices: list[int],
    *,
    sample_bytes: int = DEFAULT_MAX_SAMPLE,
    total_cap: int = DEFAULT_MAX_TOTAL,
    member_cap: int = DEFAULT_MAX_MEMBERS,
    max_rows: int = 100_000,
) -> dict:
    if not archive.is_file() or not sidecar.is_file():
        raise SampleError("archive and matching sidecar must both exist")
    if sample_bytes <= 0 or total_cap <= 0 or member_cap <= 0:
        raise SampleError("all sampling caps must be positive")
    if len(indices) > member_cap:
        raise SampleError(f"selected members exceed cap {member_cap}")
    if len(set(indices)) != len(indices):
        raise SampleError("duplicate selected member index")
    manifest = _build_manifest(archive, sidecar, max_rows)
    records = manifest["records"]
    if not indices:
        raise SampleError("select one or more member indexes")
    for index in indices:
        if not 0 <= index < len(records):
            raise SampleError(f"member index outside manifest: {index}")
    byte_budget = min(sample_bytes, total_cap // max(1, len(indices)))
    if byte_budget <= 0:
        raise SampleError("total byte cap is too small for selected member count")
    planned = [
        (records[index], min(records[index]["packed_size"], byte_budget))
        for index in indices
    ]
    total_read = sum(amount for _, amount in planned)
    if total_read > total_cap:
        raise SampleError("internal sampling budget exceeded")
    output_dir = output_dir.expanduser()
    if output_dir.exists():
        raise SampleError(f"output directory already exists; refusing to overwrite: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=False)
    samples: list[Sample] = []
    try:
        with archive.open("rb") as stream:
            for record, amount in planned:
                index = record["index"]
                output_name = f"member-{index:05d}.sample.bin"
                target = output_dir / output_name
                stream.seek(record["archive_offset"])
                payload = stream.read(amount)
                if len(payload) != amount:
                    raise SampleError(f"short payload read for member {index}")
                target.write_bytes(payload)
                sample = Sample(
                    index=index,
                    archive_offset=record["archive_offset"],
                    packed_size=record["packed_size"],
                    raw_size=record["raw_size"],
                    bytes_read=len(payload),
                    sha256=hashlib.sha256(payload).hexdigest(),
                    output_file=output_name,
                    prefix_hex=payload[:64].hex(),
                    ascii_preview="".join(chr(b) if 32 <= b < 127 else "." for b in payload[:64]),
                )
                samples.append(sample)
    except Exception:
        # Retain any partial evidence for inspection; never auto-delete output.
        raise
    report = {
        "mode": "READ_ONLY_BOUNDED_RAW_SAMPLES_NO_DECOMPRESSION_NO_EXTRACTION",
        "archive_path": str(archive),
        "archive_size": manifest["archive_size"],
        "archive_sha256": manifest["archive_sha256"],
        "sidecar_sha256": manifest["sidecar_sha256"],
        "record_count": manifest["record_count"],
        "record_size": manifest["record_size"],
        "trailer_distance": manifest["trailer_distance"],
        "table_start": manifest["table_start"],
        "table_end_exclusive": manifest["table_end_exclusive"],
        "trailer_start": manifest["trailer_start"],
        "selected_indices": indices,
        "sample_bytes_per_member_cap": sample_bytes,
        "total_bytes_read": total_read,
        "total_bytes_cap": total_cap,
        "samples": [asdict(item) for item in samples],
    }
    report_path = output_dir / "sample-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--output-dir", required=True, type=pathlib.Path)
    parser.add_argument("--indices", required=True, help="comma-separated sidecar record indexes")
    parser.add_argument("--sample-bytes", type=int, default=DEFAULT_MAX_SAMPLE)
    parser.add_argument("--total-cap", type=int, default=DEFAULT_MAX_TOTAL)
    parser.add_argument("--member-cap", type=int, default=DEFAULT_MAX_MEMBERS)
    parser.add_argument("--max-rows", type=int, default=100_000)
    args = parser.parse_args()
    try:
        indices = [int(part.strip(), 10) for part in args.indices.split(",") if part.strip()]
        report = sample_payloads(
            args.archive.expanduser(),
            args.sidecar.expanduser(),
            args.output_dir,
            indices,
            sample_bytes=args.sample_bytes,
            total_cap=args.total_cap,
            member_cap=args.member_cap,
            max_rows=args.max_rows,
        )
    except (OSError, UnicodeError, ValueError, SampleError) as exc:
        print(f"PAYLOAD_SAMPLE_REJECTED\t{exc}")
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    print(f"REPORT_WRITTEN\t{args.output_dir.expanduser() / 'sample-report.json'}")
    print("DONE_READ_ONLY_BOUNDED_SAMPLE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
