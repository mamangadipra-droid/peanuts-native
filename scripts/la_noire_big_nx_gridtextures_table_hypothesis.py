#!/usr/bin/env python3
"""Read-only test of a gridtextures count-prefixed u32-table hypothesis.

Candidate framing only: u16 tag/version, u16 count, then count little-endian
u32 values. The tool checks bounds, ordering, duplicates, and a small fixed
post-table window. It never treats table values as addresses or lengths, and
never extracts/decompresses payload bytes.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import pathlib
import struct
import sys

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

SUFFIX = ".gridtextures.chunk.nx"
MAX_COUNT = 4096
MAX_TABLE_BYTES = 0x10000
POST_BYTES = 0x20


def parse_rows(path: pathlib.Path, archive_size: int):
    rows, seen = [], set()
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\r\n"))
            if parsed is None:
                raise ValueError(f"unparsed sidecar line {line_no}")
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset outside archive at line {line_no}")
            if offset in seen:
                raise ValueError(f"duplicate sidecar offset at line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if len(rows) != 7722 or len(seen) != 7722 or offsets != sorted(offsets):
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(seen)}")
    return rows


def inspect_candidate(data: bytes, max_count: int = MAX_COUNT):
    if len(data) < 4:
        raise ValueError("prefix shorter than candidate header")
    tag, count = struct.unpack_from("<HH", data, 0)
    table_bytes = count * 4
    table_end = 4 + table_bytes
    if count > max_count or table_bytes > MAX_TABLE_BYTES:
        return {
            "tag": tag, "count": count, "table_end": table_end,
            "bounded": False, "reason": "count exceeds safety cap",
            "values": (), "ascending": False, "strict": False,
            "duplicates": None, "post": b"",
        }
    if table_end > len(data):
        return {
            "tag": tag, "count": count, "table_end": table_end,
            "bounded": False, "reason": "table exceeds supplied window",
            "values": (), "ascending": False, "strict": False,
            "duplicates": None, "post": b"",
        }
    values = struct.unpack_from("<" + "I" * count, data, 4) if count else ()
    return {
        "tag": tag,
        "count": count,
        "table_end": table_end,
        "bounded": True,
        "reason": "",
        "values": values,
        "ascending": all(a <= b for a, b in zip(values, values[1:])),
        "strict": all(a < b for a, b in zip(values, values[1:])),
        "duplicates": count - len(set(values)),
        "post": data[table_end:min(len(data), table_end + POST_BYTES)],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--read-window", type=lambda value: int(value, 0), default=0x1000)
    ap.add_argument("--max-count", type=int, default=MAX_COUNT)
    ap.add_argument("--show", type=int, default=20)
    args = ap.parse_args(argv)
    if not 0x100 <= args.read_window <= 0x10000:
        ap.error("--read-window must be 0x100..0x10000")
    if not 1 <= args.max_count <= MAX_COUNT or not 0 <= args.show <= 100:
        ap.error("invalid max-count/show")

    archive, sidecar = args.archive.expanduser(), args.sidecar.expanduser()
    try:
        size = archive.stat().st_size
        rows = parse_rows(sidecar, size)
        selected = [row for row in rows if row[2].lower().endswith(SUFFIX)]
        if len(selected) != 349:
            raise ValueError(f"gridtextures census mismatch: {len(selected)}")
        counts = collections.Counter()
        count_values = collections.Counter()
        tags = collections.Counter()
        examples = []
        with archive.open("rb") as stream:
            for offset, _container, member, line_no in selected:
                if offset + args.read_window > size:
                    raise ValueError(f"read window crosses EOF at line {line_no}")
                stream.seek(offset)
                data = stream.read(args.read_window)
                if len(data) != args.read_window:
                    raise OSError(f"short read at {offset:#x}")
                item = inspect_candidate(data, args.max_count)
                counts["members"] += 1
                tags[item["tag"]] += 1
                count_values[item["count"]] += 1
                if item["bounded"] and item["count"] <= args.max_count:
                    counts["bounded"] += 1
                    counts["ascending"] += item["ascending"]
                    counts["strict"] += item["strict"]
                    counts["duplicates"] += item["duplicates"] > 0
                    counts["post_nonzero"] += bool(item["post"] and any(item["post"]))
                    counts["post_zero"] += bool(item["post"] and not any(item["post"]))
                else:
                    counts["over_window_or_cap"] += 1
                if len(examples) < args.show:
                    first_values = ",".join(f"{value:08x}" for value in item["values"][:8])
                    examples.append((line_no, offset, member, item, first_values))

        bounded = counts["bounded"]
        print("LA_NOIRE_BIG_NX_GRIDTEXTURES_COUNTED_U32_TABLE_HYPOTHESIS_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"GRIDTEXTURES_ROWS\t{counts['members']}")
        print("CANDIDATE_HEADER\tu16_le tag/version + u16_le count + count*u32_le")
        print(f"READ_WINDOW\t0x{args.read_window:x}")
        print(f"MAX_COUNT\t{args.max_count}")
        print(f"TAG_COUNTS\t{dict(tags.most_common(16))}")
        print(f"COUNT_DISTRIBUTION_TOP\t{count_values.most_common(20)}")
        print(f"TABLE_BOUNDED\t{bounded}/{counts['members']}")
        print(f"VALUES_NONDECREASING\t{counts['ascending']}/{bounded}")
        print(f"VALUES_STRICTLY_INCREASING\t{counts['strict']}/{bounded}")
        print(f"TABLES_WITH_DUPLICATES\t{counts['duplicates']}/{bounded}")
        print(f"POST_TABLE_WINDOW_HAS_NONZERO\t{counts['post_nonzero']}/{bounded}")
        print(f"POST_TABLE_WINDOW_ALL_ZERO\t{counts['post_zero']}/{bounded}")
        print("SAMPLES")
        for line_no, offset, member, item, first_values in examples:
            print(
                f"SAMPLE\tline={line_no}\toffset=0x{offset:x}"
                f"\ttag=0x{item['tag']:04x}\tcount={item['count']}"
                f"\ttable_end=0x{item['table_end']:x}"
                f"\tbounded={item['bounded']}\tascending={item['ascending']}"
                f"\tstrict={item['strict']}\tduplicates={item['duplicates']}"
            )
            if item["reason"]:
                print(f"  REASON\t{item['reason']}")
            else:
                print(f"  FIRST_VALUES\t{first_values}")
                print(f"  POST_TABLE32\t{item['post'].hex(' ')}")
        print("LIMITATION\tThis tests one candidate table framing, not a proven format.")
        print("LIMITATION\tValues are not followed or interpreted as offsets/lengths.")
        print("LIMITATION\tNo member extent, codec, extraction, decompression, or writes.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"TABLE_HYPOTHESIS_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
