import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_tail_u32_field_census.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_tail_u32_field_census", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class BigNxTailU32FieldCensusTests(unittest.TestCase):
    def test_load_rows_validates_expected_census(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "sample.offsets.txt"
            sidecar.write_text("".join(f"{i*16} : : item{i}.chunk.nx\n" for i in range(7722)), encoding="utf-8")
            self.assertEqual(len(MODULE.load_rows(sidecar, 7722*16)), 7722)

    def test_classifies_member_families(self):
        self.assertEqual(MODULE.family("intermediate/chunks/populated/physics/a.physics.chunk.nx"), "physics")
        self.assertEqual(MODULE.family("intermediate/chunks/populated/gridtextures/a.gridtextures.chunk.nx"), "gridtextures")
        self.assertEqual(MODULE.family("intermediate/chunks/populated/scenecell/a.chunk.nx"), "scenecell")

    def test_summarize_reports_unique_targets_and_line_deltas(self):
        rows = [
            (0x100, "", "physics/a.physics.chunk.nx", 4),
            (0x200, "", "scenecell/b.chunk.nx", 5),
            (0x300, "", "physics/c.physics.chunk.nx", 7),
        ]
        hits = [(0, 0x100, rows[0], "HEAD"), (4, 0x200, rows[1], "HEAD"), (8, 0x300, rows[2], "HEAD")]
        summary = MODULE.summarize(hits)
        self.assertEqual(summary["count"], 3)
        self.assertEqual(summary["unique_targets"], 3)
        self.assertEqual(summary["unique_lines"], 3)
        self.assertEqual(summary["line_deltas"], {1: 1, 2: 1})


if __name__ == "__main__":
    unittest.main()
