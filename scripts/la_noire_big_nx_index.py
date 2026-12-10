#!/usr/bin/env python3
"""Read-only BIG.NX footer-index reader and bounded raw-member carver.

The current L.A. Noire populated.bd.big.nx sample has a 12-byte footer prefix
followed by N 20-byte records. Each record begins with five little-endian u32
words. The first three are observed as (offset_units_16, packed_size,
raw_size); the fourth word is zero in the examined archive and the fifth is
preserved as opaque metadata. The last word of the last record is also the
u32 distance from EOF to the footer prefix.

This tool validates the index against the supplied offsets sidecar, checks
all member ranges and rejects overlaps. Extraction, when requested, copies
the exact stored member bytes. It does not decompress ptM# scene-cell payloads
or interpret the opaque record word.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import struct
import sys
from dataclasses import asdict, dataclass

RECORD_SIZE = 0x14
PREFIX_SIZE = 0x0C
OFFSET_UNIT = 0x10
MAX_ENTRIES_DEFAULT = 100_000
MAX_MEMBER_BYTES_DEFAULT = 512 * 1024 * 1024
MAX_TOTAL_BYTES_DEFAULT = 2 * 1024 * 1024 * 1024
SIDE_RE = re.compile(r"^\s*(0x[0-9a-fA-F]+|[0-9]+)\s*:\s*([^:]*?)\s*:\s*(.*?)\s*$")


class BigNxIndexError(ValueError):
    """Raised when BIG.NX footer/index metadata is malformed."""


@dataclass(frozen=True)
class SidecarRow:
    offset: int
    parent: str
    member: str
    line_number: int


@dataclass(frozen=True)
class MemberRecord:
    index: int
    table_offset: int
    offset_units_16: int
    data_offset: int
    packed_size: int
    raw_size: int
    opaque_word_3: int
    opaque_word_4: int
    parent: str
    member: str
    family: str


@dataclass(frozen=True)
class BigNxManifest:
    archive_size: int
    prefix_offset: int
    prefix_word_0: int
    record_count: int
    prefix_word_2: int
    table_offset: int
    table_end: int
    trailer_distance: int
    sidecar_rows: int
    indexed_rows: int
    sidecar_only_rows: int
    records: tuple[MemberRecord, ...]


def _parse_integer(token: str) -> int:
    token = token.strip()
    return int(token, 16) if token.lower().startswith("0x") else int(token, 10)


def read_sidecar(path: pathlib.Path, archive_size: int, max_rows: int) -> dict[int, SidecarRow]:
    if not path.is_file():
        raise BigNxIndexError(f"sidecar not found: {path}")
    rows: dict[int, SidecarRow] = {}
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = SIDE_RE.match(line.rstrip("\r\n"))
            if not match:
                raise BigNxIndexError(f"unparsed sidecar line {line_number}: {line[:160]!r}")
            offset = _parse_integer(match.group(1))
            if not 0 <= offset < archive_size:
                raise BigNxIndexError(f"sidecar offset outside archive at line {line_number}: {offset:#x}")
            if offset in rows:
                raise BigNxIndexError(f"duplicate sidecar offset at line {line_number}: {offset:#x}")
            rows[offset] = SidecarRow(offset, match.group(2).strip(), match.group(3).strip(), line_number)
            if len(rows) > max_rows:
                raise BigNxIndexError(f"sidecar row count exceeds safety cap {max_rows}")
    if not rows:
        raise BigNxIndexError("sidecar contains no entries")
    offsets = list(rows)
    if offsets != sorted(offsets):
        raise BigNxIndexError("sidecar offsets are not strictly increasing")
    return rows


def _family(member: str) -> str:
    value = member.lower()
    if value.endswith(".physics.chunk.nx"):
        return "physics"
    if value.endswith(".chunk.nx") or "/scenecell/" in value:
        return "scenecell"
    return "other"


def read_manifest(
    archive: pathlib.Path,
    sidecar: pathlib.Path,
    *,
    max_entries: int = MAX_ENTRIES_DEFAULT,
    max_sidecar_rows: int = 100_000,
) -> BigNxManifest:
    if not archive.is_file():
        raise BigNxIndexError(f"archive not found: {archive}")
    archive_size = archive.stat().st_size
    with archive.open("rb") as probe:
        signature = probe.read(8)
    if signature[:4] == b"ptM#" and len(signature) == 8 and struct.unpack_from("<I", signature, 4)[0] == 7:
        raise BigNxIndexError(
            "ptM# v7 is not supported by this candidate 0x14 footer reader; "
            "the complete PTM v7 outer index and member bounds are unproven"
        )
    if archive_size < PREFIX_SIZE + RECORD_SIZE + 4:
        raise BigNxIndexError(f"archive too small: {archive_size}")
    side_rows = read_sidecar(sidecar, archive_size, max_sidecar_rows)

    with archive.open("rb") as stream:
        stream.seek(archive_size - 4)
        tail = stream.read(4)
        if len(tail) != 4:
            raise BigNxIndexError("short final trailer read")
        trailer_distance = struct.unpack("<I", tail)[0]
        if trailer_distance < PREFIX_SIZE + RECORD_SIZE:
            raise BigNxIndexError(f"footer distance too small: {trailer_distance:#x}")
        if trailer_distance > archive_size:
            raise BigNxIndexError(f"footer distance exceeds archive size: {trailer_distance:#x}")

        prefix_offset = archive_size - trailer_distance
        stream.seek(prefix_offset)
        prefix = stream.read(PREFIX_SIZE)
        if len(prefix) != PREFIX_SIZE:
            raise BigNxIndexError("truncated footer prefix")
        prefix_word_0, count, prefix_word_2 = struct.unpack("<III", prefix)
        if count <= 0 or count > max_entries:
            raise BigNxIndexError(f"footer record count outside safety bounds: {count}")
        table_offset = prefix_offset + PREFIX_SIZE
        table_bytes = count * RECORD_SIZE
        if table_bytes > archive_size - table_offset:
            raise BigNxIndexError("footer record table runs past archive end")
        table_end = table_offset + table_bytes
        if table_end != archive_size:
            raise BigNxIndexError(
                f"footer extent mismatch: table ends at {table_end:#x}, archive ends at {archive_size:#x}"
            )

        records: list[MemberRecord] = []
        extents: list[tuple[int, int, int]] = []
        indexed_offsets: set[int] = set()
        previous_offset = -1
        for index in range(count):
            record_at = table_offset + index * RECORD_SIZE
            stream.seek(record_at)
            raw = stream.read(RECORD_SIZE)
            if len(raw) != RECORD_SIZE:
                raise BigNxIndexError(f"truncated footer record {index}")
            page_units, packed_size, raw_size, opaque_3, opaque_4 = struct.unpack("<5I", raw)
            if page_units > archive_size // OFFSET_UNIT:
                raise BigNxIndexError(f"record {index} offset unit overflows archive")
            data_offset = page_units * OFFSET_UNIT
            if data_offset < 0 or data_offset > table_offset:
                raise BigNxIndexError(f"record {index} data offset is outside data region: {data_offset:#x}")
            if packed_size <= 0 or packed_size > table_offset - data_offset:
                raise BigNxIndexError(
                    f"record {index} packed extent outside data region: {data_offset:#x}+{packed_size:#x}"
                )
            if data_offset % OFFSET_UNIT:
                raise BigNxIndexError(f"record {index} data offset is not 0x10 aligned")
            if data_offset <= previous_offset:
                raise BigNxIndexError("footer member offsets are not strictly increasing")
            previous_offset = data_offset
            row = side_rows.get(data_offset)
            if row is None:
                raise BigNxIndexError(f"record {index} offset absent from sidecar: {data_offset:#x}")
            indexed_offsets.add(data_offset)
            end = data_offset + packed_size
            extents.append((data_offset, end, index))
            records.append(MemberRecord(
                index=index,
                table_offset=record_at,
                offset_units_16=page_units,
                data_offset=data_offset,
                packed_size=packed_size,
                raw_size=raw_size,
                opaque_word_3=opaque_3,
                opaque_word_4=opaque_4,
                parent=row.parent,
                member=row.member,
                family=_family(row.member),
            ))

        extents.sort()
        prior_end = -1
        prior_index = -1
        for start, end, index in extents:
            if start < prior_end:
                raise BigNxIndexError(
                    f"member extents overlap: records {prior_index} and {index} at {start:#x}"
                )
            if end > prior_end:
                prior_end, prior_index = end, index

        # The terminal word is part of the final 20-byte record's opaque metadata.
        if records[-1].opaque_word_4 != trailer_distance:
            raise BigNxIndexError(
                "final record opaque word does not repeat footer distance; "
                f"record={records[-1].opaque_word_4:#x}, trailer={trailer_distance:#x}"
            )

    return BigNxManifest(
        archive_size=archive_size,
        prefix_offset=prefix_offset,
        prefix_word_0=prefix_word_0,
        record_count=count,
        prefix_word_2=prefix_word_2,
        table_offset=table_offset,
        table_end=table_end,
        trailer_distance=trailer_distance,
        sidecar_rows=len(side_rows),
        indexed_rows=len(indexed_offsets),
        sidecar_only_rows=len(side_rows) - len(indexed_offsets),
        records=tuple(records),
    )


def _copy_member(stream, record: MemberRecord, destination: pathlib.Path) -> str:
    digest = hashlib.sha256()
    temporary = destination.with_name(destination.name + ".tmp")
    stream.seek(record.data_offset)
    remaining = record.packed_size
    try:
        with temporary.open("wb") as out:
            while remaining:
                block = stream.read(min(1024 * 1024, remaining))
                if not block:
                    raise OSError(f"short read while copying record {record.index}")
                out.write(block)
                digest.update(block)
                remaining -= len(block)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return digest.hexdigest()


def extract_raw(
    archive: pathlib.Path,
    manifest: BigNxManifest,
    destination: pathlib.Path,
    *,
    family: str,
    max_member_bytes: int,
    max_total_bytes: int,
) -> list[dict]:
    if family not in ("all", "physics", "scenecell", "other"):
        raise ValueError("family must be all, physics, scenecell, or other")
    chosen = [r for r in manifest.records if family == "all" or r.family == family]
    total = sum(r.packed_size for r in chosen)
    if any(r.packed_size > max_member_bytes for r in chosen):
        raise BigNxIndexError(f"one or more members exceed max member size {max_member_bytes}")
    if total > max_total_bytes:
        raise BigNxIndexError(f"selected members total {total} bytes, exceeding cap {max_total_bytes}")
    destination.mkdir(parents=True, exist_ok=True)
    report = []
    with archive.open("rb") as stream:
        for r in chosen:
            base = pathlib.PurePosixPath(r.member).name or "member"
            safe = re.sub(r"[^A-Za-z0-9._-]+", "_", base)[:96]
            name = f"{r.index:04d}_{safe}.raw"
            path = destination / name
            sha = _copy_member(stream, r, path)
            report.append({
                "index": r.index,
                "member": r.member,
                "parent": r.parent,
                "family": r.family,
                "offset": r.data_offset,
                "packed_size": r.packed_size,
                "raw_size_field": r.raw_size,
                "opaque_word_3": r.opaque_word_3,
                "opaque_word_4": r.opaque_word_4,
                "sha256_stored_bytes": sha,
                "output": str(path),
                "mode": "RAW_STORED_BYTES_NOT_DECOMPRESSED",
            })
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--max-entries", type=int, default=MAX_ENTRIES_DEFAULT)
    ap.add_argument("--max-sidecar-rows", type=int, default=100_000)
    ap.add_argument("--extract-dir", type=pathlib.Path)
    ap.add_argument("--family", choices=("all", "physics", "scenecell", "other"), default="all")
    ap.add_argument("--max-member-bytes", type=int, default=MAX_MEMBER_BYTES_DEFAULT)
    ap.add_argument("--max-total-bytes", type=int, default=MAX_TOTAL_BYTES_DEFAULT)
    ap.add_argument("--json", dest="json_path", type=pathlib.Path)
    args = ap.parse_args(argv)
    if min(args.max_entries, args.max_sidecar_rows, args.max_member_bytes, args.max_total_bytes) <= 0:
        ap.error("safety limits must be positive")
    try:
        manifest = read_manifest(
            args.archive.expanduser(), args.sidecar.expanduser(),
            max_entries=args.max_entries, max_sidecar_rows=args.max_sidecar_rows,
        )
        summary = {
            "mode": "READ_ONLY_INDEX_VALIDATION",
            "archive_size": manifest.archive_size,
            "prefix_offset": manifest.prefix_offset,
            "prefix_words": [manifest.prefix_word_0, manifest.record_count, manifest.prefix_word_2],
            "table_offset": manifest.table_offset,
            "table_end": manifest.table_end,
            "record_count": manifest.record_count,
            "sidecar_rows": manifest.sidecar_rows,
            "indexed_rows": manifest.indexed_rows,
            "sidecar_only_rows": manifest.sidecar_only_rows,
            "family_counts": {
                name: sum(r.family == name for r in manifest.records)
                for name in ("physics", "scenecell", "other")
            },
            "records": [asdict(r) for r in manifest.records],
        }
        if args.extract_dir:
            written = extract_raw(
                args.archive.expanduser(), manifest, args.extract_dir.expanduser(),
                family=args.family, max_member_bytes=args.max_member_bytes,
                max_total_bytes=args.max_total_bytes,
            )
            summary["extraction"] = {
                "mode": "RAW_STORED_BYTES_NOT_DECOMPRESSED",
                "family": args.family,
                "count": len(written),
                "total_bytes": sum(x["packed_size"] for x in written),
                "members": written,
            }
        rendered = json.dumps(summary, indent=2, sort_keys=True)
        print(rendered)
        if args.json_path:
            out = args.json_path.expanduser()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(rendered + "\n", encoding="utf-8")
            print(f"REPORT_WRITTEN\t{out}")
        print("DONE_BIG_NX_INDEX_VALIDATED")
        return 0
    except (OSError, UnicodeError, ValueError, BigNxIndexError) as exc:
        print(f"BIG_NX_INDEX_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
