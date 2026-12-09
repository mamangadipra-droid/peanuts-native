import importlib.util
import struct
import unittest
import tempfile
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
    def test_summarizes_raw_values_without_semantic_interpretation(self):
        stats = MODULE.summarize_pointer_values([2, 2, 4, 126, 2, 2])
        self.assertEqual(stats["count"], 6)
        self.assertEqual(stats["unique"], 3)
        self.assertEqual(stats["duplicates"], 3)
        self.assertEqual(stats["top_values"][0], (2, 4))
        self.assertEqual(stats["adjacent_equal"], 2)
        self.assertEqual(stats["modulo_16"][2], 4)
        self.assertEqual(stats["modulo_16"][14], 1)
        self.assertEqual(stats["runs"], [(2, 2), (4, 1), (126, 1), (2, 2)])

    def test_summarizes_empty_raw_value_list(self):
        stats = MODULE.summarize_pointer_values([])
        self.assertEqual(stats["count"], 0)
        self.assertEqual(stats["unique"], 0)
        self.assertIsNone(stats["min"])
        self.assertEqual(stats["runs"], [])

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

    def test_decodes_high_bit_u32_entry_at_entry_offset(self):
        # The parser checks bit 15 of the first little-endian u16 at entry
        # offset. 0x8034 therefore encodes bytes 34 80; the following two
        # bytes complete the u32 value 0x12348034.
        encoded = struct.pack("<HH", 0x8034, 0x1234)
        self.assertEqual(
            MODULE.decode_pointer_entry(encoded, 0),
            (0x12348034, 4, "u32_high_bit"),
        )

    def test_decodes_plain_u16_entry_at_entry_offset(self):
        encoded = struct.pack("<H", 0x0034)
        self.assertEqual(
            MODULE.decode_pointer_entry(encoded, 0),
            (0x0034, 2, "u16_delta_candidate"),
        )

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


    def test_reads_ptm_from_fixed_archive_window(self):
        data = make_minimal_ptm() + b"bounded-window"
        result = MODULE.inspect_ptm(data)
        self.assertEqual(result["main_block_offset"], 12)
        self.assertEqual(result["file_size"], len(data))

    def test_rejects_main_pointer_beyond_fixed_window(self):
        data = b"ptM#" + struct.pack("<II", 7, 0x200)
        with self.assertRaisesRegex(MODULE.FormatError, "outside supplied sample"):
            MODULE.inspect_ptm(data)

    def test_rejects_archive_window_crossing_eof(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "archive.bin"
            archive.write_bytes(b"0123456789abcdef")
            with self.assertRaisesRegex(MODULE.FormatError, "crosses archive EOF"):
                MODULE.load_archive_window(archive, 12, 8)

    def test_loads_exact_fixed_archive_window(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "archive.bin"
            archive.write_bytes(b"0123456789abcdef")
            self.assertEqual(MODULE.load_archive_window(archive, 4, 8), b"456789ab")


    def test_accepts_four_byte_block_footer_with_short_terminal_gap(self):
        # One u16 entry plus two bytes alignment, then a 4-byte block type,
        # followed by a terminal count. The old +6 guard rejected this even
        # though the required u32 footer and next u16 count are fully present.
        table = (
            struct.pack("<H", 1)
            + struct.pack("<H", 0x0012)
            + b"\x00\x00"
            + struct.pack("<I", 0x12345678)
            + struct.pack("<H", 0)
        )
        # The next block count must be followed by another valid terminal
        # block count; both counts are within the declared pointer table.
        table += struct.pack("<H", 0)
        main_block = 12 + len(table)
        data = b"ptM#" + struct.pack("<II", 7, main_block) + table
        result = MODULE.inspect_ptm(data)
        self.assertEqual(result["pointer_block_count"], 3)
        self.assertEqual(result["pointer_entries"], 1)
        self.assertEqual(result["blocks"][0]["type"], 0x12345678)
        self.assertIsNone(result["blocks"][2]["type"])

    def test_rejects_missing_next_block_count_after_footer(self):
        # A footer can be read, but main_block leaves only one byte for the
        # next count. Put one byte after the u32 footer so the count read
        # fails specifically on the declared table boundary.
        table = (
            struct.pack("<H", 1)
            + struct.pack("<H", 0x0012)
            + b"\x00\x00"
            + struct.pack("<I", 0x12345678)
            + b"\x00"
        )
        main_block = 12 + len(table)
        data = b"ptM#" + struct.pack("<II", 7, main_block) + table
        with self.assertRaisesRegex(MODULE.FormatError, "partial next block count"):
            MODULE.inspect_ptm(data)


if __name__ == "__main__":
    unittest.main()
