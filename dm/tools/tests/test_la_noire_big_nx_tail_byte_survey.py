import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_tail_byte_survey.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_tail_byte_survey", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class BigNxTailByteSurveyTests(unittest.TestCase):
    def test_word_summary_counts_and_deltas(self):
        data = struct.pack("<4I", 1, 2, 2, 0)
        result = MODULE.summarize_words(data, 4, "<")
        self.assertEqual(result["count"], 4)
        self.assertEqual(result["unique"], 3)
        self.assertEqual(result["zero"], 1)
        self.assertEqual(result["increasing"], 1)
        self.assertEqual(result["decreasing"], 1)
        self.assertEqual(result["equal"], 1)

    def test_read_window_rejects_out_of_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = pathlib.Path(tmp) / "sample.bin"
            archive.write_bytes(b"0123456789")
            with archive.open("rb") as stream:
                self.assertEqual(MODULE.read_window(stream, 10, 2, 4), b"2345")
                with self.assertRaises(ValueError):
                    MODULE.read_window(stream, 10, 9, 2)

    def test_hexdump_uses_absolute_base(self):
        self.assertIn("0x120", MODULE.hexdump(b"AB", 0x120))

    def test_parse_int_accepts_hex_and_decimal(self):
        self.assertEqual(MODULE.parse_int("0x100"), 256)
        self.assertEqual(MODULE.parse_int("128"), 128)


if __name__ == "__main__":
    unittest.main()
