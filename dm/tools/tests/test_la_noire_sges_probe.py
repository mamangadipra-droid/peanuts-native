import importlib.util
import pathlib
import struct
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "la_noire_sges_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_sges_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class SgesProbeTests(unittest.TestCase):
    def test_load_offsets_parses_packed_index_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            index = pathlib.Path(directory) / "sample.offsets.txt"
            index.write_text(
                "0 : outer/a.chunkpack.nx : inner/a.chunk.nx\n"
                "16 : outer/b.chunkpack.nx : inner/b.chunk.nx\n",
                encoding="utf-8",
            )
            self.assertEqual(MODULE.load_offsets(index), [0, 16])

    def test_load_offsets_rejects_unparsed_nonempty_line(self):
        with tempfile.TemporaryDirectory() as directory:
            index = pathlib.Path(directory) / "bad.offsets.txt"
            index.write_text("not an index row\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_offsets(index)

    def test_load_offsets_rejects_unsorted_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            index = pathlib.Path(directory) / "bad.offsets.txt"
            index.write_text(
                "16 : outer/a.chunkpack.nx : inner/a.chunk.nx\n"
                "0 : outer/b.chunkpack.nx : inner/b.chunk.nx\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                MODULE.load_offsets(index)

    def test_probe_data_is_read_only_and_detects_next_sges(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = pathlib.Path(directory) / "sample.big.nx"
            index = archive.with_name(archive.name + ".offsets.txt")
            record = b"sges" + struct.pack("<HH6I", 7, 1, 0, 0x10, 0x20, 0, 0, 0)
            archive.write_bytes(record + record)
            index.write_text(
                "0 : outer/a.chunkpack.nx : inner/a.chunk.nx\n"
                "32 : outer/b.chunkpack.nx : inner/b.chunk.nx\n",
                encoding="utf-8",
            )
            before = archive.read_bytes()
            self.assertEqual(MODULE.load_offsets(index), [0, 32])
            self.assertEqual(archive.read_bytes(), before)
            self.assertEqual(archive.read_bytes()[32:36], b"sges")


if __name__ == "__main__":
    unittest.main()
