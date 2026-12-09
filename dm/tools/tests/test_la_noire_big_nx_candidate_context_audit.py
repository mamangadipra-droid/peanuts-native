import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_candidate_context_audit.py"
SPEC = importlib.util.spec_from_file_location("candidate_context_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CandidateContextAuditTests(unittest.TestCase):
    def test_collect_slots_marks_only_exact_candidate_matches(self):
        data = bytearray(0x80)
        data[0x10:0x14] = (0x200).to_bytes(4, "little")
        data[0x30:0x34] = (0x300).to_bytes(4, "little")
        slots = MODULE.collect_slots(bytes(data), 0, {0x200}, 0x20, 0x10, 0, "absolute")
        self.assertEqual(slots[0], (0x10, 0x200, True))
        self.assertEqual(slots[1], (0x30, 0x300, False))

    def test_window_stats_are_deterministic(self):
        stats = MODULE.window_stats(bytes([0, 1, 1, 65, 66, 0, 0, 0]))
        self.assertEqual(stats["zero_bytes"], 4)
        self.assertEqual(stats["unique_bytes"], 4)
        self.assertEqual(stats["ascii_runs"], 1)

    def test_rejects_invalid_formula_alignment(self):
        with self.assertRaises(ValueError):
            MODULE.collect_slots(bytes(64), 0, {1}, 0x20, 0x20, 0, "absolute")


if __name__ == "__main__":
    unittest.main()
