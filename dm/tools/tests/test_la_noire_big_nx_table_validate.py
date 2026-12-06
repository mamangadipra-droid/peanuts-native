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


def make_archive(path, data=b"ABCDEFGH"):
    # The upstream reader derives table_pointer from the final u32 and reads
    # each record at -0x14, -0x10, -0x0c, respectively: page offset is first.
    raw = bytearray(0x40)
    raw[0:len(data)] = data
    struct.pack_into("<I", raw, 0x14, 0)  # page offset
    struct.pack_into("<I", raw, 0x18, len(data))  # packed size
    struct.pack_into("<I", raw, 0x1c, 0)  # raw size
    struct.pack_into("<I", raw, 0x3c, 0x28)  # table pointer at 0x28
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
            with tempfile.TemporaryDirectory() as tmp2:
                root = pathlib.Path(tmp)
                archive = root / "bad.big.nx"
                make_archive(archive)
                raw = bytearray(archive.read_bytes())
                struct.pack_into("<I", raw, 0x14, 0x100000)
                archive.write_bytes(raw)
                with self.assertRaises(MODULE.FormatError):
                    MODULE.inspect_archive(archive)

    def test_record_walk_stops_at_table_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = pathlib.Path(tmp) / "one.big.nx"
            make_archive(archive)
            report, records = MODULE.inspect_archive(archive)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].table_record_offset, 0x14)


if __name__ == "__main__":
    unittest.main()
