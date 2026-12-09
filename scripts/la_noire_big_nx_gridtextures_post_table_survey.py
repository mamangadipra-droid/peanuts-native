#!/usr/bin/env python3
"""Read-only fixed-window survey of gridtextures bytes after a candidate u32 table."""
from __future__ import annotations
import argparse
import collections
import hashlib
import importlib.util
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

SCANNER = load_module("scanner", HERE / "la_noire_big_nx_shader_scan.py")
TABLE = load_module("table_hypothesis", HERE / "la_noire_big_nx_gridtextures_table_hypothesis.py")
SUFFIX = ".gridtextures.chunk.nx"

def read_rows(path, archive_size):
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
    selected = [row for row in rows if row[2].lower().endswith(SUFFIX)]
    if len(selected) != 349:
        raise ValueError(f"gridtextures census mismatch: {len(selected)}")
    return rows, selected

def summarize_post(data, table_end, post_window):
    if not isinstance(table_end, int) or table_end < 0:
        raise ValueError("table_end must be a nonnegative integer")
    if not isinstance(post_window, int) or post_window <= 0:
        raise ValueError("post_window must be a positive integer")
    if table_end > len(data):
        raise ValueError("table_end is beyond supplied data")
    if table_end + post_window > len(data):
        raise ValueError("post-table window is incomplete")
    post = data[table_end:table_end + post_window]
    words = struct.unpack_from("<" + "H" * (post_window // 2), post)
    return {
        "post": post,
        "hash": hashlib.sha256(post).hexdigest(),
        "nonzero": sum(byte != 0 for byte in post),
        "u16": words,
    }

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=pathlib.Path)
    ap.add_argument("--sidecar", required=True, type=pathlib.Path)
    ap.add_argument("--read-window", type=lambda v: int(v, 0), default=0x1000)
    ap.add_argument("--post-window", type=lambda v: int(v, 0), default=0x80)
    ap.add_argument("--show", type=int, default=16)
    args = ap.parse_args(argv)
    if not 0x100 <= args.read_window <= 0x10000:
        ap.error("--read-window must be 0x100..0x10000")
    if not 0x20 <= args.post_window <= 0x200 or args.post_window % 4:
        ap.error("--post-window must be 0x20..0x200 and divisible by 4")
    if not 0 <= args.show <= 64:
        ap.error("--show must be 0..64")
    archive, sidecar = args.archive.expanduser(), args.sidecar.expanduser()
    try:
        size = archive.stat().st_size
        rows, selected = read_rows(sidecar, size)
        post_prefixes = collections.defaultdict(list)
        hashes = collections.Counter()
        nonzero = collections.Counter()
        examples = []
        with archive.open("rb") as stream:
            for offset, _container, member, line_no in selected:
                if offset + args.read_window > size:
                    raise ValueError(f"read window crosses EOF at line {line_no}")
                stream.seek(offset)
                data = stream.read(args.read_window)
                if len(data) != args.read_window:
                    raise OSError(f"short read at {offset:#x}")
                candidate = TABLE.inspect_candidate(data)
                if candidate["tag"] != 4 or not candidate["bounded"] or not candidate["strict"]:
                    raise ValueError(f"table candidate invariant failed at line {line_no}")
                post = summarize_post(data, candidate["table_end"], args.post_window)
                post_prefixes[post["post"][:16]].append((line_no, offset, member, candidate["count"], post))
                hashes[post["hash"]] += 1
                nonzero[post["nonzero"]] += 1
                if len(examples) < args.show:
                    examples.append((line_no, offset, member, candidate["count"], candidate["table_end"], post))
        print("LA_NOIRE_GRIDTEXTURES_POST_TABLE_FIXED_WINDOW_SURVEY_READ_ONLY")
        print(f"ARCHIVE_BYTES\t{size}")
        print(f"SIDECAR_ROWS\t{len(rows)}")
        print(f"GRIDTEXTURES_ROWS\t{len(selected)}")
        print(f"READ_WINDOW\t0x{args.read_window:x}")
        print(f"POST_WINDOW\t0x{args.post_window:x}")
        print(f"UNIQUE_POST_SHA256\t{len(hashes)}")
        print(f"POST_NONZERO_BYTE_COUNTS\t{nonzero.most_common(16)}")
        print(f"UNIQUE_POST_PREFIX16\t{len(post_prefixes)}")
        print("COMMON_POST_PREFIX16")
        for prefix, members in sorted(post_prefixes.items(), key=lambda item: (-len(item[1]), item[0]))[:20]:
            counts = sorted(set(entry[3] for entry in members))
            print(f"POST16\t{prefix.hex()}\tmembers={len(members)}\tcounts={counts[:16]}")
        print("SAMPLES")
        for line_no, offset, member, count, table_end, post in examples:
            print(f"SAMPLE\tline={line_no}\toffset=0x{offset:x}\tcount={count}\ttable_end=0x{table_end:x}\tnonzero={post['nonzero']}\tsha256={post['hash']}")
            print(f"  MEMBER\t{member}")
            print(f"  BYTES\t{post['post'].hex(' ')}")
            print(f"  U16_FIRST16\t{post['u16'][:16]}")
        print("LIMITATION\tOnly a fixed post-table window is sampled; no post-field semantics or outer extent is inferred.")
        print("LIMITATION\tNo pointers followed, codecs inferred, extraction or decompression performed.")
        print("DONE_READ_ONLY")
        return 0
    except (OSError, UnicodeError, ValueError, struct.error) as exc:
        print(f"POST_TABLE_SURVEY_REJECTED\t{exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
