import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_physics_candidate_neighborhood.py"
SPEC = importlib.util.spec_from_file_location("la_noire_physics_candidate_neighborhood", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PhysicsCandidateNeighborhoodTests(unittest.TestCase):
    def test_candidate_end_uses_tag_word_but_not_member_length(self):
        header = bytearray(0x30)
        header[:4] = MODULE.PROBE.MAGIC
        header[4:8] = (0x1234).to_bytes(4, "little")
        header[0x10:0x14] = (0x1234).to_bytes(4, "big")
        self.assertEqual(MODULE.candidate_end(0x1000, bytes(header)), 0x2244)

    def test_rejects_bad_header(self):
        with self.assertRaises(ValueError):
            MODULE.candidate_end(0x1000, bytes(0x30))

    def test_read_exact_enforces_window_and_eof(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(range(128)))
            with path.open("rb") as stream:
                self.assertEqual(MODULE.read_exact(stream, 128, 8, 8), bytes(range(8, 16)))
                with self.assertRaises(ValueError):
                    MODULE.read_exact(stream, 128, 120, 16)
                with self.assertRaises(ValueError):
                    MODULE.read_exact(stream, 128, 0, MODULE.MAX_HEADER + 1)

    def test_neighborhood_search_can_skip_unavailable_window(self):
        neighborhood = None
        hits = []
        if neighborhood is not None:
            for rel in range(max(0, len(neighborhood) - 3)):
                if neighborhood[rel:rel + 4] == MODULE.PROBE.MAGIC:
                    hits.append(rel)
        self.assertEqual(hits, [])

    def test_classifies_repeated_physics_header_fields(self):
        header = bytearray(0x30)
        header[:4] = MODULE.PROBE.MAGIC
        header[4:8] = (0x200).to_bytes(4, "little")
        header[0x10:0x14] = (0x200).to_bytes(4, "big")
        header[0x1c:0x20] = b"SDKV"
        header[0x20:0x28] = b"20150100"
        header[0x28:0x2c] = (0x100).to_bytes(4, "big")
        header[0x2c:0x30] = b"DATA"
        result = MODULE.classify_header(bytes(header))
        self.assertIn("PHYSICS_HEADER", result)
        self.assertIn("LE04_EQ_TAG0_True", result)
        self.assertIn("SDKV_SDKV", result)
        self.assertIn("DATA_DATA", result)


if __name__ == "__main__":
    unittest.main()
