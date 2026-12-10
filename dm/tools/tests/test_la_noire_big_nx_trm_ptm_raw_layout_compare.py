"""Synthetic safety tests for the read-only TRM/PTM raw layout comparator."""
import pathlib
import struct
import tempfile
import unittest

from scripts.la_noire_big_nx_trm_ptm_raw_layout_compare import (
    LayoutError, compare, inspect_sample,
)


def make_member(*, ptm=True):
    data = bytearray(0x100)
    data[:4] = b"trM#"
    struct.pack_into("<IIIII", data, 4, 1, 0x40, 0x80, 0, 0)
    if ptm:
        data[0x30:0x3C] = b"ptM#" + struct.pack("<II", 7, 0x20)
    data[0x60:0x64] = b"TAG0"
    data[0x68:0x6C] = b"SDKV"
    data[0x70:0x74] = b"DATA"
    return bytes(data)


class RawLayoutCompareTests(unittest.TestCase):
    def test_reports_raw_trm_ptm_and_tags_without_following(self):
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "member.bin"
            path.write_bytes(make_member())
            report = inspect_sample(path, context_bytes=4)
            self.assertEqual(report["trm_header"]["version"], 1)
            self.assertEqual(report["trm_header"]["entry_count_u32_le"], 0)
            ptm = report["ptm_candidate_headers"][0]
            self.assertEqual(ptm["offset"], 0x30)
            self.assertEqual(ptm["version_u32_le"], 7)
            self.assertEqual(ptm["main_offset_u32_le"], 0x20)
            self.assertEqual(len(report["tag_occurrences"]), 4)

    def test_rejects_missing_trm_magic(self):
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "bad.bin"
            path.write_bytes(b"NOPE" + b"\0" * 64)
            with self.assertRaises(LayoutError):
                inspect_sample(path, context_bytes=0)

    def test_rejects_non_v1(self):
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "bad.bin"
            data = bytearray(make_member())
            struct.pack_into("<I", data, 4, 2)
            path.write_bytes(data)
            with self.assertRaises(LayoutError):
                inspect_sample(path, context_bytes=0)

    def test_rejects_truncated_trm_header(self):
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "short.bin"
            path.write_bytes(b"trM#" + b"\0" * 12)
            with self.assertRaises(LayoutError):
                inspect_sample(path, context_bytes=0)

    def test_rejects_declared_entry_table_beyond_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = pathlib.Path(temp) / "bad.bin"
            data = bytearray(make_member(ptm=False))
            struct.pack_into("<I", data, 20, 100)
            path.write_bytes(data)
            with self.assertRaises(LayoutError):
                inspect_sample(path, context_bytes=0)

    def test_rejects_aggregate_and_duplicate_caps(self):
        with tempfile.TemporaryDirectory() as temp:
            a = pathlib.Path(temp) / "a.bin"
            b = pathlib.Path(temp) / "b.bin"
            a.write_bytes(make_member(ptm=False))
            b.write_bytes(make_member(ptm=False))
            with self.assertRaises(LayoutError):
                compare([a, b], context_bytes=0, max_files=4,
                        max_file_bytes=0x200, max_total_bytes=0x180)
            with self.assertRaises(LayoutError):
                compare([a, a], context_bytes=0, max_files=4,
                        max_file_bytes=0x200, max_total_bytes=0x400)


if __name__ == "__main__":
    unittest.main()
