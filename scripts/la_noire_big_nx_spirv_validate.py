#!/usr/bin/env python3
"""Validate candidate SPIR-V signatures at indexed offsets in .big.nx files.

This is a read-only structural probe. It checks a SPIR-V header and walks
instruction word counts inside a bounded window. It does not unpack archive
containers or establish true compressed-member boundaries, so every pass
remains a candidate until its containing member extent is independently known.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import struct
import sys

SPIRV_MAGIC = 0x07230203
MAX_MODULE_BYTES = 4 * 1024 * 1024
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
    """Return (status, summary); no allocation is based on untrusted lengths."""
    if len(data) < 20:
        return "TRUNCATED_HEADER", f"bytes={len(data)}"
    if len(data) % 4:
        return "UNALIGNED_WINDOW", f"bytes={len(data)}"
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

    cursor = 20
    instructions = 0
    while cursor < len(data):
        if len(data) - cursor < 4:
            return "TRUNCATED_INSTRUCTION", f"at={cursor}"
        word = struct.unpack_from("<I", data, cursor)[0]
        word_count = word >> 16
        if word_count == 0:
            return "ZERO_WORD_COUNT", f"at={cursor}"
        instruction_bytes = word_count * 4
        if instruction_bytes > len(data) - cursor:
            return "INSTRUCTION_OVERRUN", f"at={cursor};words={word_count};remaining={len(data)-cursor}"
        cursor += instruction_bytes
        instructions += 1
    if cursor != len(data):
        return "TRAILING_BYTES", f"at={cursor};bytes={len(data)}"
    return "STRUCTURALLY_VALID_WINDOW", (
        f"bytes={len(data)};version={major}.{minor};generator={generator};"
        f"bound={bound};instructions={instructions}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=pathlib.Path)
    parser.add_argument("--archive", help="scan one .big.nx archive basename")
    parser.add_argument("--read-size", type=int, default=MAX_MODULE_BYTES)
    parser.add_argument("--max-hits", type=int, default=1000)
    args = parser.parse_args()
    if args.read_size < 20 or args.read_size > MAX_MODULE_BYTES or args.read_size % 4:
        parser.error(f"--read-size must be a multiple of 4 between 20 and {MAX_MODULE_BYTES}")
    if args.max_hits < 1:
        parser.error("--max-hits must be positive")

    root = args.directory.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")
    # Accept either the nx archive directory or the RomFS root; the latter
    # is useful on Android where the archive tree may be nested under final/nx.
    archives = sorted(path for path in root.rglob("*.big.nx") if path.is_file())
    # Accept either the nx archive directory or the RomFS root; the latter\n    # is useful on Android where the archive tree may be nested under final/nx.\n    archives = sorted(path for path in root.rglob("*.big.nx") if path.is_file())\n    if args.archive:
        archives = [path for path in archives if path.name == args.archive]
        if not archives:
            parser.error(f"archive not found: {args.archive}")

    print("L.A. NOIRE INDEXED SPIR-V STRUCTURAL PROBE — READ ONLY")
    print(f"root\t{root}")
    passes = 0
    candidates = 0
    examined = 0
    for archive in archives:
        index = archive.with_name(archive.name + ".offsets.txt")
        if not index.is_file():
            continue
        size = archive.stat().st_size
        with index.open("r", encoding="utf-8", errors="replace") as rows, archive.open("rb") as data:
            for line_no, line in enumerate(rows, 1):
                parsed = parse_index_line(line)
                if not parsed:
                    continue
                offset, container, member = parsed
                if offset < 0 or offset >= size:
                    continue
                examined += 1
                data.seek(offset)
                # The scanner tests for little-endian SPIR-V magic at any offset.
                # Probe the first 4 MiB from the member start; report the exact
                # signature position and validate only the aligned suffix window.
                window = data.read(min(args.read_size, size - offset))
                pos = window.find(bytes.fromhex("03022307"))
                if pos < 0:
                    continue
                candidates += 1
                if pos % 4 or len(window) - pos < 20:
                    status, detail = "MISALIGNED_OR_SHORT", f"signature_offset={pos};window_bytes={len(window)}"
                else:
                    module_window = window[pos:]
                    status, detail = validate_module(module_window)
                if status == "STRUCTURALLY_VALID_WINDOW":
                    passes += 1
                print(
                    f"CANDIDATE\t{archive.relative_to(root).as_posix()}\t"
                    f"member_offset={offset}\tsignature_offset={pos}\tstatus={status}\t"
                    f"container={container}\tmember={member}\tindex_line={line_no}\t{detail}"
                )
                if candidates >= args.max_hits:
                    print(f"TRUNCATED\tmax_hits={args.max_hits}")
                    print(f"SUMMARY\tindexed_rows_examined={examined}\tspirv_candidates={candidates}\tstructural_window_passes={passes}")
                    print("LIMITATION\tA valid window is not proof of member boundary or shader-map suitability.")
                    return 0
    print(f"SUMMARY\tindexed_rows_examined={examined}\tspirv_candidates={candidates}\tstructural_window_passes={passes}")
    print("LIMITATION\tA valid window is not proof of member boundary or shader-map suitability.")
    print("LIMITATION\tThe probe does not decompress chunkpack/container formats.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
