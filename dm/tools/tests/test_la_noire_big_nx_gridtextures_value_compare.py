import hashlib
import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_gridtextures_value_compare.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_gridtextures_value_compare", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def build_report(samples):
    lines = ["LA_NOIRE_GRIDTEXTURES_CANDIDATE_TABLE_BOUNDED_READ_ONLY"]
    for sample in samples:
        values = sample["values"]
        raw = b"".join(v.to_bytes(4, "little") for v in values)
        offset = sample.get("offset", 0x1000 + sample["ordinal"] * 0x100)
        count = sample.get("count", len(values))
        table_bytes = sample.get("table_bytes", count * 4)
        end = sample.get("candidate_end", offset + 4 + table_bytes)
        member = sample.get("member", "gridtextures/sample.chunk.nx")
        status = sample.get("status", "READ_EXACT")
        digest = sample.get("sha256", hashlib.sha256(raw).hexdigest())
        lines.extend([
            f"SAMPLE ordinal={sample['ordinal']} line={100 + sample['ordinal']} "
            f"offset=0x{offset:x} tag=4 count={count} table_bytes={table_bytes} "
            f"candidate_end=0x{end:x} status={status}",
            f"  MEMBER\t{member}",
            f"  TABLE_SHA256\t{digest}",
            f"  VALUES_U32_LE_LITERAL_ONLY\t{values}",
        ])
    return "\n".join(lines) + "\n"


