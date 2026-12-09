import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_physics_neighborhood_followup.py"
SPEC = importlib.util.spec_from_file_location("la_noire_physics_neighborhood_followup", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PhysicsNeighborhoodFollowupTests(unittest.TestCase):
    def test_classifies_observed_physics_header_family(self):
        data = bytearray(0x40)
        data[:4] = MODULE.MAGIC
        data[4:8] = (0x306e4).to_bytes(4, "little")
        data[0x10:0x14] = (0x306e4).to_bytes(4, "big")
        data[0x14:0x18] = b"TAG0"
        data[0x1c:0x20] = b"SDKV"
        data[0x20:0x28] = b"20150100"
        data[0x28:0x2c] = (0x2cd18).to_bytes(4, "big")
        data[0x2c:0x30] = b"DATA"
        data[0x3c:0x40] = (0x400).to_bytes(4, "little")
        result = MODULE.describe_header(bytes(data))
        self.assertTrue(result["magic"])
        self.assertTrue(result["le04_matches_tag"])
        self.assertEqual(result["sdkv_version"], b"20150100")
        self.assertEqual(result["data_signature"], b"DATA")
        self.assertTrue(result["common_400_at_3c"])

    def test_non_physics_magic_is_not_misclassified(self):
        self.assertFalse(MODULE.describe_header(bytes(0x40))["magic"])

    def test_bounded_read_rejects_eof_crossing_and_oversize(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(range(128)))
            with path.open("rb") as stream:
                self.assertEqual(MODULE.bounded_read(stream, 128, 8, 8), bytes(range(8, 16)))
                with self.assertRaises(ValueError):
                    MODULE.bounded_read(stream, 128, 120, 16)
                with self.assertRaises(ValueError):
                    MODULE.bounded_read(stream, 128, 0, MODULE.MAX_HEADER + 1)

    def test_rejects_negative_or_short_header(self):
        self.assertFalse(MODULE.describe_header(bytes(8))["magic"])
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(64))
            with path.open("rb") as stream:
                with self.assertRaises(ValueError):
                    MODULE.bounded_read(stream, 64, -1, 16)


if __name__ == "__main__":
    unittest.main()
