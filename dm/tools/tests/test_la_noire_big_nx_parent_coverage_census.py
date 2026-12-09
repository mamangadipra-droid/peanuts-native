import importlib.util
import pathlib
import sys
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_parent_coverage_census.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_parent_coverage_census", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class ParentCoverageCensusTests(unittest.TestCase):
    def test_summarize_parent_and_family_counts(self):
        rows = [
            (0x100, "a.chunkpack.nx", "x.physics.chunk.nx", 1, "physics"),
            (0x200, "a.chunkpack.nx", "x.graphics.pvscell.chunk.nx", 2, "graphics_pvscell"),
            (0x300, "", "x.scenecell.chunk.nx", 3, "scenecell"),
        ]
        result = MODULE.summarize_rows(rows)
        self.assertEqual(result["rows"], 3)
        self.assertEqual(result["blank_parent_rows"], 1)
        self.assertEqual(result["nonblank_parent_rows"], 2)
        self.assertEqual(result["unique_nonblank_parents"], 1)
        self.assertEqual(result["families"], {"graphics_pvscell": 1, "physics": 1, "scenecell": 1})
        self.assertIn("a.chunkpack.nx", result["parents"])

    def test_covered_offsets_uses_candidate_word_formula(self):
        import struct
        rows = [
            (0x100, "", "x.physics.chunk.nx", 1, "physics"),
            (0x200, "", "y.scenecell.chunk.nx", 2, "scenecell"),
        ]
        data = bytearray(0x28)
        struct.pack_into("<I", data, 0x0c, 0x100 // 16)
        struct.pack_into("<I", data, 0x14 + 0x0c, 0x200 // 16)
        self.assertEqual(MODULE.covered_offsets(bytes(data), 0, rows), {0x100, 0x200})


if __name__ == "__main__":
    unittest.main()
