import importlib.util
import pathlib
import tempfile
import sys
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_sges_sample_inspect.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_sges_sample_inspect", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class SgesSampleInspectTests(unittest.TestCase):
    def test_detects_sges_v7_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "member-00000.sample.bin"
            path.write_bytes(b"sges\x07\x00\x01\x00\x00\x00\x00\x00\x20\x00\x10\x00")
            result = MODULE.inspect(path)
            self.assertTrue(result["sges_magic_at_offset_0"])
            self.assertTrue(result["header_matches_documented_sges_v7"])
            self.assertTrue(result["descriptor_table_fits_sample"])
            self.assertEqual(result["descriptors_preview"][0]["flags"], 0x10)

    def test_finds_embedded_sges_marker_without_assuming_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "member-00001.sample.bin"
            path.write_bytes(b"prefix....sges\x01\x00xx")
            result = MODULE.inspect(path)
            self.assertFalse(result["sges_magic_at_offset_0"])
            self.assertEqual(result["sges_marker_offsets"], [10])

    def test_rejects_sample_above_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "large.sample.bin"
            path.write_bytes(b"x" * (MODULE.MAX_SAMPLE_BYTES + 1))
            with self.assertRaises(ValueError):
                MODULE.inspect(path)

    def test_rejects_missing_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "missing.sample.bin"
            with self.assertRaises(ValueError):
                MODULE.inspect(path)


if __name__ == "__main__":
    unittest.main()