class GridtexturesValueCompareTests(unittest.TestCase):
    def sample(self, ordinal, values):
        return {"ordinal": ordinal, "values": values}

    def parse(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "probe.txt"
            path.write_text(text, encoding="utf-8")
            return MODULE.parse_report(path)

    def test_parses_report_and_verifies_raw_table_sha256(self):
        samples = [self.sample(0, [3, 5, 7]), self.sample(1, [5, 7, 9])]
        parsed = self.parse(build_report(samples))
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["sha256"], hashlib.sha256(b"".join(v.to_bytes(4, "little") for v in [3,5,7])).hexdigest())


    def test_parses_validation_probe_family_ordinal_format(self):
        sample = self.sample(17, [101, 202, 303])
        report = build_report([sample]).replace("SAMPLE ordinal=17", "SAMPLE family_ordinal=17")
        parsed = self.parse(report)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["ordinal"], 17)
        self.assertEqual(parsed[0]["values"], [101, 202, 303])


    def test_parses_validation_probe_tab_delimited_sample_line(self):
        sample = self.sample(335, [1241843510, 1562482091])
        report = build_report([sample]).replace(
            "SAMPLE ordinal=335", "SAMPLE\tfamily_ordinal=335"
        )
        parsed = self.parse(report)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["ordinal"], 335)
        self.assertEqual(parsed[0]["values"], [1241843510, 1562482091])


    def test_parses_validation_probe_emitted_record(self):
        report = "\n".join([
            "LA_NOIRE_GRIDTEXTURES_DISJOINT_VALIDATION_READ_ONLY",
            "ARCHIVE_BYTES\t8472138912",
            "SIDECAR_ROWS\t7722",
            "GRIDTEXTURES_TOTAL\t349",
            "VALIDATION_COHORT_ROWS\t70",
            "PRIOR_HOLDOUT_ROWS\t70",
            "VALIDATION_PARTITION\tfamily_ordinal_mod_5_eq_0",
            "PRIOR_HOLDOUT_PARTITION\tfamily_ordinal_mod_5_eq_1",
            "VALIDATION_TAGS\t{4: 70}",
            "SELECTED_SAMPLES\t1",
            "MAX_TABLE_BYTES\t4096",
            "READ_STATUS\t{'READ_EXACT': 1}",
            "SAMPLE\tfamily_ordinal=335\tline=6634\toffset=0x1b534ce50\ttag=4\tcount=2\ttable_bytes=8\tcandidate_end=0x1b534ce5c\tstatus=READ_EXACT",
            "  MEMBER\tintermediate/chunks/populated/gridtextures/0001/000d.gridtextures.chunk.nx",
            "  TABLE_SHA256\t4c3e66d1d5e12f9164d99a3b11b8149a45acfb59fd63369d0531a7f0889f3606",
            "  VALUES_U32_LE_LITERAL_ONLY\t[1241843510, 1562482091]",
            "LIMITATION\tCandidate table end is not a physical member boundary.",
            "LIMITATION\tValues remain literal integers; never followed as pointers or offsets.",
            "LIMITATION\tNo decoding, decompression, extraction, or source writes.",
            "DONE_READ_ONLY",
            "",
        ])
        parsed = self.parse(report)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["ordinal"], 335)
        self.assertEqual(parsed[0]["line"], 6634)
        self.assertEqual(parsed[0]["offset"], 0x1b534ce50)
        self.assertEqual(parsed[0]["member"], "intermediate/chunks/populated/gridtextures/0001/000d.gridtextures.chunk.nx")
        self.assertEqual(parsed[0]["values"], [1241843510, 1562482091])
        self.assertEqual(parsed[0]["sha256"], "4c3e66d1d5e12f9164d99a3b11b8149a45acfb59fd63369d0531a7f0889f3606")


    def test_sample_parser_accepts_the_actual_probe_line(self):
        import re

        line = (
            "SAMPLE\tfamily_ordinal=335\tline=6634\toffset=0x1b534ce50"
            "\ttag=4\tcount=2\ttable_bytes=8\tcandidate_end=0x1b534ce5c"
            "\tstatus=READ_EXACT"
        )
        match = MODULE.SAMPLE_RE.match(line)
        self.assertIsNotNone(match)
        self.assertEqual(match.groups(), (
            "335", "6634", "0x1b534ce50", "4", "2", "8",
            "0x1b534ce5c", "READ_EXACT",
        ))

    def test_parses_literal_backslash_tab_report_from_termux(self):
        sample_values = [1241843510, 1562482091]
        digest = hashlib.sha256(
            b"".join(value.to_bytes(4, "little") for value in sample_values)
        ).hexdigest()
        escaped_tab = "\\\\" + "t"
        report = "\n".join([
            "LA_NOIRE_GRIDTEXTURES_DISJOINT_VALIDATION_READ_ONLY",
            "ARCHIVE_BYTES" + escaped_tab + "8472138912",
            "SAMPLE" + escaped_tab + "family_ordinal=335" + escaped_tab
            + "line=6634" + escaped_tab + "offset=0x1b534ce50" + escaped_tab
            + "tag=4" + escaped_tab + "count=2" + escaped_tab
            + "table_bytes=8" + escaped_tab + "candidate_end=0x1b534ce5c"
            + escaped_tab + "status=READ_EXACT",
            "  MEMBER" + escaped_tab
            + "intermediate/chunks/populated/gridtextures/0001/000d.gridtextures.chunk.nx",
            "  TABLE_SHA256" + escaped_tab + digest,
            "  VALUES_U32_LE_LITERAL_ONLY" + escaped_tab + str(sample_values),
            "LIMITATION" + escaped_tab + "No decoding or extraction.",
            "DONE_READ_ONLY",
            "",
        ])
        self.assertIn(escaped_tab, report)
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "probe.txt"
            path.write_text(report, encoding="utf-8")
            raw = path.read_text(encoding="utf-8")
            self.assertIn(escaped_tab, raw)
            parsed = MODULE.parse_report(path)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["ordinal"], 335)
        self.assertEqual(parsed[0]["line"], 6634)
        self.assertEqual(parsed[0]["offset"], 0x1b534ce50)
        self.assertEqual(parsed[0]["values"], sample_values)
        self.assertEqual(parsed[0]["sha256"], digest)

    def test_pairwise_intersections_and_presence(self):
        samples = [self.sample(0, [1, 2, 2, 3]), self.sample(1, [2, 3, 4])]
        parsed = self.parse(build_report(samples))
        result = MODULE.compare_samples(parsed)
        self.assertEqual(result["distinct_values"], 4)
        self.assertEqual(result["values_in_every_sample"], [2, 3])
        self.assertEqual(result["pairwise"][0]["shared"], 2)
        self.assertAlmostEqual(result["pairwise"][0]["jaccard"], 0.5)

    def test_duplicate_and_sortedness_metrics(self):
        parsed = self.parse(build_report([self.sample(0, [1, 2, 2, 3])]))
        result = MODULE.compare_samples(parsed)["per_sample"][0]
        self.assertEqual(result["duplicates"], 1)
        self.assertTrue(result["nondecreasing"])
        self.assertFalse(result["strictly_increasing"])

    def test_rejects_tampered_sha256(self):
        text = build_report([self.sample(0, [11, 13])]).replace(
            hashlib.sha256((11).to_bytes(4, "little") + (13).to_bytes(4, "little")).hexdigest(),
            "0" * 64,
        )
        with self.assertRaises(MODULE.ReportError):
            self.parse(text)

    def test_rejects_count_values_mismatch(self):
        text = build_report([self.sample(0, [11, 13])]).replace("count=2 table_bytes=8", "count=3 table_bytes=8")
        with self.assertRaises(MODULE.ReportError):
            self.parse(text)

    def test_rejects_duplicate_sample_identity(self):
        sample = self.sample(0, [2])
        with self.assertRaises(MODULE.ReportError):
            self.parse(build_report([sample, sample]))


if __name__ == "__main__":
    unittest.main()
