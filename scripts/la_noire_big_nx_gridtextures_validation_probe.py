#!/usr/bin/env python3
"""Read a deterministic gridtextures validation cohort disjoint from baseline.

The first fifth of the sorted gridtextures family (family ordinal mod 5 == 0)
is used as a validation cohort. It is disjoint from the previously used
holdout (ordinal mod 5 == 1). Candidate tables are read only when their
count*4 byte length is within the hard 4 KiB cap and archive EOF bounds.
Values are emitted as literals; no value is followed as an address.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import pathlib
import sys

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load canonical sidecar parser: {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)

GRID_SUFFIX = ".gridtextures.chunk.nx"
EXPECTED_ROWS = 7722
EXPECTED_GRID = 349
VALIDATION_RESIDUE = 0
PARTITION_MODULUS = 5
MAX_TABLE_BYTES = 0x1000
MAX_SAMPLES = 24


def load_rows(path: pathlib.Path, archive_size: int):
    rows, seen, unparsed = [], set(), []
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            parsed = SCANNER.parse_index_line(line.rstrip("\\r\\n"))
            if parsed is None:
                unparsed.append(line_no)
                continue
            offset, container, member = parsed
            if not 0 <= offset < archive_size:
                raise ValueError(f"offset outside archive at line {line_no}")
            if offset in seen:
                raise ValueError(f"duplicate offset at line {line_no}")
            seen.add(offset)
            rows.append((offset, container, member, line_no))
    offsets = [row[0] for row in rows]
    if unparsed:
        raise ValueError(f"unparsed non-empty sidecar lines: {unparsed[:8]}")
    if len(rows) != EXPECTED_ROWS or len(seen) != EXPECTED_ROWS or offsets != sorted(offsets):
        raise ValueError(f"sidecar census mismatch rows={len(rows)} unique={len(seen)}")
    return rows


def validation_rows(rows):
    family = [row for row in rows if row[2].lower().endswith(GRID_SUFFIX)]
    if len(family) != EXPECTED_GRID:
        raise ValueError(f"gridtextures census mismatch: {len(family)}")
    selected = [row for index, row in enumerate(family) if index % PARTITION_MODULUS == VALIDATION_RESIDUE]
    baseline = [row for index, row in enumerate(family) if index % PARTITION_MODULUS == 1]
    if {row[3] for row in selected} & {row[3] for row in baseline}:
        raise ValueError("validation cohort overlaps prior residue-1 holdout")
    return family, selected, baseline


def read_header(stream, row, archive_size):
    offset, _container, member, line_no = row
    if offset > archive_size or 4 > archive_size - offset:
        raise ValueError(f"candidate header crosses EOF at line {line_no}")
    stream.seek(offset)
    raw = stream.read(4)
    if len(raw) != 4:
        raise OSError(f"short candidate header at line {line_no}")
    tag = int.from_bytes(raw[:2], "little")
    count = int.from_bytes(raw[2:], "little")
    return {
        "line": line_no, "offset": offset, "member": member, "tag": tag,
        "count": count, "table_bytes": count * 4,
    }


def stratified_select(headers, max_samples):
    eligible = [item for item in headers if item["tag"] == 4 and item["table_bytes"] <= MAX_TABLE_BYTES]
    # Spread selected indices through count-sorted eligible rows. Ties are
    # broken by sidecar line so the selection is deterministic.
    eligible.sort(key=lambda item: (item["count"], item["line"]))
    if len(eligible) <= max_samples:
        return eligible
    if max_samples == 1:
        return [eligible[len(eligible) // 2]]
    indices = sorted({round(i * (len(eligible) - 1) / (max_samples - 1)) for i in range(max_samples)})
    return [eligible[index] for index in indices]


def read_table(stream, item, archive_size):
    size = item["table_bytes"]
    start = item["offset"] + 4
    if size > MAX_TABLE_BYTES:
        raise ValueError(f"candidate table exceeds hard cap: {size}")
    if start > archive_size or size > archive_size - start:
        raise ValueError("candidate table crosses archive EOF")
    stream.seek(start)
    raw = stream.read(size)
    if len(raw) != size:
        raise OSError(f"short table read: {len(raw)} of {size}")
    values = [int.from_bytes(raw[pos:pos + 4], "little") for pos in range(0, len(raw), 4)]
    return raw, values


def run(archive, rows, archive_size, max_samples):
    family, cohort, baseline = validation_rows(rows)
    headers = []
    with archive.open("rb") as stream:
        for ordinal, row in enumerate(cohort):
            item = read_header(stream, row, archive_size)
            item["family_ordinal"] = ordinal * PARTITION_MODULUS + VALIDATION_RESIDUE
            headers.append(item)
        selected = stratified_select(headers, max_samples)
        results = []
        for item in selected:
            result = dict(item)
            result["status"] = "READ_EXACT"
            try:
                raw, values = read_table(stream, item, archive_size)
            except (OSError, ValueError) as exc:
                result["status"] = f"REJECTED:{exc}"
                result["sha256"] = None
                result["values"] = []
            else:
                result["sha256"] = hashlib.sha256(raw).hexdigest()
                result["values"] = values
            results.append(result)
    return family, cohort, baseline, headers, results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--sidecar", required=True, type=pathlib.Path)
    parser.add_argument("--max-samples", type=int, default=12)
    args = parser.parse_args(argv)
    if not 1 <= args.max_samples <= MAX_SAMPLES:
        parser.error(f"--max-samples must be 1..{MAX_SAMPLES}")
    archive = args.archive.expanduser()
    sidecar = args.sidecar.expanduser()
    try:
        archive_size = archive.stat().st_size
        rows = load_rows(sidecar, archive_size)
        family, cohort, baseline, headers, results = run(archive, rows, archive_size, args.max_samples)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"GRIDTEXTURES_VALIDATION_REJECTED\\t{exc}", file=sys.stderr)
        return 2
    tags = collections.Counter(item["tag"] for item in headers)
    print("LA_NOIRE_GRIDTEXTURES_DISJOINT_VALIDATION_READ_ONLY")
    print(f"ARCHIVE_BYTES\\t{archive_size}")
    print(f"SIDECAR_ROWS\\t{len(rows)}")
    print(f"GRIDTEXTURES_TOTAL\\t{len(family)}")
    print(f"VALIDATION_COHORT_ROWS\\t{len(cohort)}")
    print(f"PRIOR_HOLDOUT_ROWS\\t{len(baseline)}")
    print("VALIDATION_PARTITION\\tfamily_ordinal_mod_5_eq_0")
    print("PRIOR_HOLDOUT_PARTITION\\tfamily_ordinal_mod_5_eq_1")
    print(f"VALIDATION_TAGS\\t{dict(tags)}")
    print(f"SELECTED_SAMPLES\\t{len(results)}")
    print(f"MAX_TABLE_BYTES\\t{MAX_TABLE_BYTES}")
    print(f"READ_STATUS\\t{dict(collections.Counter(item['status'].split(':')[0] for item in results))}")
    for item in results:
        print(
            f"SAMPLE\\tfamily_ordinal={item['family_ordinal']}\\tline={item['line']}"
            f"\\toffset=0x{item['offset']:x}\\ttag={item['tag']}\\tcount={item['count']}"
            f"\\ttable_bytes={item['table_bytes']}\\tcandidate_end=0x{item['offset'] + 4 + item['table_bytes']:x}"
            f"\\tstatus={item['status']}"
        )
        print(f"  MEMBER\\t{item['member']}")
        if item["sha256"]:
            print(f"  TABLE_SHA256\\t{item['sha256']}")
            print(f"  VALUES_U32_LE_LITERAL_ONLY\\t{item['values']}")
    print("LIMITATION\\tCandidate table end is not a physical member boundary.")
    print("LIMITATION\\tValues remain literal integers; never followed as pointers or offsets.")
    print("LIMITATION\\tNo decoding, decompression, extraction, or source writes.")
    print("DONE_READ_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
