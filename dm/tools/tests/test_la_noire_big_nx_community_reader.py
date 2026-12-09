import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_community_reader.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_community_reader", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def make_fixture(root, *, offset_units=2, packed_size=8, raw_size=0):
    archive = root / "fixture.big.nx"
    sidecar = root / "fixture.big.nx.offsets.txt"
    raw = bytearray(0x100)
    raw[0x20:0x28] = b"PAYLOAD!"
    struct.pack_into("<III", raw, 0xB4, offset_units, packed_size, raw_size)
    struct.pack_into("<I", raw, 0xFC, 0x58)
    archive.write_bytes(raw)
    sidecar.write_text("32 : : first.chunk.nx\n", encoding="utf-8")
    return archive, sidecar


class CommunityTableReaderTests(unittest.TestCase):
    def test_parses_valid_record_and_preserves_raw_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp), raw_size=0x1234)
            before = archive.read_bytes()
            manifest = MODULE.read_community_table(archive, sidecar)
            self.assertEqual(manifest.record_count, 1)
            self.assertEqual(manifest.records[0].data_offset, 32)
            self.assertEqual(manifest.records[0].packed_size, 8)
            self.assertEqual(manifest.records[0].raw_size, 0x1234)
            self.assertEqual(archive.read_bytes(), before)

    def test_rejects_mismatched_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp))
            sidecar.write_text("64 : : wrong.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar)

    def test_rejects_payload_outside_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp), offset_units=0x1000)
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar)

    def test_rejects_duplicate_sidecar_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp))
            sidecar.write_text("32 : : a.chunk.nx\n32 : : b.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar)

    def test_rejects_unsorted_sidecar_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp))
            sidecar.write_text("48 : : a.chunk.nx\n32 : : b.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar)

    def test_rejects_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "fixture.big.nx"
            sidecar = root / "fixture.big.nx.offsets.txt"
            raw = bytearray(0x200)
            struct.pack_into("<III", raw, 0x1B4, 2, 32, 0)
            struct.pack_into("<III", raw, 0x1C8, 3, 32, 0)
            struct.pack_into("<I", raw, 0x1FC, 0x58)
            archive.write_bytes(raw)
            sidecar.write_text("32 : : a.chunk.nx\n48 : : b.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar)

    def test_rejects_record_table_past_trailer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "fixture.big.nx"
            sidecar = root / "fixture.big.nx.offsets.txt"
            raw = bytearray(0x100)
            struct.pack_into("<I", raw, 0xFC, 0x0C)
            archive.write_bytes(raw)
            sidecar.write_text(
                "0 : : a.chunk.nx\n16 : : b.chunk.nx\n",
                encoding="utf-8"
            )
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar)

    def test_rejects_sidecar_offset_outside_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp))
            sidecar.write_text("999999 : : far.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar)

    def test_rejects_row_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp))
            with self.assertRaises(MODULE.BigNxFormatError):
                MODULE.read_community_table(archive, sidecar, max_rows=0)


if __name__ == "__main__":
    unittest.main()
