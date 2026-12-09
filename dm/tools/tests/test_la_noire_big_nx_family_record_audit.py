import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_family_record_audit.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_family_record_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FamilyRecordAuditTests(unittest.TestCase):
    def test_classifies_families_without_scenecell_generic_overlap(self):
        self.assertEqual(MODULE.family("intermediate/chunks/scenecell/abcd.chunk.nx"), "scenecell")
        self.assertEqual(MODULE.family("intermediate/chunks/generic/abcd.chunk.nx"), "generic_chunk")
        self.assertEqual(MODULE.family("intermediate/chunks/graphics2/x.graphics.pvscell.chunk.nx"), "graphics_pvscell")
        self.assertEqual(MODULE.family("intermediate/chunks/gridtextures/x.gridtextures.chunk.nx"), "gridtextures")
        self.assertEqual(MODULE.family("intermediate/chunks/physics/x.physics.chunk.nx"), "physics")

    def test_candidate_map_uses_only_explicit_field_and_scale(self):
        rows = [
            (0x100, "", "x.physics.chunk.nx", 1, "physics"),
            (0x200, "", "x.gridtextures.chunk.nx", 2, "gridtextures"),
        ]
        tail = bytearray(0x28)
        struct.pack_into("<I", tail, 0x0c, 0x100 // 16)
        struct.pack_into("<I", tail, 0x14 + 0x0c, 0x200 // 16)
        records, matched = MODULE.collect_candidates(bytes(tail), 0, rows, 16)
        self.assertEqual(len(matched), 2)
        self.assertEqual(matched[0x100]["row"][4], "physics")
        self.assertEqual(matched[0x200]["row"][4], "gridtextures")
        self.assertEqual(records[0]["target"], 0x100)

    def test_unmatched_records_are_not_force_matched(self):
        rows = [(0x100, "", "x.physics.chunk.nx", 1, "physics")]
        tail = bytearray(0x14)
        struct.pack_into("<I", tail, 0x0c, 0x999)
        records, matched = MODULE.collect_candidates(bytes(tail), 0, rows, 16)
        self.assertEqual(matched, {})
        self.assertIsNone(records[0]["row"])


if __name__ == "__main__":
    unittest.main()
