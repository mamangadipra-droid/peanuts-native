import importlib.util
import pathlib
import struct
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_gridtextures_table_hypothesis.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_table_hypothesis", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class GridtexturesTableHypothesisTests(unittest.TestCase):
    def test_candidate_table_exact_boundary(self):
        data = struct.pack("<HH3I", 4, 3, 10, 20, 30) + b"NEXT"
        item = MODULE.inspect_candidate(data)
        self.assertTrue(item["bounded"])
        self.assertEqual(item["table_end"], 16)
        self.assertTrue(item["strict"])
        self.assertEqual(item["post"], b"NEXT")

    def test_duplicates_are_reported(self):
        data = struct.pack("<HH3I", 4, 3, 10, 10, 30)
        item = MODULE.inspect_candidate(data)
        self.assertTrue(item["bounded"])
        self.assertEqual(item["duplicates"], 1)
        self.assertTrue(item["ascending"])
        self.assertFalse(item["strict"])

    def test_table_window_overflow_is_bounded(self):
        data = struct.pack("<HH", 4, 3) + struct.pack("<I", 10)
        item = MODULE.inspect_candidate(data)
        self.assertFalse(item["bounded"])
        self.assertEqual(item["reason"], "table exceeds supplied window")

    def test_configured_count_cap_is_applied(self):
        data = struct.pack("<HH2I", 4, 2, 10, 20)
        self.assertTrue(MODULE.inspect_candidate(data, max_count=2)["bounded"])
        item = MODULE.inspect_candidate(data, max_count=1)
        self.assertFalse(item["bounded"])
        self.assertEqual(item["reason"], "count exceeds safety cap")

if __name__ == "__main__":
    unittest.main()
