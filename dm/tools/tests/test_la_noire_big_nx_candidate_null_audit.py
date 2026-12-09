import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_candidate_null_audit.py"
SPEC = importlib.util.spec_from_file_location("candidate_null_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CandidateNullAuditTests(unittest.TestCase):
    def test_transform_modes_are_explicit(self):
        self.assertEqual(MODULE.transform(0x100, "absolute", 0x1000), 0x100)
        self.assertEqual(MODULE.transform(0x100, "units16", 0x1000), 0x1000)
        self.assertEqual(MODULE.transform(0x100, "tail_relative", 0x1000), 0x1100)
        self.assertIsNone(MODULE.transform(0, "absolute", 0x1000))

    def test_formula_hits_only_exact_target_values(self):
        data = bytearray(0x80)
        data[0x10:0x14] = (0x200).to_bytes(4, "little")
        data[0x30:0x34] = (0x300).to_bytes(4, "little")
        hits = MODULE.formula_hits(bytes(data), 0, {0x200, 0x999}, 0x20, 0x10, 0, "absolute")
        self.assertEqual(hits, [(0x10, 0x200)])

    def test_summary_exposes_duplicate_and_ordering_quality(self):
        rows = {
            0x100: (0x100, "", "graphics2/a", 10),
            0x200: (0x200, "", "graphics2/b", 11),
        }
        result = MODULE.summarize([(0, 0x200), (0x20, 0x100), (0x40, 0x100)], rows)
        self.assertEqual(result["hits"], 3)
        self.assertEqual(result["unique_targets"], 2)
        self.assertEqual(result["duplicates"], 1)
        self.assertFalse(result["monotonic_targets"])
        self.assertEqual(result["consecutive_line_transitions"], 0)

    def test_null_control_is_deterministic(self):
        data = bytes(range(256))
        a = MODULE.null_distribution(data, 0, {0x20, 0x40, 0x60}, 0x10, 0, 0, "absolute", 100, 7, observed=0)
        b = MODULE.null_distribution(data, 0, {0x20, 0x40, 0x60}, 0x10, 0, 0, "absolute", 100, 7, observed=0)
        self.assertEqual(a, b)
        self.assertEqual(a["iterations"], 100)


if __name__ == "__main__":
    unittest.main()
