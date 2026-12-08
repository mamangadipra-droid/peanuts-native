import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_byte_context.py"
SPEC = importlib.util.spec_from_file_location("la_noire_byte_context", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ByteContextTests(unittest.TestCase):
    def test_hexdump_marks_absolute_offsets(self):
        result = MODULE.hexdump(bytes.fromhex("41424344"), 100)
        self.assertIn("000000000100", result)
        self.assertIn("41 42 43 44", result)
        self.assertIn("ABCD", result)

    def test_find_archive_requires_unique_match(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a").mkdir()
            (root / "b").mkdir()
            (root / "a" / "same.big.nx").write_bytes(b"a")
            (root / "b" / "same.big.nx").write_bytes(b"b")
            with self.assertRaises(SystemExit):
                MODULE.find_archive(root, "same.big.nx")


if __name__ == "__main__":
    unittest.main()
