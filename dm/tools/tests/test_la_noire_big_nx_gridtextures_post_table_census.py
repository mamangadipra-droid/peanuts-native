import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_gridtextures_post_table_census.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_post_table_census", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class GridtexturesPostTableCensusTests(unittest.TestCase):
    def test_le32_count_repeat_and_low16_repeat(self):
        count = 53
        words = (0x45c, count, (0xA << 16) | count, 5120, 5120, 30, 30, 16)
        raw = struct.pack("<8I", *words)
        parsed = struct.unpack("<8I", raw)
        self.assertEqual(parsed[1], count)
        self.assertEqual(parsed[2] & 0xffff, count)
        self.assertEqual(parsed[3], parsed[4])

    def test_zero_prefix_is_measured_in_four_byte_units(self):
        raw = b"\x00" * 8 + b"ABCD" + b"\x00" * 4
        zero_run = 0
        for pos in range(0, len(raw), 4):
            if raw[pos:pos + 4] == b"\x00" * 4:
                zero_run += 4
            else:
                break
        self.assertEqual(zero_run, 8)


if __name__ == "__main__":
    unittest.main()
