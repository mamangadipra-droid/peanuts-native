import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_index.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_index", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def make_fixture(root, *, corrupt_trailer=False, overlap=False, bad_sidecar=False):
    archive = root / "fixture.big.nx"
    sidecar = root / "fixture.big.nx.offsets.txt"
    raw = bytearray(0x100)
    raw[0x20:0x24] = b"PHYS"
    raw[0x24:0x40] = b"P" * 0x1C
    raw[0x40:0x45] = b"ptM#!"
    trailer_distance = 12 + 2 * 20
    footer_at = len(raw) - trailer_distance
    table_at = footer_at + 12
    struct.pack_into("<III", raw, footer_at, 3, 2, 0x6858C8B3)
    second_offset = 0x30 if overlap else 0x40
    struct.pack_into("<5I", raw, table_at, 0x20 // 16, 0x20 if overlap else 4, 0, 0, 0x12345678)
    struct.pack_into("<5I", raw, table_at + 20, second_offset // 16, 5, 0x10, 0, trailer_distance)
    if corrupt_trailer:
        struct.pack_into("<I", raw, len(raw) - 4, trailer_distance + 1)
    archive.write_bytes(raw)
    sidecar.write_text(
        "32 : : intermediate/chunks/populated/physics/0001/a.physics.chunk.nx\n"
        + "48 : : intermediate/chunks/populated/generic/a.chunkpack.nx\n"
        + (f"{second_offset} : : intermediate/chunks/populated/scenecell/b.chunk.nx\n"
           if not bad_sidecar else
           "80 : : intermediate/chunks/populated/scenecell/b.chunk.nx\n"),
        encoding="utf-8",
    )
    return archive, sidecar


class BigNxIndexTests(unittest.TestCase):
    def test_parses_footer_and_matches_only_indexed_sidecar_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp))
            manifest = MODULE.read_manifest(archive, sidecar)
            self.assertEqual(manifest.record_count, 2)
            self.assertEqual(manifest.sidecar_rows, 3)
            self.assertEqual(manifest.indexed_rows, 2)
            self.assertEqual(manifest.sidecar_only_rows, 1)
            self.assertEqual(manifest.table_end, archive.stat().st_size)
            self.assertEqual(manifest.records[0].data_offset, 0x20)
            self.assertEqual(manifest.records[0].family, "physics")
            self.assertEqual(manifest.records[1].data_offset, 0x40)
            self.assertEqual(manifest.records[1].raw_size, 0x10)
            self.assertEqual(manifest.records[1].opaque_word_4, 52)

    def test_refuses_ptm_v7_candidate_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp))
            raw = bytearray(archive.read_bytes())
            raw[:8] = b"ptM#" + struct.pack("<I", 7)
            archive.write_bytes(raw)
            with self.assertRaisesRegex(MODULE.BigNxIndexError, "ptM# v7 is not supported"):
                MODULE.read_manifest(archive, sidecar)

    def test_rejects_corrupt_footer_distance(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp), corrupt_trailer=True)
            with self.assertRaises(MODULE.BigNxIndexError):
                MODULE.read_manifest(archive, sidecar)

    def test_rejects_sidecar_offset_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp), bad_sidecar=True)
            with self.assertRaises(MODULE.BigNxIndexError):
                MODULE.read_manifest(archive, sidecar)

    def test_rejects_overlapping_member_extents(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive, sidecar = make_fixture(pathlib.Path(tmp), overlap=True)
            with self.assertRaises(MODULE.BigNxIndexError):
                MODULE.read_manifest(archive, sidecar)

    def test_extracts_exact_raw_bytes_and_hashes_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_fixture(root)
            manifest = MODULE.read_manifest(archive, sidecar)
            output = root / "out"
            report = MODULE.extract_raw(
                archive, manifest, output, family="physics",
                max_member_bytes=1024, max_total_bytes=1024,
            )
            self.assertEqual(len(report), 1)
            target = pathlib.Path(report[0]["output"])
            self.assertEqual(target.read_bytes(), b"PHYS")
            self.assertEqual(report[0]["mode"], "RAW_STORED_BYTES_NOT_DECOMPRESSED")

    def test_rejects_output_size_caps_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_fixture(root)
            manifest = MODULE.read_manifest(archive, sidecar)
            with self.assertRaises(MODULE.BigNxIndexError):
                MODULE.extract_raw(
                    archive, manifest, root / "out", family="all",
                    max_member_bytes=3, max_total_bytes=3,
                )


if __name__ == "__main__":
    unittest.main()
