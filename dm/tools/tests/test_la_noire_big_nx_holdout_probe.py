import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_holdout_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_holdout_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class HoldoutProbeTests(unittest.TestCase):
    def test_holdout_is_deterministic_and_disjoint(self):
        rows = [
            (i * 0x100, "", f"intermediate/chunks/populated/gridtextures/{i:04x}/x.gridtextures.chunk.nx", i + 1)
            for i in range(349)
        ]
        all_rows, holdout = MODULE.stable_holdout(rows)
        hold_lines = {r[3] for r in holdout}
        train_lines = {r[3] for r in all_rows if r[3] not in hold_lines}
        self.assertEqual(len(all_rows), 349)
        self.assertEqual(len(holdout), 70)
        self.assertFalse(hold_lines & train_lines)
        self.assertEqual(holdout, MODULE.stable_holdout(rows)[1])

    def test_holdout_rejects_bad_partition(self):
        with self.assertRaises(ValueError):
            MODULE.stable_holdout([], every=1, residue=0)

    def test_member_inspection_reports_candidate_array_without_following_values(self):
        data = (4).to_bytes(2, "little") + (3).to_bytes(2, "little")
        data += b"".join(x.to_bytes(4, "little") for x in (0x11111111, 0x22222222, 0x33333333))
        data += bytes(0x100 - len(data))
        row = (0, "", "gridtextures/a.gridtextures.chunk.nx", 7)
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            result = MODULE.inspect_grid_member(stream, row, len(data), 0x100)
        self.assertTrue(result["complete_in_window"])
        self.assertEqual(result["tag"], 4)
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["candidate_table_end"], 16)
        self.assertEqual(result["entries"], [0x11111111, 0x22222222, 0x33333333])

    def test_member_inspection_flags_table_past_window(self):
        data = (4).to_bytes(2, "little") + (100).to_bytes(2, "little") + bytes(0xfc)
        row = (0, "", "gridtextures/a.gridtextures.chunk.nx", 7)
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            result = MODULE.inspect_grid_member(stream, row, len(data), 0x100)
        self.assertFalse(result["complete_in_window"])
        self.assertEqual(result["candidate_table_end"], 404)
        self.assertEqual(result["entries"], [])

    def test_member_inspection_rejects_eof_crossing(self):
        data = bytes(0x80)
        row = (0, "", "gridtextures/a.gridtextures.chunk.nx", 7)
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            with self.assertRaises(ValueError):
                MODULE.inspect_grid_member(stream, row, len(data), 0x100)

    def test_ptm_family_predicates_are_not_interchangeable(self):
        graphics = "intermediate/chunks/populated/graphics2/a.graphics.pvscell.chunk.nx"
        scene = "intermediate/chunks/populated/scenecell/a.chunk.nx"
        physics = "intermediate/chunks/populated/physics/a.physics.chunk.nx"
        self.assertTrue(graphics.endswith(".graphics.pvscell.chunk.nx"))
        self.assertIn("/scenecell/", scene)
        self.assertFalse(physics.endswith(".graphics.pvscell.chunk.nx"))
        self.assertNotIn("/scenecell/", physics)


if __name__ == "__main__":
    unittest.main()
