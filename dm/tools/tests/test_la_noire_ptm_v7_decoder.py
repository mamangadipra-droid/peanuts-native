import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_ptm_v7_decoder.py"
SPEC = importlib.util.spec_from_file_location("la_noire_ptm_v7_decoder", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def ptm(data):
    return b"ptM#" + struct.pack("<II", 7, 12 + len(data)) + data


class PtmV7ReaderTests(unittest.TestCase):
    def test_empty_terminal_table(self):
        parsed = MODULE.inspect_ptm_v7(ptm(b"\x00\x00"))
        self.assertEqual(parsed["version"], 7)
        self.assertEqual(parsed["total_entries"], 0)
        self.assertEqual(parsed["block_count"], 1)

    def test_multi_block_cursor_layout(self):
        # First block: count=1, one u16 entry, u32 footer=1.
        # Second terminal block: count=1, one u16 entry.
        raw = (
            struct.pack("<HHIHH", 1, 2, 1, 1, 4)
        )
        parsed = MODULE.inspect_ptm_v7(ptm(raw))
        self.assertEqual(parsed["block_count"], 2)
        self.assertEqual(parsed["blocks"][0]["footer_u32"], 1)
        self.assertTrue(parsed["blocks"][1]["terminal"])

    def test_wide_entry_is_bounded(self):
        # Prefix high bit selects a four-byte entry.
        raw = struct.pack("<HHI", 1, 0x8001, 0x12345678)
        parsed = MODULE.inspect_ptm_v7(ptm(raw))
        self.assertEqual(parsed["total_entries"], 1)
        self.assertEqual(parsed["blocks"][0]["entries"][0]["width"], 4)

    def test_reject_bad_magic_and_version(self):
        with self.assertRaises(MODULE.DecodeError):
            MODULE.inspect_ptm_v7(b"NOPE" + struct.pack("<II", 7, 12))
        with self.assertRaises(MODULE.DecodeError):
            MODULE.inspect_ptm_v7(b"ptM#" + struct.pack("<II", 8, 12))

    def test_main_field_is_never_reported_as_member_size(self):\n        parsed = MODULE.inspect_ptm_v7(ptm(b"\\x00\\x00"))\n        self.assertEqual(parsed["main_offset_semantics"], "UNPROVEN_CURSOR_TABLE_DELIMITER_ONLY")\n        self.assertNotIn("member_size", parsed)\n        self.assertNotIn("payload_size", parsed)\n\n    def test_main_field_is_never_reported_as_member_size(self):\n        parsed = MODULE.inspect_ptm_v7(ptm(b"\\x00\\x00"))\n        self.assertEqual(parsed["main_offset_semantics"], "UNPROVEN_CURSOR_TABLE_DELIMITER_ONLY")\n        self.assertNotIn("member_size", parsed)\n        self.assertNotIn("payload_size", parsed)\n\n    def test_reject_main_outside_window(self):
        with self.assertRaises(MODULE.DecodeError):
            MODULE.inspect_ptm_v7(b"ptM#" + struct.pack("<II", 7, 64))

    def test_reject_truncated_header_and_window_cap(self):
        with self.assertRaises(MODULE.DecodeError):
            MODULE.inspect_ptm_v7(b"ptM#")
        with self.assertRaises(MODULE.DecodeError):
            MODULE.inspect_ptm_v7(b"ptM#" + struct.pack("<II", 7, 12), max_window=8)

    def test_strict_sidecar_parser_and_fixed_window_index_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "sample.big.nx"
            sidecar = root / "sample.big.nx.offsets.txt"
            archive.write_bytes(ptm(b"\x00\x00") + b"TRAILER")
            sidecar.write_text(
                "0 :  : item_a.ptm\n"
                "19 : parent : item_b.chunk.nx\n", encoding="utf-8"
            )
            rows = MODULE.parse_sidecar(sidecar)
            self.assertEqual([r["offset"] for r in rows], [0, 19])
            result = MODULE.probe_indexed_headers(archive, sidecar, read_bytes=8)
            self.assertEqual(result["sidecar_rows"], 2)
            self.assertEqual(result["candidate_counts"]["ptM#"], 1)


if __name__ == "__main__":
    unittest.main()
