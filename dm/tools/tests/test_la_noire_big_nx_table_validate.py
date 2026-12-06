import importlib.util
import pathlib
import struct
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_table_validate.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_table_validate", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_archive(path, data=b"ABCDEFGH"):
    # Model the backward table layout expected by the documented upstream parser.
    # data region [0..8); trailer table pointer set to 0x24.
    raw = bytearray(0x40)
    raw[0:len(data)] = data
    # One record at fields: packed @ 0x14, raw @ 0x18, page offset @ 0x1c
    struct.pack_into("<I", raw, 0x14, len(data))
    struct.pack_into("<I", raw, 0x18, 0)
    struct.pack_into("<I", raw, 0x1c, 0)
    struct.pack_into("<I", raw, 0x3c, 0x28)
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

    def test_rejects_invalid_trailer_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = pathlib.Path(tmp) / "bad.big.nx"
            archive.write_bytes(b"X" * 12 + struct.pack("<I", 0xFFFFFFFF))
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect_archive(archive)

    def test_rejects_out_of_bounds_member_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "bad.big.nx"
            make_archive(archive)
            raw = bytearray(archive.read_bytes())
            struct.pack_into("<I", raw, 0x14, 0x1000)
            archive.write_bytes(raw)
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect_archive(archive)


if __name__ == "__main__":
    unittest.main()
