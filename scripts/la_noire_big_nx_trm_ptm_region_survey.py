#!/usr/bin/env python3
"""Bounded read-only survey of embedded PTM# v7 regions inside packed TRM samples.

This tool reads only local packed-member sample files created by the bounded
BIG.NX inspector. It enumerates literal PTM markers, attempts the existing
PTM v7 cursor validator on a capped window beginning at each marker, and
reports complete vs incomplete/rejected candidates. It never follows pointer
targets, decompresses, extracts, or modifies source samples.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import pathlib
import sys

MAX_FILES = 8
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 4 * 1024 * 1024
MAX_WINDOWS_PER_FILE = 64
MAX_WINDOW = 0x10000
PTM_MAGIC = b"ptM#"

PTM_SCRIPT = pathlib.Path(__file__).with_name("la_noire_ptm_structure_report.py")
SPEC = importlib.util.spec_from_file_location("la_noire_ptm_structure_report", PTM_SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load PTM validator: {PTM_SCRIPT}")
PTM = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PTM
SPEC.loader.exec_module(PTM)


class SurveyError(ValueError):
    """Input path, bound, or sample validation failure."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def find_markers(data: bytes) -> list[int]:
    offsets = []
    pos = 0
    while True:
        pos = data.find(PTM_MAGIC, pos)
        if pos < 0:
            return offsets
        offsets.append(pos)
        pos += 1


def survey_file(path: pathlib.Path, *, window_bytes: int) -> dict:
    if not path.is_file():
        raise SurveyError(f"sample file not found: {path}")
    size = path.stat().st_size
    if size < 0x18 or size > MAX_FILE_BYTES:
        raise SurveyError(f"sample size outside 24..{MAX_FILE_BYTES}: {size}")
    data = path.read_bytes()
    if data[:4] != b"trM#" or int.from_bytes(data[4:8], "little") != 1:
        raise SurveyError(f"{path.name}: not a trM# v1 packed sample")
    offsets = find_markers(data)
    if len(offsets) > MAX_WINDOWS_PER_FILE:
        raise SurveyError(f"{path.name}: PTM marker count exceeds cap {MAX_WINDOWS_PER_FILE}")
    candidates = []
    for offset in offsets:
        remaining = len(data) - offset
        amount = min(window_bytes, remaining)
        window = data[offset:offset + amount]
        item = {
            "marker_offset": offset,
            "window_bytes": amount,
            "window_sha256": sha256(window),
        }
        try:
            parsed = PTM.inspect_structure(window)
            item.update({
                "status": "PTM_V7_CURSOR_MODEL_ACCEPTED_WITHIN_WINDOW",
                "version": parsed["version"],
                "main_block_offset": parsed["main"],
                "block_count": len(parsed["blocks"]),
                "total_entries": parsed["total_entries"],
                "blocks": [
                    {
                        "index": b["index"],
                        "count_offset": b["count_offset"],
                        "count": b["count"],
                        "entries_start": b["entries_start"],
                        "entries_end": b["entries_end"],
                        "padding": b["padding"],
                        "aligned_end": b["aligned_end"],
                        "footer_offset": b["footer_offset"],
                        "footer_type": b["footer_type"],
                        "terminal": b["terminal"],
                    }
                    for b in parsed["blocks"]
                ],
            })
        except PTM.FormatError as exc:
            message = str(exc)
            incomplete = (
                "outside" in message or "out of bounds" in message
                or "crosses" in message or "partial block footer" in message
            )
            item.update({
                "status": "INCOMPLETE_WINDOW" if incomplete else "REJECTED_BY_CURRENT_PTM_MODEL",
                "reason": message,
            })
        candidates.append(item)
    return {
        "file": path.name,
        "file_bytes": len(data),
        "file_sha256": sha256(data),
        "ptm_marker_count": len(offsets),
        "candidates": candidates,
    }


def survey(paths: list[pathlib.Path], *, window_bytes: int = 0x1000) -> dict:
    if not 1 <= len(paths) <= MAX_FILES:
        raise SurveyError(f"select 1..{MAX_FILES} member sample files")
    if not 0x0C <= window_bytes <= MAX_WINDOW:
        raise SurveyError(f"window must be 0x0c..0x{MAX_WINDOW:x}")
    seen = set()
    total = 0
    results = []
    for path in paths:
        resolved = path.expanduser().resolve()
        if resolved in seen:
            raise SurveyError(f"duplicate sample path: {resolved}")
        seen.add(resolved)
        size = resolved.stat().st_size
        total += size
        if total > MAX_TOTAL_BYTES:
            raise SurveyError(f"total sample bytes {total} exceed cap {MAX_TOTAL_BYTES}")
        results.append(survey_file(resolved, window_bytes=window_bytes))
    return {
        "mode": "READ_ONLY_TRM_MEMBER_PTM_MARKER_AND_BOUNDED_CURSOR_SURVEY",
        "window_bytes_per_marker_max": window_bytes,
        "total_sample_bytes": total,
        "total_sample_cap": MAX_TOTAL_BYTES,
        "files": results,
        "interpretation_limit": (
            "A PTM cursor-model acceptance validates only the current bounded table "
            "arithmetic in that window; it does not validate pointer targets, resource "
            "boundaries, semantic field meanings, codecs, or decompression."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", nargs="+", type=pathlib.Path)
    parser.add_argument("--window-bytes", type=lambda v: int(v, 0), default=0x1000)
    parser.add_argument("--json", type=pathlib.Path, required=True)
    args = parser.parse_args()
    try:
        report = survey(args.samples, window_bytes=args.window_bytes)
        out = args.json.expanduser()
        if out.exists():
            raise SurveyError(f"refusing to overwrite existing report: {out}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError, SurveyError) as exc:
        print(f"TRM_PTM_SURVEY_REJECTED\t{exc}")
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    print(f"REPORT_WRITTEN\t{out}")
    print("DONE_TRM_PTM_REGION_SURVEY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
