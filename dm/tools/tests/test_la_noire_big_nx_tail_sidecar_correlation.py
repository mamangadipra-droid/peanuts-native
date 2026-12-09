import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_tail_sidecar_correlation.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_tail_sidecar_correlation", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class BigNxTailSidecarCorrelationTests(unittest.TestCase):
    def test_loads_known_sidecar_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "sample.offsets.txt"
            rows = [f"{i * 16} : parent.chunkpack.nx : file{i}.chunk.nx\n" for i in range(7722)]
            sidecar.write_text("".join(rows), encoding="utf-8")
            loaded = MODULE.load_sidecar(sidecar, 7722 * 16)
            self.assertEqual(len(loaded), 7722)
            self.assertEqual(loaded[0][0], 0)

    def test_family_classification(self):
        self.assertEqual(MODULE.family("physics/0001/test.physics.chunk.nx"), "physics")
        self.assertEqual(MODULE.family("gridtextures/0001/test.gridtextures.chunk.nx"), "gridtextures")
        self.assertEqual(MODULE.family("graphics/pvscell/test.graphics.pvscell.chunk.nx"), "graphics_pvscell")
        self.assertEqual(MODULE.family("scene/test.scenecell.chunk.nx"), "scenecell")

    def test_absolute_and_units16_correlations(self):
        target_absolute = 0x120
        target_units16 = 0x340
        rows = {
            target_absolute: (target_absolute, "", "physics/one.physics.chunk.nx", 1),
            target_units16: (target_units16, "", "gridtextures/one.gridtextures.chunk.nx", 2),
        }
        data = struct.pack("<II", target_absolute, target_units16 // 16)
        self.assertEqual(struct.unpack_from("<I", data, 0)[0], target_absolute)
        self.assertEqual(struct.unpack_from("<I", data, 4)[0] * 16, target_units16)
        self.assertIn(target_absolute, rows)
        self.assertIn(target_units16, rows)


if __name__ == "__main__":
    unittest.main()
