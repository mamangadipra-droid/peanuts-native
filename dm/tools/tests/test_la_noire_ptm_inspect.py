import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_ptm_inspect.py"
SPEC = importlib.util.spec_from_file_location("la_noire_ptm_inspect", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_minimal_ptm(main_block=12):
    return b"ptM#" + struct.pack("<II", 7, main_block)


def make_ptm_with_two_blocks():
    # Two blocks, each with one u16 entry. The first is followed by a u32
    # block type; the terminal block ends exactly at main_block.
    table = (
        struct.pack("<H", 1)
        + struct.pack("<H", 0x0012)
        + struct.pack("<I", 1)
        + struct.pack("<H", 1)
        + struct.pack("<H", 0x0024)
    )
    main_block = 12 + len(table)
    return b"ptM#" + struct.pack("<II", 7, main_block) + table + b"PAYLOAD"


class PtmHeaderInspectionTests(unittest.TestCase):
    def test_accepts_minimal_ptm_header(self):
        result = MODULE.inspect_ptm(make_minimal_ptm())
        self.assertEqual(result["version"], 7)
        self.assertEqual(result["main_block_offset"], 12)
        self.assertEqual(result["pointer_entries"], 0)
        self.assertEqual(result["table_bytes"], 0)

    def test_parses_two_blocks_without_following_targets(self):
        result = MODULE.inspect_ptm(make_ptm_with_two_blocks())
        self.assertEqual(result["pointer_block_count"], 2)
        self.assertEqual(result["pointer_entries"], 2)
        self.assertEqual(result["raw_16_entries"], 2)
        self.assertEqual(result["raw_32_entries"], 0)
        self.assertEqual(result["blocks"][0]["type"], 1)
        self.assertIsNone(result["blocks"][1]["type"])
        self.assertEqual(result["data_bytes_after_main_block"], len(b"PAYLOAD"))

    def test_counts_high_bit_u32_encoding(self):
        # Entry layout: count(u16), flagged u16 prefix (high bit set), the
        # complete u32 encoded value, then a block-type tag and empty terminal
        # block. The u32 read starts at the flagged prefix itself.
        flagged_entry = struct.pack("<I", 0x80000034)
        table = (
            struct.pack("<H", 1)
            + flagged_entry
            + struct.pack("<I", 1)
            + struct.pack("<H", 0)
        )
        main_block = 12 + len(table)
        data = b"ptM#" + struct.pack("<II", 7, main_block) + table + b"x"
        result = MODULE.inspect_ptm(data)
        self.assertEqual(result["raw_32_entries"], 1)
        self.assertEqual(result["raw_16_entries"], 0)
        self.assertEqual(result["blocks"][0]["entries"][0]["encoding"], "u32_high_bit")
        self.assertEqual(result["blocks"][0]["entries"][0]["raw"], 0x80000034)
        self.assertEqual(result["blocks"][0]["type"], 1)
        self.assertIsNone(result["blocks"][1]["type"])

    def test_rejects_wrong_magic(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"NOPE" + struct.pack("<II", 7, 12))

    def test_rejects_unsupported_version(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"ptM#" + struct.pack("<II", 8, 12))

    def test_rejects_main_pointer_outside_file(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"ptM#" + struct.pack("<II", 7, 64))

    def test_rejects_short_header(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"ptM#")

    def test_rejects_truncated_pointer_entries(self):
        data = b"ptM#" + struct.pack("<II", 7, 16) + struct.pack("<H", 2)
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(data)


if __name__ == "__main__":
    unittest.main()
