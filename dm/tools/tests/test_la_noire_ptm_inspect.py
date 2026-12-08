import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_ptm_inspect.py"
SPEC = importlib.util.spec_from_file_location("la_noire_ptm_inspect", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_minimal_ptm(main_block=12):
    return b"ptM#" + struct.pack("<II", 7, main_block)


class PtmHeaderInspectionTests(unittest.TestCase):
    def test_accepts_minimal_ptm_header(self):
        result = MODULE.inspect_ptm(make_minimal_ptm())
        self.assertEqual(result["version"], 7)
        self.assertEqual(result["main_block_offset"], 12)
        self.assertEqual(result["pointer_entries"], 0)

    def test_rejects_wrong_magic(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"NOPE" + struct.pack("<II", 7, 12))

    def test_rejects_unsupported_version(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"ptM#" + struct.pack("<II", 8, 12))

    def test_rejects_main_pointer_outside_file(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"ptM#" + struct.pack("<II", 7, 64))

    def test_rejects_short_header(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.inspect_ptm(b"ptM#")


if __name__ == "__main__":
    unittest.main()
