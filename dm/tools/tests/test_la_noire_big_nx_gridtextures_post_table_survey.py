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
        data = struct.pack("<HH2I", 4, 2, 10, 20) + bytes(range(32))
        item = MODULE.summarize_post(data, 12, 16)
        self.assertEqual(item["post"], bytes(range(12, 28)))
        self.assertEqual(item["nonzero"], 16)

    def test_incomplete_post_window_rejected(self):
        with self.assertRaises(ValueError):
            MODULE.summarize_post(b"\\x00" * 12, 8, 8)

    def test_hash_is_stable_for_identical_bytes(self):
        data = b"\\x00" * 8 + b"ABCD" + b"\\x01" * 28
        left = MODULE.summarize_post(data, 8, 16)
        right = MODULE.summarize_post(data, 8, 16)
        self.assertEqual(left["hash"], right["hash"])

if __name__ == "__main__":
    unittest.main()
