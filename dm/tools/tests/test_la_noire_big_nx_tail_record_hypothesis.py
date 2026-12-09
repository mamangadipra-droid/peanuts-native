import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_tail_record_hypothesis.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_tail_record_hypothesis", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class BigNxTailRecordHypothesisTests(unittest.TestCase):
    def test_evaluate_detects_16_byte_scaled_field_with_stride_14(self):
        rows = [
            (0x100, "", "physics/a.physics.chunk.nx", 10),
            (0x200, "", "scenecell/b.chunk.nx", 11),
            (0x300, "", "physics/c.physics.chunk.nx", 12),
        ]
        raw = bytearray(0x14 * 3)
        for index, row in enumerate(rows):
            struct.pack_into("<5I", raw, index * 0x14, 1, 2, 3, row[0] // 16, 4)
        result = MODULE.evaluate(bytes(raw), 0, rows, 0x0c, 0, "units16")
        self.assertEqual(len(result["matched"]), 3)
        self.assertEqual(result["unique_targets"], 3)
        self.assertTrue(result["monotonic_lines"])

    def test_other_alignment_does_not_claim_all_three(self):
        rows = [(0x100, "", "physics/a.physics.chunk.nx", 1)]
        raw = bytearray(0x14 * 2)
        struct.pack_into("<I", raw, 0x0c, 0x100 // 16)
        result = MODULE.evaluate(bytes(raw), 0, rows, 0x0c, 1, "units16")
        self.assertEqual(len(result["matched"]), 0)

    def test_family_coverage_counts(self):
        rows = [
            (0x100, "", "physics/a.physics.chunk.nx", 1),
            (0x200, "", "gridtextures/b.gridtextures.chunk.nx", 2),
        ]
        result = MODULE.evaluate(bytes(0x28), 0, rows, 0x0c, 0, "units16")
        self.assertEqual(result["coverage"]["physics"], (0, 1))
        self.assertEqual(result["coverage"]["gridtextures"], (0, 1))


if __name__ == "__main__":
    unittest.main()
