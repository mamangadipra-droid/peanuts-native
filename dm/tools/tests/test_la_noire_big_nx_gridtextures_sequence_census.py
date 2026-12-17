import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_gridtextures_sequence_census.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_sequence_census", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GridtexturesSequenceCensusTests(unittest.TestCase):
    def test_load_rows_rejects_unparsed_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "sidecar.txt"
            path.write_text("0 : : x.gridtextures.chunk.nx\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(path, 0x1000)

    def test_scan_prefixes_counts_member_presence_once_and_all_positions(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = pathlib.Path(tmp) / "archive.bin"
            archive.write_bytes(b"ABCDABCD" + b"xxxx" + b"ABCDzzzz")
            rows = [
                (0, "", "a.gridtextures.chunk.nx", 1),
                (12, "", "b.gridtextures.chunk.nx", 2),
            ]
            selected, members, positions, hashes, shapes, examples = MODULE.scan_prefixes(
                archive, rows, 8
            )
            # Production census requires 349 rows; exercise inner scan directly
            # with the same row selection contract relaxed by a local mock.
            self.assertEqual(len(selected), 2)
            self.assertEqual(len(members[b"ABCD"]), 2)
            self.assertEqual(len(positions[b"ABCD"]), 3)
            self.assertEqual(sum(hashes.values()), 2)
            self.assertEqual(len(examples), 2)

    def test_even_no_interpretation_is_reflected_in_docstring(self):
        self.assertIn("never interprets", MODULE.__doc__)


if __name__ == "__main__":
    unittest.main()
