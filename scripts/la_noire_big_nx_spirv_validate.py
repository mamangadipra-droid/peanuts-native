#!/usr/bin/env python3
"""Validate indexed SPIR-V candidates without scanning into the next indexed entry.

Each index row is read only up to the next greater indexed offset in the same
archive (or --read-size / EOF, whichever comes first). This prevents the same
later signature being rediscovered in many overlapping 4 MiB windows.
The index boundary is a conservative bound, not proof of a decoded container
member boundary. No archive data is modified or decompressed.
"""
from __future__ import annotations

import argparse
import collections
import pathlib
import re
import struct

SPIRV_MAGIC_BYTES = bytes.fromhex("03022307")
SPIRV_MAGIC = 0x07230203
MAX_READ_SIZE = 4 * 1024 * 1024
ROW_PATTERNS = (
    re.compile(r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*:\s*(?P<member>.+?)\s*$"),
    re.compile(r"^\s*(?P<offset>0x[0-9a-fA-F]+|[0-9]+)\s*:\s*(?P<container>[^:]+?)\s*:\s*(?P<member>.+?)\s*$"),
)


def parse_index_line(line: str):
    for pattern in ROW_PATTERNS:
        match = pattern.match(line)
        if match:
            raw = match.group("offset")
            offset = int(raw, 16) if raw.lower().startswith("0x") else int(raw)
            return offset, (match.groupdict().get("container") or "").strip(), match.group("member").strip()
    return None


def validate_module(data: bytes):
    """Validate one SPIR-V-aligned byte sequence; return (status, summary)."""
    if len(data) < 20:
        return "TRUNCATED_HEADER", f"bytes={len(data)}"
    magic, version, generator, bound, schema = struct.unpack_from("<5I", data, 0)
    if magic != SPIRV_MAGIC:
        return "BAD_MAGIC", f"magic=0x{magic:08x}"
    major = (version >> 16) & 0xFF
    minor = (version >> 8) & 0xFF
    if major != 1 or minor > 6 or (version & 0xFF) != 0:
        return "BAD_VERSION", f"version=0x{version:08x}"
    if bound == 0 or bound > 0x10000000:
        return "BAD_BOUND", f"bound={bound}"
    if schema != 0:
        return "BAD_SCHEMA", f"schema={schema}"

    complete_words = len(data) // 4
    cursor_words = 5
    instructions = 0
    while cursor_words < complete_words:
        word = struct.unpack_from("<I", data, cursor_words * 4)[0]
        word_count = word >> 16
        if word_count == 0:
            return "ZERO_WORD_COUNT", f"word={cursor_words}"
        if word_count > complete_words - cursor_words:
            return "INSTRUCTION_OVERRUN", (
                f"word={cursor_words};words={word_count};"
                f"remaining={complete_words-cursor_words}"
            )
        cursor_words += word_count
        instructions += 1

    trailing = len(data) - complete_words * 4
    if trailing:
        return "TRAILING_BYTES", f"complete_words={complete_words};trailing={trailing}"
    return "STRUCTURALLY_VALID_WINDOW", (
        f"bytes={len(data)};version={major}.{minor};generator={generator};"
        f"bound={bound};instructions={instructions}"
    )


def read_index_rows(index: pathlib.Path, file_size: int):
    rows = []
    with index.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            parsed = parse_index_line(line)
            if parsed is None:
                continue
            offset, container, member = parsed
            if 0 <= offset < file_size:
                rows.append((offset, container, member, line_no))
    boundaries = sorted({row[0] for row in rows})
    next_offset = {}
    for i, offset in enumerate(boundaries):
        next_offset[offset] = boundaries[i + 1] if i + 1 < len(boundaries) else file_size
    return rows, next_offset


def scan_archive(archive: pathlib.Path, root: pathlib.Path, read_size: int, max_hits: int):
    index = archive.with_name(archive.name + ".offsets.txt")
    if not index.is_file():
        print(f"NO_TEXT_INDEX\t{archive.name}")
        return collections.Counter(), set()

    archive_size = archive.stat().st_size
    rows, next_offset = read_index_rows(index, archive_size)
    counts = collections.Counter()
    signature_locations = set()
    print(
        f"ARCHIVE\t{archive.relative_to(root).as_posix()}\tbytes={archive_size}"
        f"\tindexed_rows={len(rows)}\tvalid_offsets={len(rows)}",
        flush=True,
    )

    with archive.open("rb") as data:
        for number, (offset, container, member, line_no) in enumerate(rows, 1):
            boundary = next_offset[offset]
            member_window_size = min(read_size, boundary - offset, archive_size - offset)
            if member_window_size <= 0:
                continue
            data.seek(offset)
            window = data.read(member_window_size)
            pos = window.find(SPIRV_MAGIC_BYTES)
            if pos < 0:
                continue

            absolute_signature_offset = offset + pos
            signature_locations.add(absolute_signature_offset)
            candidate = window[pos:]
            status, detail = validate_module(candidate)
            counts["spirv_candidate_rows"] += 1
            if status == "STRUCTURALLY_VALID_WINDOW":
                counts["structural_window_passes"] += 1
            print(
                f"CANDIDATE\t{archive.relative_to(root).as_posix()}\t"
                f"member_offset={offset}\tsignature_offset={pos}"
                f"\tabs_signature_offset={absolute_signature_offset}"
                f"\tindexed_extent={member_window_size}\tstatus={status}"
                f"\tcontainer={container}\tmember={member}\tindex_line={line_no}\t{detail}"
            )
            if counts["spirv_candidate_rows"] >= max_hits:
                print(f"TRUNCATED\tmax_hits={max_hits}")
                break

            if number % 2000 == 0:
                print(f"PROGRESS\t{archive.name}\t{number}/{len(rows)}", flush=True)

    counts["indexed_rows_examined"] = len(rows)
    counts["unique_signature_locations"] = len(signature_locations)
    return counts, signature_locations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=pathlib.Path,
                        help="RomFS root or directory containing .big.nx archives")
    parser.add_argument("--archive", help="scan one .big.nx archive basename")
    parser.add_argument("--read-size", type=int, default=MAX_READ_SIZE)
    parser.add_argument("--max-hits", type=int, default=1000)
    args = parser.parse_args()
    if args.read_size < 20 or args.read_size > MAX_READ_SIZE:
        parser.error(f"--read-size must be between 20 and {MAX_READ_SIZE}")
    if args.max_hits < 1:
        parser.error("--max-hits must be positive")

    root = args.directory.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")
    archives = sorted(path for path in root.rglob("*.big.nx") if path.is_file())
    if args.archive:
        archives = [path for path in archives if path.name == args.archive]
        if not archives:
            parser.error(f"archive not found: {args.archive}")

    print("L.A. NOIRE INDEXED SPIR-V BOUNDED PROBE — READ ONLY")
    print(f"root\t{root}")
    total = collections.Counter()
    for archive in archives:
        counts, unique_locations = scan_archive(archive, root, args.read_size, args.max_hits)
        total.update(counts)
    print("\nSUMMARY")
    for key in ("indexed_rows_examined", "spirv_candidate_rows", "unique_signature_locations", "structural_window_passes"):
        print(f"{key}\t{total[key]}")
    print("LIMITATION\tEach read is capped at the next greater indexed offset, but index entries may describe nested containers.")
    print("LIMITATION\tA structurally valid window is not proof of a decoded member or a shader-map row.")
    print("LIMITATION\tThis probe does not decompress chunkpack/container formats.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
