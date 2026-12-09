import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_ptm_structure_report.py"
SPEC = importlib.util.spec_from_file_location("la_noire_ptm_structure_report", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def header(main):
    return b"ptM#" + struct.pack("<II", 7, main)


def two_nonempty_blocks():
    # count 1 + u16 entry + u32 type 1 + count 1 + terminal u16 entry
    table = (
        struct.pack("<H", 1) + struct.pack("<H", 2)
        + struct.pack("<I", 1)
        + struct.pack("<H", 1) + struct.pack("<H", 4)
    )
    return header(12 + len(table)) + table


def zero_count_terminal():
    # count 1 + entry; type-0 footer; count 0 + 2-byte alignment
    table = (
        struct.pack("<H", 1) + struct.pack("<H", 2)
        + struct.pack("<I", 0)
        + struct.pack("<H", 0) + b"\x00\x00"
    )
    return header(12 + len(table)) + table


class PtmStructureReportTests(unittest.TestCase):
    def test_two_nonempty_blocks_report_footer_and_terminal(self):
        result = MODULE.inspect_structure(two_nonempty_blocks())
        self.assertEqual(len(result["blocks"]), 2)
        self.assertEqual(result["blocks"][0]["footer_type"], 1)
        self.assertEqual(result["blocks"][1]["count"], 1)
        self.assertTrue(result["blocks"][1]["terminal"])

    def test_zero_count_terminal_after_type_zero_footer(self):
        result = MODULE.inspect_structure(zero_count_terminal())
        self.assertEqual(len(result["blocks"]), 2)
        self.assertEqual(result["blocks"][0]["footer_type"], 0)
        final = result["blocks"][1]
        self.assertEqual(final["count"], 0)
        self.assertEqual(final["entries_start"], 0x16)
        self.assertEqual(final["entries_end"], 0x16)
        self.assertEqual(final["padding"], 2)
        self.assertTrue(final["terminal"])

    def test_nonempty_terminal_alignment_is_reported(self):
        # Header 12 + count 2 + one u16 entry = 16; already aligned.
        raw = header(16) + struct.pack("<HH", 1, 2)
        result = MODULE.inspect_structure(raw)
        final = result["blocks"][0]
        self.assertEqual(final["entries_end"], 16)
        self.assertEqual(final["padding"], 0)

    def test_rejects_bad_magic(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_structure(b"NOPE" + struct.pack("<II", 7, 12))

    def test_rejects_main_outside_data(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_structure(header(0x40))


if __name__ == "__main__":
    unittest.main()
