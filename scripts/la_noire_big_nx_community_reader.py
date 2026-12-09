#!/usr/bin/env python3
"""Metadata-only reader for the LANoireNX-style candidate 0x14 BIG.NX footer table.

This is deliberately not a decompressor or extractor. It builds a validated
manifest from the archive footer and its matching offsets sidecar. The source
archive is opened read-only; only the optional JSON report is written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import struct
from dataclasses import asdict, dataclass

RECORD_SIZE = 0x14
RECORD_FIELDS_SIZE = 0x0C
TRAILER_SIZE = 4
OFFSET_UNIT = 0x10
MAX_ROWS_DEFAULT = 100_000
MAX_ARCHIVE_SIZE = (1 << 63) - 1
ROW_RE = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*(?P<description>.*)$"
)


class BigNxFormatError(ValueError):
    """Raised when metadata is malformed or violates configured bounds."""


@dataclass(frozen=True)
class SidecarEntry:
    index: int
    line_number: int
    offset: int
    description: str


@dataclass(frozen=True)
class CommunityTableRecord:
    index: int
    table_offset: int
    data_offset: int
    packed_size: int
    raw_size: int
    sidecar_offset: int
    description: str
    payload_end: int


@dataclass(frozen=True)
class CommunityTableManifest:
    format_family: str
    archive_size: int
    archive_sha256: str
    sidecar_sha256: str
    trailer_distance: int
    table_start: int
    table_end_exclusive: int
    trailer_start: int
    record_size: int
    record_count: int
    records: tuple[CommunityTableRecord, ...]


def _sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _parse_sidecar(path: pathlib.Path, archive_size: int,
                   max_rows: int) -> list[SidecarEntry]:
    if not path.is_file():
        raise BigNxFormatError(f"sidecar not found: {path}")
    rows: list[SidecarEntry] = []
    offsets: list[int] = []
    nonempty = 0
    with path.open("r", encoding="utf-8", errors="strict", newline=None) as stream:
        for line_number, line in enumerate(stream, 1):
            text = line.rstrip("\r\n")
            if not text.strip():
                continue
            nonempty += 1
            match = ROW_RE.match(text)
            if not match:
                raise BigNxFormatError(
                    f"unparsed non-empty sidecar line {line_number}: {text[:160]!r}"
                )
            token = match.group("offset")
            offset = int(token, 16) if token.lower().startswith("0x") else int(token, 10)
            if not 0 <= offset < archive_size:
                raise BigNxFormatError(
                    f"sidecar offset outside archive at line {line_number}: 0x{offset:x}"
                )
            rows.append(SidecarEntry(len(rows), line_number, offset,
                                     match.group("description").strip()))
            offsets.append(offset)
            if len(rows) > max_rows:
                raise BigNxFormatError(f"sidecar row count exceeds safety cap {max_rows}")
    if not rows:
        raise BigNxFormatError("sidecar contains no parseable rows")
    if nonempty != len(rows):
        raise BigNxFormatError("sidecar has non-empty lines outside the expected offset-row format")
    if len(set(offsets)) != len(offsets):
        raise BigNxFormatError("sidecar contains duplicate offsets")
    if offsets != sorted(offsets):
        raise BigNxFormatError("sidecar offsets are not strictly increasing")
    return rows


def read_community_table(archive: pathlib.Path, sidecar: pathlib.Path, *,
                max_rows: int = MAX_ROWS_DEFAULT,
                max_archive_size: int = MAX_ARCHIVE_SIZE) -> CommunityTableManifest:
    """Parse candidate LANoireNX footer metadata without decoding member bytes."""
    if not archive.is_file():
        raise BigNxFormatError(f"archive not found: {archive}")
    archive_size = archive.stat().st_size
    if archive_size < 16:
        raise BigNxFormatError(f"archive too small: {archive_size}")
    if archive_size > max_archive_size:
        raise BigNxFormatError(f"archive exceeds configured size cap: {archive_size}")
    rows = _parse_sidecar(sidecar, archive_size, max_rows)
    trailer_start = archive_size - TRAILER_SIZE

    with archive.open("rb") as stream:
        stream.seek(trailer_start)
        trailer = stream.read(TRAILER_SIZE)
        if len(trailer) != TRAILER_SIZE:
            raise BigNxFormatError("short trailer read")
        trailer_distance = struct.unpack("<I", trailer)[0]
        if trailer_distance < RECORD_FIELDS_SIZE + TRAILER_SIZE:
            raise BigNxFormatError(f"trailer distance too small: 0x{trailer_distance:x}")
        if trailer_distance > archive_size:
            raise BigNxFormatError(f"trailer distance outside archive: 0x{trailer_distance:x}")

        table_start = archive_size - trailer_distance + RECORD_FIELDS_SIZE
        table_end = table_start + (len(rows) - 1) * RECORD_SIZE + RECORD_FIELDS_SIZE
        if table_start < 0 or table_start > trailer_start:
            raise BigNxFormatError("candidate table start outside archive")
        if table_end > trailer_start:
            raise BigNxFormatError(
                f"candidate table outside archive: start=0x{table_start:x} "
                f"end=0x{table_end:x} trailer=0x{trailer_start:x}"
            )

        records: list[CommunityTableRecord] = []
        extents: list[tuple[int, int, int]] = []
        for index, row in enumerate(rows):
            table_offset = table_start + index * RECORD_SIZE
            stream.seek(table_offset)
            fields = stream.read(RECORD_FIELDS_SIZE)
            if len(fields) != RECORD_FIELDS_SIZE:
                raise BigNxFormatError(f"truncated footer record {index}")
            page_units, packed_size, raw_size = struct.unpack("<III", fields)

            if page_units > (MAX_ARCHIVE_SIZE // OFFSET_UNIT):
                raise BigNxFormatError(f"record {index} page offset overflows")
            data_offset = page_units * OFFSET_UNIT
            if data_offset > archive_size or packed_size > archive_size - data_offset:
                raise BigNxFormatError(
                    f"record {index} packed extent outside archive: "
                    f"offset=0x{data_offset:x} size=0x{packed_size:x}"
                )
            if data_offset != row.offset:
                raise BigNxFormatError(
                    f"record {index} offset mismatch: calculated=0x{data_offset:x} "
                    f"sidecar=0x{row.offset:x}"
                )
            payload_end = data_offset + packed_size
            if packed_size:
                if data_offset < trailer_start and payload_end > table_start:
                    raise BigNxFormatError(f"record {index} payload intersects candidate table")
                extents.append((data_offset, payload_end, index))
            records.append(CommunityTableRecord(
                index=index, table_offset=table_offset, data_offset=data_offset,
                packed_size=packed_size, raw_size=raw_size,
                sidecar_offset=row.offset, description=row.description,
                payload_end=payload_end
            ))

    extents.sort()
    prior_end = -1
    prior_index = -1
    for start, end, index in extents:
        if start < prior_end:
            raise BigNxFormatError(
                f"payload overlap between records {prior_index} and {index}"
            )
        if end > prior_end:
            prior_end, prior_index = end, index

    return CommunityTableManifest(
        format_family="LANoireNX-style candidate 0x14 footer table; header family not asserted",
        archive_size=archive_size,
        archive_sha256=_sha256(archive),
        sidecar_sha256=_sha256(sidecar),
        trailer_distance=trailer_distance,
        table_start=table_start,
        table_end_exclusive=table_end,
        trailer_start=trailer_start,
        record_size=RECORD_SIZE,
        record_count=len(records),
        records=tuple(records),
    )


def manifest_dict(manifest: CommunityTableManifest, preview: int) -> dict:
    result = asdict(manifest)
    result["records"] = [asdict(record) for record in manifest.records[:preview]]
    result["records_preview_only"] = preview < manifest.record_count
    result["mode"] = "METADATA_ONLY_READ_ONLY_NO_DECOMPRESSION_NO_EXTRACTION"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--max-rows", type=int, default=MAX_ROWS_DEFAULT)
    parser.add_argument("--max-archive-size", type=int, default=MAX_ARCHIVE_SIZE)
    parser.add_argument("--preview", type=int, default=12)
    parser.add_argument("--json", dest="json_path", type=pathlib.Path)
    args = parser.parse_args()
    if args.max_rows <= 0 or args.max_archive_size <= 0:
        parser.error("safety caps must be positive")
    if not 0 <= args.preview <= 1000:
        parser.error("--preview must be between 0 and 1000")
    try:
        manifest = read_community_table(
            args.archive.expanduser(), args.sidecar.expanduser(),
            max_rows=args.max_rows, max_archive_size=args.max_archive_size
        )
    except (OSError, UnicodeError, BigNxFormatError) as exc:
        print(f"COMMUNITY_TABLE_REJECTED\t{exc}")
        return 2
    output = json.dumps(manifest_dict(manifest, args.preview), indent=2, sort_keys=True)
    print(output)
    if args.json_path:
        destination = args.json_path.expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(output + "\n", encoding="utf-8")
        print(f"REPORT_WRITTEN\t{destination}")
    print("DONE_METADATA_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
