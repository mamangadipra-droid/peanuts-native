"""Synthetic safety tests for the bounded embedded TRM v1 validator."""
import pathlib
import struct
import tempfile
import unittest

from scripts.la_noire_big_nx_trm_v1_inspect import TRMError, inspect_member, parse_trm_v1


def make_trm(entries=(), *, size1=0x40, size2=0x40):
    count = len(entries)
    table_end = 0x18 + count * 0x0C
    payload_start = (table_end + 0x0F) & ~0x0F
    data = bytearray(payload_start + 0x80)
    data[:4] = b"trM#"
    struct.pack_into("<IIIII", data, 4, 1, size1, size2, 0, count)
    for index, (name_hash, payload, stored_offset) in enumerate(entries):
        struct.pack_into("<III", data, 0x18 + index * 0x0C,
                         name_hash, len(payload), stored_offset)
        resolved = (stored_offset if stored_offset % 0x10 == 0
                    else (size1 + stored_offset) & ~0x0F)
        if resolved + len(payload) > len(data):
            data.extend(b"\x00" * (resolved + len(payload) - len(data)))
        data[resolved:resolved + len(payload)] = payload
    return bytes(data)


class TRMV1InspectTests(unittest.TestCase):
    def test_valid_aligned_entry(self):
        manifest = parse_trm_v1(make_trm([(0x1234, b"DATA", 0x40)]))
        self.assertEqual(manifest.entry_count, 1)
        self.assertEqual(manifest.entries[0].resolved_offset, 0x40)
        self.assertEqual(manifest.entries[0].end_offset, 0x44)

    def test_valid_relative_entry_aligns_down(self):
        manifest = parse_trm_v1(make_trm([(0x5678, b"DATA", 0x13)], size1=0x80))
        self.assertEqual(manifest.entries[0].resolved_offset, 0x90)

    def test_rejects_bad_version_and_padding(self):
        data = bytearray(make_trm())
        struct.pack_into("<I", data, 4, 2)
        with self.assertRaises(TRMError):
            parse_trm_v1(bytes(data))
        data = bytearray(make_trm())
        struct.pack_into("<I", data, 16, 1)
        with self.assertRaises(TRMError):
            parse_trm_v1(bytes(data))

    def test_rejects_truncated_table_and_entry_extent(self):
        with self.assertRaises(TRMError):
            parse_trm_v1(b"trM#" + b"\x01" * 20)
        data = bytearray(make_trm([(1, b"X", 0x40)]))
        struct.pack_into("<I", data, 0x18 + 4, 0x1000)
        with self.assertRaises(TRMError):
            parse_trm_v1(bytes(data))

    def test_rejects_overlapping_entries(self):
        # Two intact table records point to overlapping member ranges:
        # [0x40, 0x48) and [0x44, 0x47). Build bytes directly so payload
        # writes cannot overwrite the second table record.
        raw = bytearray(0x80)
        raw[:4] = b"trM#"
        struct.pack_into("<IIIII", raw, 4, 1, 0x40, 0x40, 0, 2)
        struct.pack_into("<III", raw, 0x18, 1, 0x08, 0x40)
        struct.pack_into("<III", raw, 0x24, 2, 0x03, 0x44)
        with self.assertRaises(TRMError):
            parse_trm_v1(bytes(raw))

    def test_rejects_table_intersection(self):
        # Count=1 means the entry table spans [0x18, 0x24).
        # The member entry points to [0x10, 0x20), which overlaps it.
        raw = bytearray(0x80)
        raw[:4] = b"trM#"
        struct.pack_into("<IIIII", raw, 4, 1, 0x40, 0x40, 0, 1)
        struct.pack_into("<III", raw, 0x18, 1, 0x10, 0x10)
        with self.assertRaises(TRMError):
            parse_trm_v1(bytes(raw))

    def test_member_reader_is_bounded_and_source_read_only(self):
        member = make_trm([(7, b"ABCD", 0x40)])
        with tempfile.TemporaryDirectory() as temp:
            archive = pathlib.Path(temp) / "fixture.big.nx"
            archive.write_bytes(b"PREFIX!" + member + b"TAIL")
            before = archive.read_bytes()
            report = inspect_member(archive, offset=7, packed_size=len(member), max_member_size=4096)
            self.assertEqual(report["member_offset"], 7)
            self.assertEqual(report["manifest"]["entry_count"], 1)
            self.assertEqual(archive.read_bytes(), before)

    def test_rejects_member_extent_and_size_cap(self):
        member = make_trm()
        with tempfile.TemporaryDirectory() as temp:
            archive = pathlib.Path(temp) / "fixture.big.nx"
            archive.write_bytes(member)
            with self.assertRaises(TRMError):
                inspect_member(archive, offset=1, packed_size=len(member))
            with self.assertRaises(TRMError):
                inspect_member(archive, offset=0, packed_size=len(member), max_member_size=24)


if __name__ == "__main__":
    unittest.main()
