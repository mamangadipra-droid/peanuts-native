import importlib.util
import pathlib
import struct
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_gridtextures_population_audit.py"
SPEC = importlib.util.spec_from_file_location("gridtextures_population_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GridtexturesPopulationAuditTests(unittest.TestCase):
    def test_exact_header_table_and_post_reads(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        raw = struct.pack("<HH3I", 4, 3, 10, 20, 30) + b"POST" + bytes(28)
        with tempfile.TemporaryFile() as stream:
            stream.write(raw)
            stream.flush()
            item = MODULE.inspect_header(stream, row, len(raw))
            table, values = MODULE.read_table(stream, item, len(raw), 12)
            post = MODULE.read_post_window(stream, item, len(raw), 32)
        self.assertEqual((item["tag"], item["count"]), (4, 3))
        self.assertEqual(values, (10, 20, 30))
        self.assertEqual(table, struct.pack("<3I", 10, 20, 30))
        self.assertEqual(post[:4], b"POST")

    def test_table_cap_rejects_before_read(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        raw = struct.pack("<HH2I", 4, 2, 1, 2)
        with tempfile.TemporaryFile() as stream:
            stream.write(raw)
            stream.flush()
            item = MODULE.inspect_header(stream, row, len(raw))
            with self.assertRaisesRegex(ValueError, "exceeds cap"):
                MODULE.read_table(stream, item, len(raw), 4)

    def test_table_eof_bounds(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        raw = struct.pack("<HHI", 4, 2, 1)
        with tempfile.TemporaryFile() as stream:
            stream.write(raw)
            stream.flush()
            item = MODULE.inspect_header(stream, row, len(raw))
            with self.assertRaisesRegex(ValueError, "crosses archive EOF"):
                MODULE.read_table(stream, item, len(raw), 32)

    def test_post_window_eof_bounds(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        raw = struct.pack("<HHI", 4, 1, 7)
        with tempfile.TemporaryFile() as stream:
            stream.write(raw)
            stream.flush()
            item = MODULE.inspect_header(stream, row, len(raw))
            with self.assertRaisesRegex(ValueError, "post-table candidate"):
                MODULE.read_post_window(stream, item, len(raw), 4)

    def test_literal_duplicate_summary(self):
        item = {"tag": 4, "count": 3, "table_bytes": 12, "table_end": 16}
        raw = struct.pack("<3I", 3, 3, 9)
        summary = MODULE.summarize(item, (3, 3, 9), raw, b"POST")
        self.assertTrue(summary["nondecreasing"])
        self.assertFalse(summary["strict"])
        self.assertEqual(summary["duplicates"], 1)

    def test_empty_table(self):
        item = {"tag": 4, "count": 0, "table_bytes": 0, "table_end": 4}
        summary = MODULE.summarize(item, (), b"", b"POST")
        self.assertTrue(summary["strict"])
        self.assertEqual(summary["duplicates"], 0)

    def test_caps_are_finite(self):
        self.assertEqual(MODULE.HARD_MAX_TABLE_BYTES, 0x1000)
        self.assertEqual(MODULE.HARD_MAX_POST_BYTES, 0x40)


if __name__ == "__main__":
    unittest.main()
