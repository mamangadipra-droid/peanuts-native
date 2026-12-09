import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_ptm_region_compare.py"
SPEC = importlib.util.spec_from_file_location("la_noire_ptm_region_compare", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PtmRegionCompareTests(unittest.TestCase):
    def test_zero_runs_preserve_absolute_coordinates(self):
        data = b"xx\x00\x00abc\x00"
        self.assertEqual(
            MODULE.zero_runs(data, 0, len(data)),
            [(2, 2), (7, 1)],
        )

    def test_repeated_words_are_little_endian_and_counted(self):
        data = bytes.fromhex("04 00 2c 00 04 00 2c 00")
        self.assertEqual(
            MODULE.repeated_words(data, 0, len(data), 2),
            [(4, 2), (44, 2)],
        )

    def test_repeated_motifs_are_raw_bytes(self):
        data = bytes.fromhex("04 00 2c 00 04 00 2c 00")
        self.assertEqual(
            MODULE.repeated_motifs(data, 0, len(data), 4),
            [("04 00 2c 00", 2)],
        )

    def test_rejects_invalid_region(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.bin"
            path.write_bytes(b"1234")
            with self.assertRaises(ValueError):
                MODULE.inspect_region(path, 0, 8, 2)

    def test_rejects_invalid_motif_size(self):
        with self.assertRaises(ValueError):
            MODULE.repeated_motifs(b"123456", 0, 6, 1)


if __name__ == "__main__":
    unittest.main()
