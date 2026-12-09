import importlib.util
import pathlib
import struct
import tempfile
import unittest
from collections import defaultdict

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_tail_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_tail_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TailProbeHelpersTests(unittest.TestCase):
    def test_load_rows_uses_repository_parser_and_keeps_single_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sidecar = root / "sample.offsets.txt"
            lines = []
            for i in range(7722):
                lines.append(f"{i * 16} : : member/{i}.chunk.nx")
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            rows = MODULE.load_rows(sidecar, 7722 * 16 + 1)
            self.assertEqual(len(rows), 7722)
            self.assertEqual(rows[0][0], 0)
            self.assertEqual(rows[-1][0], 7721 * 16)

    def test_load_rows_rejects_duplicate_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sidecar = root / "bad.offsets.txt"
            lines = ["0 : : first.chunk.nx"]
            lines.extend(f"{i} : : member/{i}.chunk.nx" for i in range(1, 7721))
            lines.append("1 : : duplicate.chunk.nx")
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 10000)

    def test_load_rows_rejects_offsets_outside_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sidecar = root / "bad.offsets.txt"
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7722)]
            lines[-1] = "99999 : : outside.chunk.nx"
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 50000)



    def test_probe_contains_alignment_sweep(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("for alignment in range(stride):", source)
        self.assertIn("alignment=0x{alignment:x}", source)

# Load the record profiler as a sibling helper, independent of the archive.
PROFILE_SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_record_profile.py"
PROFILE_SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_record_profile", PROFILE_SCRIPT)
PROFILE_MODULE = importlib.util.module_from_spec(PROFILE_SPEC)
PROFILE_SPEC.loader.exec_module(PROFILE_MODULE)


class RecordProfileTests(unittest.TestCase):
    def test_sidecar_reader_checks_full_census_and_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sidecar = root / "sample.offsets.txt"
            sidecar.write_text(
                "\n".join(f"{i * 16} : : member/{i}.chunk.nx" for i in range(7722)) + "\n",
                encoding="utf-8",
            )
            rows = PROFILE_MODULE.load_sidecar(sidecar, 7722 * 16 + 1)
            self.assertEqual(len(rows), 7722)
            self.assertEqual(rows[0][0], 0)
            self.assertEqual(rows[-1][0], 7721 * 16)

    def test_word4_span_summary_counts_boolean_fields_not_byte_values(self):
        spans = [
            PROFILE_MODULE.Word4Span(
                "populated", "physics", 0x400000, True, True, False,
                0x1000, 0x401000, 0x402000, True, False, 0x405000,
            ),
            PROFILE_MODULE.Word4Span(
                "populated", "scenecell", 0x900000, False, False, True,
                0x2000, 0x902000, 0x902000, False, True, 0x910000,
            ),
        ]
        self.assertEqual(
            PROFILE_MODULE.summarize_word4_spans(spans),
            {
                "archive_bounded": 1,
                "before_global": 1,
                "exact_global": 1,
                "before_container": 1,
                "exact_container": 1,
            },
        )

    def test_word4_span_summary_counts_boolean_fields_not_byte_values(self):
        spans = [
            PROFILE_MODULE.Word4Span(
                "populated", "physics", 0x400000, True, True, False,
                0x1000, 0x401000, 0x402000, True, False, 0x405000,
            ),
            PROFILE_MODULE.Word4Span(
                "populated", "scenecell", 0x900000, False, False, True,
                0x2000, 0x902000, 0x902000, False, True, 0x910000,
            ),
        ]
        self.assertEqual(
            PROFILE_MODULE.summarize_word4_spans(spans),
            {
                "archive_bounded": 1,
                "before_global": 1,
                "exact_global": 1,
                "before_container": 1,
                "exact_container": 1,
            },
        )

    def test_profile_script_iterates_five_words_and_reports_order_checks(self):
        source = PROFILE_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("for index in range(5):", source)
        self.assertIn("values = [r[1][index] for r in records]", source)
        self.assertIn("MATCH_TARGETS_STRICTLY_INCREASING", source)
        self.assertIn("DUPLICATE_MATCHES", source)
        self.assertIn("WORD4_ARCHIVE_BOUNDED", source)
        self.assertIn("WORD4_ENDS_BEFORE_NEXT_INDEXED_OFFSET", source)
        self.assertIn("WORD4_ENDS_BEFORE_NEXT_SAME_CONTAINER_CLASS_OFFSET", source)
        self.assertIn("category_offsets", source)
        self.assertIn("member_category", source)
        self.assertIn("container_class", source)
        self.assertIn("span_categories", source)


if __name__ == "__main__":
    unittest.main()
