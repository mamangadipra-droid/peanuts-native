import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_community_bignx_preflight.py"
SPEC = importlib.util.spec_from_file_location("la_noire_community_bignx_preflight", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def make_archive(root):
    archive = root / "sample.big.nx"
    sidecar = root / "sample.big.nx.offsets.txt"
    raw = bytearray(0x100)
    raw[0x20:0x28] = b"PAYLOAD!"
    struct.pack_into("<III", raw, 0xB4, 2, 8, 0)
    struct.pack_into("<I", raw, 0xFC, 0x58)
    archive.write_bytes(raw)
    sidecar.write_text("32 : : first.chunk.nx\n", encoding="utf-8")
    return archive, sidecar


class CommunityBigNxPreflightTests(unittest.TestCase):
    def test_control_record_matches_without_writing_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            before = archive.read_bytes()
            result = MODULE.inspect(archive, sidecar, 8, 100, True)
            self.assertTrue(result["all_sidecar_offsets_match"])
            self.assertEqual(result["record_count"], 1)
            self.assertEqual(result["overlap_pairs"], 0)
            self.assertEqual(archive.read_bytes(), before)
            self.assertEqual(sorted(p.name for p in root.iterdir()),
                             ["sample.big.nx", "sample.big.nx.offsets.txt"])

    def test_rejects_sidecar_offset_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            sidecar.write_text("64 : : wrong.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.PreflightError):
                MODULE.inspect(archive, sidecar, 8, 100, True)

    def test_rejects_duplicate_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            make_archive(root)
            sidecar = root / "sample.big.nx.offsets.txt"
            sidecar.write_text("32 : : a.chunk.nx\n32 : : b.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.PreflightError):
                MODULE.parse_sidecar(sidecar, 100)

    def test_rejects_unsorted_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            make_archive(root)
            sidecar = root / "sample.big.nx.offsets.txt"
            sidecar.write_text("48 : : a.chunk.nx\n32 : : b.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.PreflightError):
                MODULE.parse_sidecar(sidecar, 100)

    def test_rejects_unparsed_sidecar_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            sidecar.write_text("32 : : valid.chunk.nx\nnot an offset\n", encoding="utf-8")
            with self.assertRaises(MODULE.PreflightError):
                MODULE.parse_sidecar(sidecar, 100)

    def test_rejects_out_of_bounds_record_walk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            raw = bytearray(archive.read_bytes())
            struct.pack_into("<I", raw, 0xFC, 0xFFFFFFFF)
            archive.write_bytes(raw)
            with self.assertRaises(MODULE.PreflightError):
                MODULE.inspect(archive, sidecar, 8, 100, False)

    def test_rejects_payload_outside_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            raw = bytearray(archive.read_bytes())
            struct.pack_into("<II", raw, 0xB4, 0x100000, 0x1000)
            archive.write_bytes(raw)
            with self.assertRaises(MODULE.PreflightError):
                MODULE.inspect(archive, sidecar, 8, 100, False)

    def test_rejects_payload_intersecting_candidate_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            raw = bytearray(archive.read_bytes())
            struct.pack_into("<III", raw, 0xB4, 0x0B, 16, 0)
            archive.write_bytes(raw)
            sidecar.write_text("176 : : crossing.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(MODULE.PreflightError):
                MODULE.inspect(archive, sidecar, 8, 100, False)

    def test_raw_size_is_not_assumed_to_be_adjacent_payload_extent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            raw = bytearray(archive.read_bytes())
            struct.pack_into("<III", raw, 0xB4, 2, 8, 0x100000)
            archive.write_bytes(raw)
            result = MODULE.inspect(archive, sidecar, 8, 100, True)
            self.assertEqual(result["raw_size_nonzero_records"], 1)
            self.assertEqual(result["invalid_payload_ranges"], 0)


if __name__ == "__main__":
    unittest.main()
