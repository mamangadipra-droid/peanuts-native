import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_physics_predecessor_transition.py"
SPEC = importlib.util.spec_from_file_location("la_noire_physics_predecessor_transition", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PhysicsPredecessorTransitionTests(unittest.TestCase):
    def test_candidate_end_is_explicitly_candidate_only_coordinate(self):
        header = bytearray(0x30)
        header[:4] = MODULE.PROBE.MAGIC
        header[0x10:0x14] = (0x200).to_bytes(4, "big")
        self.assertEqual(MODULE.get_candidate_end(0x1000, bytes(header)), 0x1210)

    def test_rejects_non_physics_header(self):
        with self.assertRaises(ValueError):
            MODULE.get_candidate_end(0x1000, bytes(0x30))

    def test_bounded_read_and_signature_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            payload = b"abcd" + MODULE.PROBE.MAGIC + b"xyz"
            path.write_bytes(payload)
            with path.open("rb") as stream:
                self.assertEqual(MODULE.read_exact(stream, len(payload), 4, 4), MODULE.PROBE.MAGIC)
                with self.assertRaises(ValueError):
                    MODULE.read_exact(stream, len(payload), len(payload) - 1, 8)
            self.assertEqual(MODULE.scan_signature(payload, MODULE.PROBE.MAGIC), [4])

    def test_rejects_header_larger_than_hard_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(512))
            with path.open("rb") as stream:
                with self.assertRaises(ValueError):
                    MODULE.read_exact(stream, 512, 0, MODULE.MAX_HEADER + 1)


if __name__ == "__main__":
    unittest.main()
