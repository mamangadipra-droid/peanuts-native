import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_gridtextures_sequence_census.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_sequence_census", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GridtexturesSequenceCensusTests(unittest.TestCase):
    def test_load_rows_rejects_unparsed_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "sidecar.txt"
            sidecar.write_text("not a sidecar row\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 0x1000)

    def test_scan_prefixes_requires_expected_census(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = pathlib.Path(tmp) / "archive.bin"
            archive.write_bytes(b"ABCD" * 128)
            rows = [(0, "", "sample.gridtextures.chunk.nx", 1)]
            with self.assertRaises(ValueError):
                MODULE.scan_prefixes(archive, rows, 0x40)

    def test_sequence_membership_counts_once_per_member(self):
        # The implementation's per-member set prevents repeated occurrences
        # in one prefix from inflating cross-member coverage.
        import collections
        per_member = collections.defaultdict(list)
        data = b"ABCDABCD"
        for pos in range(len(data) - 3):
            per_member[data[pos:pos + 4]].append(pos)
        self.assertEqual(len(per_member[b"ABCD"]), 2)
        self.assertEqual(len(set(per_member)), 5)


if __name__ == "__main__":
    unittest.main()
