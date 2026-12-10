#!/usr/bin/env python3
"""Evidence-gated, read-only first-stage reader for L.A. Noire PTM# v7.

This is deliberately NOT advertised as a complete populated.bd.big.nx decoder.
It parses and validates a PTM# v7 header plus the currently observed cursor-table
grammar inside a caller-supplied bounded byte window. It can optionally inspect
sidecar metadata and test whether each indexed offset starts with a PTM# v7
header, but it never guesses a member length, follows candidate pointers,
decompresses unknown payloads, or writes/extracts bytes.

A successful structure parse means only that the current candidate table
arithmetic is internally bounded. It does NOT prove a physical member extent,
outer archive index relationship, payload codec, or semantic pointer meaning.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import struct
import sys
from dataclasses import asdict, dataclass

MAGIC = b"ptM#"
VERSION = 7
HEADER_SIZE = 0x0C
MAX_WINDOW = 16 * 1024 * 1024
MAX_POINTERS = 1_000_000
MAX_BLOCKS = 4096
MAX_SIDE_CAR_ROWS = 1_000_000
ROW_RE = re.compile(
    r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*"
    r"(?P<parent>[^:]*?)\s*:\s*(?P<member>.+?)\s*$"
)


class DecodeError(ValueError):
    """Malformed, unsupported, or out-of-bounds PTM input."""


@dataclass(frozen=True)
class Entry:
    offset: int
    width: int
    raw_hex: str


@dataclass(frozen=True)
class Block:
    index: int
    count_offset: int
    count: int
    entries_start: int
    entries_end: int
    alignment_bytes: int
    aligned_end: int
    footer_offset: int | None
    footer_u32: int | None
    terminal: bool
    entries: tuple[Entry, ...]


def _u16(data: bytes, offset: int, limit: int) -> int:
    if offset < 0 or offset + 2 > limit:
        raise DecodeError(f"u16 out of bounds at 0x{offset:x}")
    return struct.unpack_from("<H", data, offset)[0]


def _u32(data: bytes, offset: int, limit: int) -> int:
    if offset < 0 or offset + 4 > limit:
        raise DecodeError(f"u32 out of bounds at 0x{offset:x}")
    return struct.unpack_from("<I", data, offset)[0]


def inspect_ptm_v7(data: bytes, *, max_window: int = MAX_WINDOW) -> dict:
    """Parse observed PTM# v7 cursor table from one explicitly bounded buffer."""
    if not isinstance(data, bytes):
        raise TypeError("data must be immutable bytes")
    if len(data) > max_window:
        raise DecodeError(f"input window {len(data)} exceeds cap {max_window}")
    if len(data) < HEADER_SIZE:
        raise DecodeError(f"truncated header: {len(data)} bytes")
    if data[:4] != MAGIC:
        raise DecodeError(f"unsupported magic: {data[:4].hex()}")
    version = _u32(data, 4, len(data))
    if version != VERSION:
        raise DecodeError(f"unsupported PTM version: {version}")
    # This field has only been observed to delimit the cursor-table region in\n    # bounded samples. It is NOT a member length or payload pointer.\n    main = _u32(data, 8, len(data))\n    if not HEADER_SIZE <= main <= len(data):
        raise DecodeError(
            f"main block offset outside supplied window: 0x{main:x}; "
            f"window=0x{len(data):x}"
        )

    cursor = HEADER_SIZE
    total_entries = 0
    blocks: list[Block] = []
    seen: set[int] = set()

    if main == HEADER_SIZE:
        return {
            "magic": MAGIC.decode("ascii"),
            "version": version,
            "main_offset_candidate": main,\n            "main_offset_semantics": "UNPROVEN_CURSOR_TABLE_DELIMITER_ONLY",\n            "window_bytes": len(data),
            "table_bytes": 0,
            "block_count": 0,
            "total_entries": 0,
            "blocks": [],
            "status": "CURSOR_MODEL_ACCEPTED_NOT_A_MEMBER_EXTENT",
        }

    while True:
        if cursor in seen:
            raise DecodeError(f"table cursor cycle at 0x{cursor:x}")
        seen.add(cursor)
        if cursor + 2 > main:
            raise DecodeError(f"truncated block count at 0x{cursor:x}")
        count = _u16(data, cursor, main)
        if count > MAX_POINTERS or total_entries + count > MAX_POINTERS:
            raise DecodeError(f"entry count exceeds safety cap: {count}")

        pos = cursor + 2
        entries: list[Entry] = []
        for _ in range(count):
            prefix = _u16(data, pos, main)
            width = 4 if prefix & 0x8000 else 2
            if pos + width > main:
                raise DecodeError(f"entry crosses main block at 0x{pos:x}")
            raw = data[pos:pos + width]
            entries.append(Entry(pos, width, raw.hex()))
            pos += width

        entries_end = pos
        alignment_bytes = entries_end & 0x2
        aligned_end = entries_end + alignment_bytes
        if aligned_end > main:
            raise DecodeError("alignment padding crosses main block")
        terminal = aligned_end == main
        footer_offset = None
        footer_u32 = None
        if not terminal:
            if aligned_end + 6 > main:
                raise DecodeError(
                    f"incomplete candidate footer/count before main at 0x{aligned_end:x}"
                )
            footer_offset = aligned_end
            footer_u32 = _u32(data, footer_offset, main)
        blocks.append(Block(
            index=len(blocks),
            count_offset=cursor,
            count=count,
            entries_start=cursor + 2,
            entries_end=entries_end,
            alignment_bytes=alignment_bytes,
            aligned_end=aligned_end,
            footer_offset=footer_offset,
            footer_u32=footer_u32,
            terminal=terminal,
            entries=tuple(entries),
        ))
        total_entries += count
        if terminal:
            break
        cursor = aligned_end + 4
        if len(blocks) >= MAX_BLOCKS:
            raise DecodeError(f"block count exceeds safety cap {MAX_BLOCKS}")

    return {
        "magic": MAGIC.decode("ascii"),
        "version": version,
        "main_offset_candidate": main,\n        "main_offset_semantics": "UNPROVEN_CURSOR_TABLE_DELIMITER_ONLY",\n        "window_bytes": len(data),
        "candidate_table_window_bytes": main - HEADER_SIZE,\n        "block_count": len(blocks),
        "total_entries": total_entries,
        "blocks": [
            {
                **{k: v for k, v in asdict(block).items() if k != "entries"},
                "entries": [asdict(entry) for entry in block.entries],
            }
            for block in blocks
        ],
        "status": "CURSOR_MODEL_ACCEPTED_NOT_A_MEMBER_EXTENT",
    }


