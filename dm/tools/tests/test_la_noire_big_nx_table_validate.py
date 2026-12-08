import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_table_validate.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_table_validate", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def make_archive(path, data=b"ABCDEFGH", trailer_distance=0x28):
    # archive size 0x40; first record = 0x40 - 0x28 + 0x0c = 0x24
    raw = bytearray(0x40)
    raw[0:len(data)] = data
    struct.pack_into("<III", raw, 0x24, 0, len(data), 0)
    struct.pack_into("<I", raw, 0x3c, trailer_distance)
    path.write_bytes(raw)


class BigNxTableTests(unittest.TestCase):
    def test_reads_record_and_matches_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "sample.big.nx"
            sidecar = root / "sample.big.nx.offsets.txt"
            make_archive(archive)
            sidecar.write_text("0 : : first.chunk.nx\n", encoding="utf-8")
            report, records = MODULE.inspect_archive(archive, sidecar)
            self.assertEqual(report["record_count"], 1)
            self.assertEqual(report["sidecar_matches"], 1)
            self.assertEqual(records[0].data_offset, 0)
            self.assertEqual(records[0].packed_size, 8)
            self.assertEqual(records[0].table_record_offset, 0x24)

    def test_rejects_invalid_trailer_distance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "bad.big.nx"
            sidecar = root / "bad.big.nx.offsets.txt"
            make_archive(archive, trailer_distance=0xFFFFFFFF)
            sidecar.write_text("0 : : first.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect_archive(archive, sidecar)

    def test_rejects_out_of_bounds_member_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "bad.big.nx"
            sidecar = root / "bad.big.nx.offsets.txt"
            make_archive(archive)
            raw = bytearray(archive.read_bytes())
            struct.pack_into("<I", raw, 0x24, 0x100000)
            archive.write_bytes(raw)
            sidecar.write_text("0 : : first.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect_archive(archive, sidecar)

    def test_sidecar_row_count_controls_record_walk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "two.big.nx"
            sidecar = root / "two.big.nx.offsets.txt"
            raw = bytearray(0x60)
            raw[0:4] = b"DATA"
            # EOF 0x60; trailer distance 0x40 -> record start 0x2c
            struct.pack_into("<III", raw, 0x2c, 0, 4, 0)
            struct.pack_into("<III", raw, 0x40, 0, 4, 0)
            struct.pack_into("<I", raw, 0x5c, 0x40)
            archive.write_bytes(raw)
            sidecar.write_text(
                "0 : : first.chunk.nx\n0 : : second.chunk.nx\n",
                encoding="utf-8",
            )
            report, records = MODULE.inspect_archive(archive, sidecar)
            self.assertEqual(report["record_count"], 2)
            self.assertEqual([r.table_record_offset for r in records], [0x2c, 0x40])

    def test_decoded_member_size_is_not_an_adjacent_archive_extent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "packed.big.nx"
            sidecar = root / "packed.big.nx.offsets.txt"
            # Packed bytes live inside the archive; the decoded output is
            # intentionally much larger and must not be treated as a second
            # stored extent after packed bytes.
            raw = bytearray(0x80)
            raw[0x10:0x18] = b"PACKED!!"
            # EOF 0x80; trailer distance 0x5c -> record starts at 0x34.
            struct.pack_into("<III", raw, 0x34, 1, 8, 0x100000)
            struct.pack_into("<I", raw, 0x7c, 0x5c)
            archive.write_bytes(raw)
            sidecar.write_text("16 : : decoded.chunk.nx\n", encoding="utf-8")
            report, records = MODULE.inspect_archive(archive, sidecar)
            self.assertEqual(report["record_count"], 1)
            self.assertEqual(records[0].data_offset, 16)
            self.assertEqual(records[0].packed_size, 8)
            self.assertEqual(records[0].raw_size, 0x100000)

    def test_rejects_decoded_size_over_safety_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "oversized-output.big.nx"
            sidecar = root / "oversized-output.big.nx.offsets.txt"
            raw = bytearray(0x80)
            raw[0x10:0x18] = b"PACKED!!"
            struct.pack_into("<III", raw, 0x34, 1, 8, (1 << 34) + 1)
            struct.pack_into("<I", raw, 0x7c, 0x5c)
            archive.write_bytes(raw)
            sidecar.write_text("16 : : decoded.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect_archive(archive, sidecar)

    def test_still_rejects_packed_extent_outside_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "bad-packed.big.nx"
            sidecar = root / "bad-packed.big.nx.offsets.txt"
            make_archive(archive)
            raw = bytearray(archive.read_bytes())
            struct.pack_into("<II", raw, 0x24, 0x100000, 0x1000)
            archive.write_bytes(raw)
            sidecar.write_text("16777216 : : first.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect_archive(archive, sidecar)


if __name__ == "__main__":
    unittest.main()
