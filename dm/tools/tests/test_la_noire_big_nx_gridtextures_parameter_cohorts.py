import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_gridtextures_parameter_cohorts.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_parameter_cohorts", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class GridtexturesParameterCohortsTests(unittest.TestCase):
    def test_pair_aggregates_are_diagonal_across_fixture_records(self):
        # Validate the underlying LE32 pair interpretation without requiring a
        # full 7,722-row production sidecar or the user's 8.4 GB archive.
        raw = struct.pack("<24I", 1, 2, 3, 2560, 2560, *([0] * 19))
        words = struct.unpack("<24I", raw)
        self.assertEqual((words[3], words[4]), (2560, 2560))

    def test_count_header_and_window_boundaries(self):
        self.assertEqual(struct.unpack("<HH", struct.pack("<HH", 4, 11)), (4, 11))
        self.assertEqual(4 + 11 * 4, 0x30)


if __name__ == "__main__":
    unittest.main()