def parse_sidecar(path: pathlib.Path) -> list[dict]:
    """Strictly parse offset:parent:member rows without asserting payload extents."""
    rows: list[dict] = []
    seen: set[int] = set()
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = ROW_RE.match(line.rstrip("\r\n"))
            if not match:
                raise DecodeError(f"unparsed non-empty sidecar line {line_no}")
            raw = match.group("offset")
            offset = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
            if offset < 0:
                raise DecodeError(f"negative sidecar offset at line {line_no}")
            if offset in seen:
                raise DecodeError(f"duplicate sidecar offset 0x{offset:x} at line {line_no}")
            seen.add(offset)
            rows.append({
                "line": line_no,
                "offset": offset,
                "parent": match.group("parent").strip(),
                "member": match.group("member").strip(),
            })
            if len(rows) > MAX_SIDE_CAR_ROWS:
                raise DecodeError(f"sidecar row count exceeds {MAX_SIDE_CAR_ROWS}")
    offsets = [row["offset"] for row in rows]
    if not rows:
        raise DecodeError("sidecar has no rows")
    if offsets != sorted(offsets):
        raise DecodeError("sidecar offsets are not strictly increasing")
    return rows


def probe_indexed_headers(archive: pathlib.Path, sidecar: pathlib.Path,
                          *, read_bytes: int = 0x100) -> dict:
    """Read only fixed windows at listed offsets; never infer a member length."""
    if not 8 <= read_bytes <= 0x10000:
        raise DecodeError("read_bytes must be between 8 and 0x10000")
    archive_size = archive.stat().st_size
    rows = parse_sidecar(sidecar)
    if archive_size < 0:\n        raise DecodeError("invalid archive size")\n    for row in rows:\n        if row["offset"] >= archive_size:
            raise DecodeError(
                f"sidecar offset outside archive at line {row['line']}: "
                f"0x{row['offset']:x} >= 0x{archive_size:x}"
            )
    results = []
    counts: dict[str, int] = {}
    with archive.open("rb") as stream:
        for row in rows:
            amount = min(read_bytes, archive_size - row["offset"])
            stream.seek(row["offset"])
            data = stream.read(amount)
            if len(data) != amount:
                raise OSError(f"short read at sidecar line {row['line']}")
            magic = data[:4]
            if magic == MAGIC and len(data) >= HEADER_SIZE:
                candidate = "ptM#"
                version = struct.unpack_from("<I", data, 4)[0]
                main = struct.unpack_from("<I", data, 8)[0]
            elif magic == bytes.fromhex("03c551f1"):
                candidate = "physics_header_candidate"
                version = None
                main = None
            else:
                candidate = "unclassified"
                version = None
                main = None
            counts[candidate] = counts.get(candidate, 0) + 1
            result = {
                **row,
                "read_bytes": amount,
                "prefix_hex": data[:min(32, len(data))].hex(),
                "prefix_sha256": hashlib.sha256(data).hexdigest(),
                "candidate": candidate,
                "version_u32le": version,
                "main_u32le": main,
            }
            if candidate == "ptM#" and version == VERSION:
                try:
                    parsed = inspect_ptm_v7(data)
                    result["cursor_model_status"] = parsed["status"]
                    result["block_count"] = parsed["block_count"]
                    result["total_entries"] = parsed["total_entries"]
                except DecodeError as exc:
                    result["cursor_model_status"] = "REJECTED"
                    result["reason"] = str(exc)
            results.append(result)
    return {
        "mode": "READ_ONLY_FIXED_WINDOW_INDEXED_HEADER_PROBE",
        "archive": str(archive),
        "archive_bytes": archive_size,
        "sidecar": str(sidecar),
        "sidecar_rows": len(rows),
        "read_bytes_per_row_max": read_bytes,
        "candidate_counts": counts,
        "records": results,
        "interpretation_limit": (
            "Fixed prefixes only. Sidecar offsets are indexed starts, not proven "
            "physical extents. PTM cursor acceptance does not validate member end, "
            "outer table, pointers, payload codec, decompression, or extraction."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="parse one already-bounded PTM v7 byte window")
    inspect.add_argument("sample", type=pathlib.Path)
    inspect.add_argument("--json", type=pathlib.Path)
    probe = sub.add_parser("probe-index", help="read fixed prefixes at sidecar offsets")
    probe.add_argument("archive", type=pathlib.Path)
    probe.add_argument("--sidecar", required=True, type=pathlib.Path)
    probe.add_argument("--read-bytes", type=lambda v: int(v, 0), default=0x100)
    probe.add_argument("--json", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "inspect":
            data = args.sample.expanduser().read_bytes()
            parsed = inspect_ptm_v7(data)
            output = json.dumps(parsed, indent=2, sort_keys=True) + "\n"
            if args.json:
                target = args.json.expanduser()
                if target.exists():
                    raise DecodeError(f"refusing to overwrite existing output: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(output, encoding="utf-8")
            print(output, end="")
        else:
            result = probe_indexed_headers(
                args.archive.expanduser(), args.sidecar.expanduser(),
                read_bytes=args.read_bytes,
            )
            target = args.json.expanduser()
            if target.exists():
                raise DecodeError(f"refusing to overwrite existing output: {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
            print(f"MODE\t{result['mode']}")
            print(f"ARCHIVE_BYTES\t{result['archive_bytes']}")
            print(f"SIDECAR_ROWS\t{result['sidecar_rows']}")
            print(f"CANDIDATE_COUNTS\t{result['candidate_counts']}")
            print(f"REPORT_WRITTEN\t{target}")
            print(result["interpretation_limit"])
    except (OSError, UnicodeError, DecodeError, struct.error) as exc:
        print(f"PTM_V7_READER_REJECTED\t{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
