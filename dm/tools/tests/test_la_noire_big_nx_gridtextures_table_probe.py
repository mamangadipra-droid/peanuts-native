import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_gridtextures_table_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_gridtextures_table_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GridtexturesTableProbeTests(unittest.TestCase):
    def test_holdout_selection_has_expected_disjoint_partition(self):
        rows = [
            (i * 0x100, "", f"intermediate/chunks/populated/gridtextures/{i:04x}/x.gridtextures.chunk.nx", i + 1)
            for i in range(349)
        ]
        holdout = MODULE.holdout_rows(rows)
        self.assertEqual(len(holdout), 70)
        self.assertEqual([r[3] for r in holdout[:3]], [2, 7, 12])
        self.assertTrue(all((r[3] - 1) % 5 == 1 for r in holdout))

    def test_header_extracts_candidate_count_without_claiming_extent(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        data = (4).to_bytes(2, "little") + (3).to_bytes(2, "little")
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            info = MODULE.read_candidate_header(stream, row, len(data))
        self.assertEqual(info["tag"], 4)
        self.assertEqual(info["count"], 3)
        self.assertEqual(info["table_bytes"], 12)
        self.assertEqual(info["candidate_end"], 16)

    def test_exact_table_read_returns_literal_values(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        raw = b"".join(v.to_bytes(4, "little") for v in (0x11223344, 0x55667788))
        data = (4).to_bytes(2, "little") + (2).to_bytes(2, "little") + raw
        info = MODULE.read_candidate_header
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            meta = info(stream, row, len(data))
            table, values = MODULE.read_exact_candidate_table(stream, meta, len(data), 8)
        self.assertEqual(table, raw)
        self.assertEqual(values, [0x11223344, 0x55667788])

    def test_table_cap_rejects_oversize_before_read(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        data = (4).to_bytes(2, "little") + (4).to_bytes(2, "little") + bytes(16)
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            meta = MODULE.read_candidate_header(stream, row, len(data))
            with self.assertRaises(ValueError):
                MODULE.read_exact_candidate_table(stream, meta, len(data), 8)

    def test_table_read_rejects_archive_bounds(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        data = (4).to_bytes(2, "little") + (4).to_bytes(2, "little") + bytes(4)
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            meta = MODULE.read_candidate_header(stream, row, len(data))
            with self.assertRaises(ValueError):
                MODULE.read_exact_candidate_table(stream, meta, len(data), 32)

    def test_sample_cap_and_size_validation(self):
        self.assertEqual(MODULE.HARD_MAX_SAMPLES, 24)
        self.assertEqual(MODULE.HARD_MAX_TABLE_BYTES, 0x1000)


if __name__ == "__main__":
    unittest.main()
