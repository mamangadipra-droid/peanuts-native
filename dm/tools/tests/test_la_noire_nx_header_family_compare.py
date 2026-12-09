import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_nx_header_family_compare.py"
SPEC = importlib.util.spec_from_file_location("la_noire_nx_header_family_compare", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class NxHeaderFamilyCompareTests(unittest.TestCase):
    def test_classifies_known_prefixes_only(self):
        cases = (
            (b"DGAD" + bytes(20), "DGAD"),
            (b"trM#" + bytes(20), "trM#"),
            (b"ptM#" + bytes(20), "ptM#"),
            (b"sges" + bytes(20), "sges"),
            (b"FSB4" + bytes(20), "FSB4"),
            (b"BIKi" + bytes(20), "BIKi"),
            (b"WAD" + bytes(20), "WAD"),
            (b"ATB" + bytes(20), "ATB"),
            (b"nope" + bytes(20), "UNKNOWN"),
        )
        for data, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(MODULE.family_for(data), expected)

    def test_reads_exact_fixed_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.nx"
            path.write_bytes(bytes(range(256)) * 2)
            self.assertEqual(MODULE.read_prefix(path, 64), bytes(range(64)))

    def test_rejects_too_short_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.nx"
            path.write_bytes(b"123")
            with self.assertRaises(MODULE.ProbeError):
                MODULE.read_prefix(path, 64)

    def test_u32_and_u64_are_aligned_little_endian_candidates(self):
        data = bytes.fromhex("78 56 34 12 08 07 06 05 04 03 02 01")
        self.assertEqual(MODULE.aligned_scalars(data, 4)[:2],
                         [(0, 0x12345678), (4, 0x05060708)])
        self.assertEqual(MODULE.aligned_scalars(data, 8)[:1],
                         [(0, 0x0102030401235678)])

    def test_longest_common_prefix(self):
        self.assertEqual(MODULE.longest_common_prefix([b"abcd1", b"abcd2"]), 4)
        self.assertEqual(MODULE.longest_common_prefix([b"same", b"same"]), 4)
        self.assertEqual(MODULE.longest_common_prefix([]), 0)

    def test_rejects_non_flat_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a").mkdir()
            with self.assertRaises(MODULE.ProbeError):
                MODULE.compare_files(root, ["../outside"], 64, 0)

    def test_cli_reports_read_only_summary(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "one.nx").write_bytes(b"DGAD" + bytes(252))
            (root / "two.nx").write_bytes(b"DGAD" + bytes(252))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = MODULE.main([str(root), "--file", "one.nx",
                                      "--file", "two.nx", "--bytes", "0x40"])
            self.assertEqual(result, 0)
            rendered = output.getvalue()
            self.assertIn("COMMON_PREFIX_BYTES=64", rendered)
            self.assertIn("DONE_READ_ONLY", rendered)
            self.assertIn("No record boundaries", rendered)

    def test_rejects_invalid_window_and_scalar_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(SystemExit):
                MODULE.main([str(root), "--bytes", "0x20"])
            with self.assertRaises(SystemExit):
                MODULE.main([str(root), "--show-scalars", "65"])


if __name__ == "__main__":
    unittest.main()
