import importlib.util
import pathlib
import struct
import sys
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_candidate_index_coverage.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_candidate_index_coverage", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class CandidateIndexCoverageTests(unittest.TestCase):
    def test_reports_covered_and_uncovered_sidecar_rows(self):
        rows = [
            (0x100, "", "physics/a.physics.chunk.nx", 1),
            (0x200, "", "scenecell/b.chunk.nx", 2),
            (0x300, "", "gridtextures/c.gridtextures.chunk.nx", 3),
        ]
        data = bytearray(0x14 * 3)
        struct.pack_into("<5I", data, 0, 1, 2, 3, 0x100 // 16, 0)
        struct.pack_into("<5I", data, 0x14, 1, 2, 3, 0x200 // 16, 0)
        result = MODULE.audit(bytes(data), rows, 0)
        self.assertEqual(len(result["covered"]), 2)
        self.assertEqual(result["missing"], [rows[2]])
        self.assertTrue(result["offsets_increasing"])
        self.assertTrue(result["lines_increasing"])

    def test_family_classification_includes_all_four_categories(self):
        self.assertEqual(MODULE.family("x.physics.chunk.nx"), "physics")
        self.assertEqual(MODULE.family("x.scenecell.chunk.nx"), "scenecell")
        self.assertEqual(MODULE.family("x.gridtextures.chunk.nx"), "gridtextures")
        self.assertEqual(MODULE.family("x.graphics.pvscell.chunk.nx"), "graphics_pvscell")


if __name__ == "__main__":
    unittest.main()
