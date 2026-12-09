import importlib.util
import pathlib
import struct
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_gridtextures_table_hypothesis.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_table_hypothesis", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GridtexturesTableHypothesisTests(unittest.TestCase):
    def test_count_prefixed_u32_table_boundary(self):
        data = struct.pack("<HH3I", 4, 3, 0x100, 0x200, 0x300) + b"NEXT"
        item = MODULE.inspect_candidate(data)
        self.assertTrue(item["bounded"])
        self.assertEqual(item["table_end"], 16)
        self.assertEqual(item["values"], (0x100, 0x200, 0x300))
        self.assertTrue(item["strict"])
        self.assertEqual(item["post"], b"NEXT")

    def test_duplicate_values_are_reported_not_rejected(self):
        data = struct.pack("<HH3I", 4, 3, 10, 10, 20) + b"tail"
        item = MODULE.inspect_candidate(data)
        self.assertTrue(item["bounded"])
        self.assertEqual(item["duplicates"], 1)
        self.assertTrue(item["ascending"])

    def test_table_larger_than_window_is_not_read(self):
        data = struct.pack("<HH", 4, 100) + b"\0" * 8
        item = MODULE.inspect_candidate(data)
        self.assertFalse(item["bounded"])
        self.assertEqual(item["reason"], "table exceeds supplied window")

    def test_safety_cap_rejects_excessive_count(self):
        data = struct.pack("<HH", 4, MODULE.MAX_COUNT + 1)
        item = MODULE.inspect_candidate(data)
        self.assertFalse(item["bounded"])
        self.assertIn("safety cap", item["reason"])


if __name__ == "__main__":
    unittest.main()
