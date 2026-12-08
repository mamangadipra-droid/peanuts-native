import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_archive_metadata.py"
SPEC = importlib.util.spec_from_file_location("la_noire_archive_metadata", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class ArchiveMetadataTests(unittest.TestCase):
    def test_reports_archive_and_sidecars_without_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "reftextures_populated.big.nx"
            archive.write_bytes(b"HEADER!!" + b"PAYLOAD!" + struct.pack("<I", 0xC))
            sidecar = root / (archive.name + ".offsets.txt")
            sidecar.write_text(
                "0 : container.chunkpack.nx : member.chunk.nx\n", encoding="utf-8"
            )
            marker = root / (archive.name + ".marker")
            marker.write_bytes(b"MARK")
            before = archive.read_bytes()
            MODULE.describe(archive)
            MODULE.describe_marker(marker)
            self.assertEqual(archive.stat().st_size, 20)
            self.assertEqual(archive.read_bytes(), before)
            self.assertTrue(sidecar.is_file())

    def test_find_all_is_recursive_and_sorted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "b").mkdir()
            (root / "a").mkdir()
            (root / "b" / "x.big.nx").write_bytes(b"B")
            (root / "a" / "x.big.nx").write_bytes(b"A")
            found = MODULE.find_all(root, "x.big.nx")
            self.assertEqual([p.parent.name for p in found], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
