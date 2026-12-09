#!/usr/bin/env python3
"""Compare bounded gridtextures table samples as literal values only.

The input is a UTF-8 report emitted by la_noire_big_nx_gridtextures_table_probe.py.
Only SAMPLE identity and VALUES_U32_LE_LITERAL_ONLY rows are parsed. Values are
never treated as pointers, offsets, sizes, or physical member boundaries.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import pathlib
import re
import sys

SAMPLE_RE = re.compile(
    r"^SAMPLE[\t ]+(?:ordinal|family_ordinal)=(\d+)[\t ]+line=(\d+)[\t ]+offset=(0x[0-9a-fA-F]+)"
    r"[\t ]+tag=(\d+)[\t ]+count=(\d+)[\t ]+table_bytes=(\d+)"
    r"[\t ]+candidate_end=(0x[0-9a-fA-F]+)[\t ]+status=(\S+)$"
)
VALUES_RE = re.compile(r"^[\t ]+VALUES_U32_LE_LITERAL_ONLY[\t ]+\[(.*)\][\t ]*$")
HASH_RE = re.compile(r"^[\t ]+TABLE_SHA256[\t ]+([0-9a-f]{64})[\t ]*$")
MEMBER_RE = re.compile(r"^[\t ]+MEMBER[\t ]+(.+?)\s*$")


class ReportError(ValueError):
    pass


def parse_report(path: pathlib.Path) -> list[dict]:
    samples: list[dict] = []
    current: dict | None = None
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        for line_no, raw_line in enumerate(stream, 1):
            line = raw_line.rstrip("\r\n")
            # Termux-captured report currently contains literal backslash-t escapes
            # (sometimes with an extra escaped backslash) rather than actual tab bytes.
            line = line.replace("\\\\\\\\t", "\t").replace("\\\\t", "\t")
            match = SAMPLE_RE.match(line)
            if match:
                if current is not None:
                    samples.append(current)
                ordinal, sidecar_line, offset, tag, count, table_bytes, end, status = match.groups()
                current = {
                    "ordinal": int(ordinal),
                    "line": int(sidecar_line),
                    "offset": int(offset, 16),
                    "tag": int(tag),
                    "count": int(count),
                    "table_bytes": int(table_bytes),
                    "candidate_end": int(end, 16),
                    "status": status,
                    "member": None,
                    "sha256": None,
                    "values": None,
                    "report_line": line_no,
                }
                continue
            if current is None:
                continue
            member_match = MEMBER_RE.match(line)
            if member_match:
                current["member"] = member_match.group(1)
                continue
            hash_match = HASH_RE.match(line)
            if hash_match:
                current["sha256"] = hash_match.group(1)
                continue
            values_match = VALUES_RE.match(line)
            if values_match:
                literal = values_match.group(1).strip()
                if literal:
                    try:
                        values = [int(part.strip(), 10) for part in literal.split(",")]
                    except ValueError as exc:
                        raise ReportError(f"invalid literal value at report line {line_no}") from exc
                else:
                    values = []
                current["values"] = values
    if current is not None:
        samples.append(current)
    if not samples:
        raise ReportError("no SAMPLE records found")
    seen_ids = set()
    for sample in samples:
        identity = (sample["ordinal"], sample["line"], sample["offset"])
        if identity in seen_ids:
            raise ReportError(f"duplicate sample identity {identity}")
        seen_ids.add(identity)
        if sample["status"] != "READ_EXACT":
            raise ReportError(f"sample {identity} is not READ_EXACT: {sample['status']}")
        if not sample["member"] or not sample["sha256"] or sample["values"] is None:
            raise ReportError(f"sample {identity} is missing member/hash/literal values")
        if sample["count"] != len(sample["values"]):
            raise ReportError(
                f"sample {identity} count mismatch: header={sample['count']} values={len(sample['values'])}"
            )
        if sample["table_bytes"] != len(sample["values"]) * 4:
            raise ReportError(f"sample {identity} byte-count mismatch")
        if sample["candidate_end"] != sample["offset"] + 4 + sample["table_bytes"]:
            raise ReportError(f"sample {identity} candidate-end arithmetic mismatch")
        packed = b"".join(value.to_bytes(4, "little", signed=False) for value in sample["values"])
        computed = hashlib.sha256(packed).hexdigest()
        if computed != sample["sha256"]:
            raise ReportError(f"sample {identity} SHA-256 mismatch")
    return samples


def compare_samples(samples: list[dict]) -> dict:
    value_counts = collections.Counter()
    for sample in samples:
        value_counts.update(set(sample["values"]))
    presence = collections.Counter(
        sum(value in set(sample["values"]) for sample in samples)
        for value in value_counts
    )
    pairwise = []
    for index, left in enumerate(samples):
        left_set = set(left["values"])
        for right in samples[index + 1:]:
            right_set = set(right["values"])
            intersection = left_set & right_set
            union = left_set | right_set
            pairwise.append({
                "left": left["ordinal"],
                "right": right["ordinal"],
                "shared": len(intersection),
                "union": len(union),
                "jaccard": (len(intersection) / len(union)) if union else 1.0,
            })
    per_sample = []
    for sample in samples:
        values = sample["values"]
        duplicates = len(values) - len(set(values))
        nondecreasing = all(a <= b for a, b in zip(values, values[1:]))
        strictly_increasing = all(a < b for a, b in zip(values, values[1:]))
        per_sample.append({
            "ordinal": sample["ordinal"],
            "line": sample["line"],
            "offset": sample["offset"],
            "member": sample["member"],
            "count": sample["count"],
            "sha256": sample["sha256"],
            "unique": len(set(values)),
            "duplicates": duplicates,
            "nondecreasing": nondecreasing,
            "strictly_increasing": strictly_increasing,
            "first_values": values[:8],
            "last_values": values[-8:],
        })
    top_values = value_counts.most_common(40)
    return {
        "per_sample": per_sample,
        "distinct_values": len(value_counts),
        "presence_distribution": dict(sorted(presence.items())),
        "values_in_every_sample": sorted(
            value for value, appearances in value_counts.items() if appearances == len(samples)
        ),
        "top_values": top_values,
        "pairwise": pairwise,
    }


def render(samples: list[dict], report: dict) -> str:
    lines = [
        "LA_NOIRE_GRIDTEXTURES_LITERAL_TABLE_COMPARISON_READ_ONLY",
        f"SAMPLES\t{len(samples)}",
        f"DISTINCT_LITERAL_U32_VALUES\t{report['distinct_values']}",
        f"VALUE_PRESENCE_DISTRIBUTION\t{report['presence_distribution']}",
        f"VALUES_PRESENT_IN_ALL_SAMPLES\t{report['values_in_every_sample']}",
        f"TOP_VALUES_BY_SAMPLE_PRESENCE\t{report['top_values']}",
        "PER_SAMPLE",
    ]
    for item in report["per_sample"]:
        lines.append(
            "SAMPLE\tordinal={ordinal}\tline={line}\toffset=0x{offset:x}"
            "\tcount={count}\tunique={unique}\tduplicates={duplicates}"
            "\tnondecreasing={nondecreasing}\tstrictly_increasing={strictly_increasing}"
            "\tsha256={sha256}".format(**item)
        )
        lines.append(f"  MEMBER\t{item['member']}")
        lines.append(f"  FIRST8_LITERAL\t{item['first_values']}")
        lines.append(f"  LAST8_LITERAL\t{item['last_values']}")
    lines.append("PAIRWISE_SET_INTERSECTIONS")
    for item in report["pairwise"]:
        lines.append(
            f"PAIR\tleft={item['left']}\tright={item['right']}"
            f"\tshared={item['shared']}\tunion={item['union']}"
            f"\tjaccard={item['jaccard']:.6f}"
        )
    lines.extend([
        "LIMITATION\tAll u32 values are literal integers only.",
        "LIMITATION\tNo value is interpreted or followed as a pointer, offset, size, or address.",
        "LIMITATION\tSet overlap and ordering statistics do not establish table semantics or member boundaries.",
        "LIMITATION\tSource archive and sidecar are not opened; this tool reads only the saved probe report.",
        "DONE_READ_ONLY",
    ])
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=pathlib.Path, help="saved gridtextures 4 KiB probe report")
    parser.add_argument("--output", type=pathlib.Path, help="optional output text file")
    parser.add_argument("--expect-samples", type=int, default=12)
    args = parser.parse_args(argv)
    if not 1 <= args.expect_samples <= 24:
        parser.error("--expect-samples must be 1..24")
    try:
        report_path = args.report.expanduser()
        if not report_path.is_file():
            raise ReportError(f"report file does not exist: {report_path}")
        report_size = report_path.stat().st_size
        if report_size == 0:
            raise ReportError("report file is empty")
        with report_path.open("r", encoding="utf-8", errors="strict") as stream:
            preview = []
            sample_lines = []
            for line_no, raw_line in enumerate(stream, 1):
                line = raw_line.rstrip("\r\n")
                if len(preview) < 8:
                    preview.append(f"{line_no}: {line[:240]!r}")
                if "SAMPLE" in line:
                    sample_lines.append(f"{line_no}: {line[:320]!r}")
                    if len(sample_lines) >= 5:
                        break
        print(f"INPUT_REPORT\t{report_path}")
        print(f"INPUT_BYTES\t{report_size}")
        print(f"INPUT_PREVIEW\t{preview}")
        print(f"INPUT_SAMPLE_LINE_COUNT_AT_LEAST\t{len(sample_lines)}")
        print(f"INPUT_SAMPLE_LINES\t{sample_lines}")
        samples = parse_report(report_path)
        if len(samples) != args.expect_samples:
            raise ReportError(f"expected {args.expect_samples} samples, found {len(samples)}")
        result = render(samples, compare_samples(samples))
        if args.output:
            args.output.expanduser().write_text(result, encoding="utf-8")
        print(result, end="")
        return 0
    except (OSError, UnicodeError, ReportError, OverflowError) as exc:
        print(f"COMPARISON_REJECTED\t{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
