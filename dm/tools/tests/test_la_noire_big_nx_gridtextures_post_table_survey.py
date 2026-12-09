import importlib.util
import pathlib
import struct
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_gridtextures_post_table_survey.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_post_table_survey", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GridtexturesPostTableSurveyTests(unittest.TestCase):
    def test_post_window_is_exactly_after_candidate_table(self):
        header_and_table = struct.pack("<HH2I", 4, 2, 10, 20)
        post_bytes = bytes(range(32))
        data = header_and_table + post_bytes
        candidate = MODULE.TABLE.inspect_candidate(data)
        self.assertEqual(candidate["table_end"], len(header_and_table))
        item = MODULE.summarize_post(data, candidate["table_end"], 16)
        self.assertEqual(item["post"], post_bytes[:16])
        self.assertEqual(item["nonzero"], 16)

    def test_incomplete_post_window_rejected(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            MODULE.summarize_post(b"\x00" * 12, 8, 8)

    def test_negative_table_end_rejected(self):
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            MODULE.summarize_post(b"\x00" * 32, -1, 8)

    def test_table_end_beyond_data_rejected(self):
        with self.assertRaisesRegex(ValueError, "beyond"):
            MODULE.summarize_post(b"\x00" * 12, 13, 4)

    def test_zero_or_negative_post_window_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            MODULE.summarize_post(b"\x00" * 32, 8, 0)
        with self.assertRaisesRegex(ValueError, "positive"):
            MODULE.summarize_post(b"\x00" * 32, 8, -1)

    def test_hash_is_stable_for_identical_bytes(self):
        data = b"\x00" * 8 + b"ABCD" + b"\x01" * 28
        left = MODULE.summarize_post(data, 8, 16)
        right = MODULE.summarize_post(data, 8, 16)
        self.assertEqual(left["hash"], right["hash"])


if __name__ == "__main__":
    unittest.main()
