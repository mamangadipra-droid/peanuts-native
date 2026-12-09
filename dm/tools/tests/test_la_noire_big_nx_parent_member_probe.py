import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_parent_member_probe.py"
SPEC = importlib.util.spec_from_file_location("parent_member_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ParentMemberProbeTests(unittest.TestCase):
    def test_family_classifier_distinguishes_pvscell_and_chunkpack(self):
        self.assertEqual(MODULE.family("x/a.graphics.pvscell.chunk.nx"), "graphics2")
        self.assertEqual(MODULE.family("x/a.env.chunkpack.nx"), "chunkpack")
        self.assertEqual(MODULE.family("x/a.gridtextures.chunk.nx"), "gridtextures")

    def test_choose_even_is_deterministic(self):
        rows = list(range(10))
        self.assertEqual(MODULE.choose_even(rows, 4), [0, 3, 6, 9])
        self.assertEqual(MODULE.choose_even(rows, 1), [5])

    def test_parent_candidates_uses_exact_parent_path(self):
        rows = [
            (0x100, "x/parent.env.chunkpack.nx", "x/child.graphics.pvscell.chunk.nx", 1),
            (0x200, "", "x/parent.env.chunkpack.nx", 2),
            (0x300, "missing.env.chunkpack.nx", "x/other.graphics.pvscell.chunk.nx", 3),
        ]
        out = MODULE.parent_candidates(rows, "graphics2")
        self.assertEqual(len(out), 2)
        self.assertEqual(len(out[0][1]), 1)
        self.assertEqual(len(out[1][1]), 0)


if __name__ == "__main__":
    unittest.main()
