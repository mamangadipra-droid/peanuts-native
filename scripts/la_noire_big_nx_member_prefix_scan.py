#!/usr/bin/env python3
"""Selective bounded BIG.NX member-start scanner using sidecar path hints.

Reads only a small prefix at selected member offsets from the source archive.
No extraction, decompression, or output of payload bytes. Writes a JSON report
only to a new path and refuses to overwrite.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import struct

RECORD_SIZE = 0x14
FIELDS_SIZE = 0x0C
TRAILER_SIZE = 4
OFFSET_UNIT = 0x10
KNOWN = (b"sges", b"trM#", b"ptM#", b"ATB", b"SGES")
DEFAULT_CATEGORIES = ("props", "graphics", "texture", "model", "vehicle", "character")


class ScanError(ValueError):
    pass


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def parse_sidecar(path: pathlib.Path, size: int, max_rows: int) -> list[tuple[int, str]]:
    rows = []
    last = -1
    with path.open("r", encoding="utf-8", errors="strict") as f:
        for line_no, line in enumerate(f, 1):
            raw = line.rstrip("\r\n")
            if not raw.strip():
                continue
            m = re.match(r"^\s*(0x[0-9a-fA-F]+|[0-9]+)\s*:\s*(.*)$", raw)
            if not m:
                raise ScanError(f"malformed sidecar line {line_no}")
            tok = m.group(1)
            off = int(tok, 16) if tok.lower().startswith("0x") else int(tok, 10)
            if not 0 <= off < size:
                raise ScanError(f"sidecar offset outside archive at line {line_no}")
            if off <= last:
                raise ScanError("sidecar offsets must be sorted and unique")
            rows.append((off, m.group(2).strip().lstrip(":").strip()))
            last = off
            if len(rows) > max_rows:
                raise ScanError(f"sidecar row cap exceeded: {max_rows}")
    if not rows:
        raise ScanError("empty sidecar")
    return rows


def read_manifest(archive: pathlib.Path, sidecar: pathlib.Path, max_rows: int):
    size = archive.stat().st_size
    rows = parse_sidecar(sidecar, size, max_rows)
    trailer_pos = size - TRAILER_SIZE
    with archive.open("rb") as f:
        f.seek(trailer_pos)
        trailer = f.read(TRAILER_SIZE)
        if len(trailer) != 4:
            raise ScanError("short trailer")
        distance = struct.unpack("<I", trailer)[0]
        if distance < FIELDS_SIZE + TRAILER_SIZE or distance > size:
            raise ScanError("invalid candidate trailer distance")
        table_start = size - distance + FIELDS_SIZE
        table_end = table_start + (len(rows) - 1) * RECORD_SIZE + FIELDS_SIZE
        if table_start < 0 or table_end > trailer_pos:
            raise ScanError("candidate table out of bounds")
        records = []
        extents = []
        for i, (side_off, name) in enumerate(rows):
            pos = table_start + i * RECORD_SIZE
            f.seek(pos)
            triplet = f.read(FIELDS_SIZE)
            if len(triplet) != FIELDS_SIZE:
                raise ScanError(f"short record {i}")
            units, packed, raw = struct.unpack("<III", triplet)
            offset = units * OFFSET_UNIT
            if offset != side_off:
                raise ScanError(f"sidecar mismatch at index {i}")
            if offset > size or packed > size - offset:
                raise ScanError(f"payload out of bounds at index {i}")
            end = offset + packed
            if packed:
                if offset < trailer_pos and end > table_start:
                    raise ScanError(f"record {i} intersects candidate table")
                extents.append((offset, end, i))
            records.append({"index":i,"path":name,"offset":offset,"packed_size":packed,"raw_size":raw})
    extents.sort()
    end_seen = -1
    for a,b,i in extents:
        if a < end_seen:
            raise ScanError(f"overlap detected near record {i}")
        end_seen = max(end_seen,b)
    return size, sha256(archive), sha256(sidecar), records


def scan(
    archive: pathlib.Path,
    sidecar: pathlib.Path,
    *,
    keywords: tuple[str, ...] = DEFAULT_CATEGORIES,
    exclude_keywords: tuple[str, ...] = (),
    max_candidates: int = 32,
    prefix_bytes: int = 64,
    total_read_cap: int = 2048,
    max_rows: int = 100_000,
):
    if not archive.is_file() or not sidecar.is_file():
        raise ScanError("archive or sidecar not found")
    if not 1 <= max_candidates <= 64:
        raise ScanError("max_candidates must be 1..64")
    if not 4 <= prefix_bytes <= 256:
        raise ScanError("prefix_bytes must be 4..256")
    if not 1 <= total_read_cap <= 16384:
        raise ScanError("total_read_cap must be 1..16384")
    size, archive_hash, sidecar_hash, records = read_manifest(archive, sidecar, max_rows)
    terms = tuple(x.casefold() for x in keywords if x.strip())
    excluded = tuple(x.casefold() for x in exclude_keywords if x.strip())
    candidates = []
    for rec in records:
        low = rec["path"].casefold()
        included = not terms or any(term in low for term in terms)
        excluded_match = any(term in low for term in excluded)
        if included and not excluded_match and rec["packed_size"] >= 4:
            candidates.append(rec)
        if len(candidates) >= max_candidates:
            break
    if not candidates:
        raise ScanError("no records matched selected path keywords")
    budget_per_member = max(1, total_read_cap // len(candidates))
    read_size = min(prefix_bytes, budget_per_member)
    total_read = read_size * len(candidates)
    if total_read > total_read_cap:
        raise ScanError("internal byte budget exceeded")
    results = []
    with archive.open("rb") as f:
        for rec in candidates:
            f.seek(rec["offset"])
            data = f.read(read_size)
            if len(data) != read_size:
                raise ScanError(f"short read at record {rec['index']}")
            hits = [
                {"offset": data.find(magic), "marker": magic.decode("ascii")}
                for magic in KNOWN
                if data.find(magic) >= 0
            ]
            results.append({
                "index": rec["index"], "path": rec["path"],
                "archive_offset": rec["offset"],
                "packed_size": rec["packed_size"], "raw_size": rec["raw_size"],
                "bytes_read": len(data), "markers": hits,
                "prefix_hex": data[:32].hex(),
            })
    return {
        "mode":"READ_ONLY_SELECTED_MEMBER_PREFIX_SCAN_NO_DECOMPRESSION_NO_EXTRACTION",
        "archive_size":size,"archive_sha256":archive_hash,
        "sidecar_sha256":sidecar_hash,"record_count":len(records),
        "keywords":list(keywords),"exclude_keywords":list(exclude_keywords),
        "candidate_count":len(candidates),
        "total_bytes_read":total_read,"total_read_cap":total_read_cap,
        "prefix_bytes_per_member":read_size,"results":results,
    }


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive",type=pathlib.Path)
    ap.add_argument("--sidecar",required=True,type=pathlib.Path)
    ap.add_argument("--keywords",default="props,graphics,texture,model,vehicle,character")
    ap.add_argument("--exclude-keywords",default="")
    ap.add_argument("--max-candidates",type=int,default=16)
    ap.add_argument("--prefix-bytes",type=int,default=64)
    ap.add_argument("--total-read-cap",type=int,default=1024)
    ap.add_argument("--json",required=True,type=pathlib.Path)
    ap.add_argument("--max-rows",type=int,default=100000)
    a=ap.parse_args()
    try:
        report=scan(
            a.archive.expanduser(),a.sidecar.expanduser(),
            keywords=tuple(x.strip() for x in a.keywords.split(",") if x.strip()),
            exclude_keywords=tuple(x.strip() for x in a.exclude_keywords.split(",") if x.strip()),
            max_candidates=a.max_candidates,prefix_bytes=a.prefix_bytes,
            total_read_cap=a.total_read_cap,max_rows=a.max_rows)
        out=a.json.expanduser()
        if out.exists():
            raise ScanError(f"refusing to overwrite existing report: {out}")
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    except (OSError,UnicodeError,ValueError,ScanError) as exc:
        print(f"PREFIX_SCAN_REJECTED\t{exc}")
        return 2
    print(json.dumps(report,indent=2,sort_keys=True))
    print(f"REPORT_WRITTEN\t{out}")
    print("DONE_SELECTED_PREFIX_SCAN")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
