"""Synthetic safety tests for the bounded embedded TRM v1 validator."""
import pathlib
import struct
import tempfile
import unittest

from scripts.la_noire_big_nx_trm_v1_inspect import TRMError, inspect_member, parse_trm_v1


def make_trm(entries=(), *, size1=0x40, size2=0x40):
    count = len(entries)
    # Put payload storage at the first aligned boundary after the entry table.
    table_end = 0x18 + count * 0x0C
    payload_start = (table_end + 0x0F) & ~0x0F
    data = bytearray(payload_start + 0x80)
    data[:4] = b"trM#"
    struct.pack_into("<IIIII", data, 4, 1, size1, size2, 0, count)
    for index, (name_hash, payload, stored_offset) in enumerate(entries):
        struct.pack_into("<III", data, 0x18 + index * 0x0C,
                         name_hash, len(payload), stored_offset)
        # Tests pass an explicit resolved write position separately where needed.
        if stored_offset % 0x10 == 0:
            resolved = stored_offset
        else:
            resolved = (size1 + stored_offset) & ~0x0F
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
        # With size1=0x80 and stored offset=0x13, resolve to 0x90.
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

    def test_rejects_overlapping_entries_and_table_intersection(self):
        with self.assertRaises(TRMError):
            parse_trm_v1(make_trm([(1, b"ABCDEFGH", 0x40), (2, b"XYZ", 0x44)]))
        # Aligned offset inside the header/table must be rejected; 0x18 is
        # the first entry's own table position and therefore intersects it.
        with self.assertRaises(TRMError):
            parse_trm_v1(make_trm([(1, b"X", 0x18)]))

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
