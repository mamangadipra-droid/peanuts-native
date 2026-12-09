import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_sidecar_family_order.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_sidecar_family_order", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SidecarFamilyOrderTests(unittest.TestCase):
    def test_family_classifier(self):
        self.assertEqual(MODULE.family("x.physics.chunk.nx"), "physics")
        self.assertEqual(MODULE.family("x.gridtextures.chunk.nx"), "gridtextures")
        self.assertEqual(MODULE.family("x.graphics.pvscell.chunk.nx"), "graphics_pvscell")
        self.assertEqual(MODULE.family("x.scenecell.chunk.nx"), "scenecell")

    def test_run_boundaries(self):
        rows = [
            (0, "", "a.physics.chunk.nx", 1, "physics"),
            (10, "", "b.physics.chunk.nx", 2, "physics"),
            (20, "", "c.scenecell.chunk.nx", 3, "scenecell"),
            (30, "", "d.physics.chunk.nx", 4, "physics"),
        ]
        runs = MODULE.summarize_runs(rows)
        self.assertEqual([len(run) for run in runs], [2, 1, 1])
        self.assertEqual([run[0][4] for run in runs], ["physics", "scenecell", "physics"])

    def test_load_rows_census(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "sample.offsets.txt"
            sidecar.write_text("".join(
                f"{i} : : file{i}.physics.chunk.nx\n" for i in range(7722)
            ), encoding="utf-8")
            self.assertEqual(len(MODULE.load_rows(sidecar, 8000)), 7722)


if __name__ == "__main__":
    unittest.main()
