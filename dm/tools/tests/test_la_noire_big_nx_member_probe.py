import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_member_probe.py"
SPEC = importlib.util.spec_from_file_location("member_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MemberProbeTests(unittest.TestCase):
    def test_parse_offset_decimal_and_prefixed(self):
        self.assertEqual(MODULE.parse_offset("123"), 123)
        self.assertEqual(MODULE.parse_offset("0x7b"), 123)

    def test_load_sidecar_checks_offsets(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "offsets.txt"
            path.write_text("0x10:parent:member\n20:parent:other\n", encoding="utf-8")
            rows = MODULE.load_sidecar(path, 64)
        self.assertEqual(rows[16], ("member", 1))
        self.assertEqual(rows[20], ("other", 2))

    def test_load_sidecar_rejects_out_of_bounds(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "offsets.txt"
            path.write_text("0x40:parent:member\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside archive"):
                MODULE.load_sidecar(path, 64)

    def test_find_hits_is_capped_and_overlapping(self):
        self.assertEqual(
            MODULE.find_hits(b"aaaa", b"aa"),
            ["0x0", "0x1", "0x2"],
        )
        self.assertEqual(len(MODULE.find_hits(b"x" * 20, b"x")), MODULE.MAX_HITS)

    def test_sample_ranges_and_scan_caps(self):
        self.assertEqual(len(MODULE.SAMPLES), 5)
        self.assertEqual(MODULE.MAX_SCAN_BYTES, 1024 * 1024)
        self.assertTrue(all(offset >= 0 and span > 0 for _, offset, span in MODULE.SAMPLES))

    def test_dump_handles_short_and_empty_windows(self):
        MODULE.dump(b"", 0)
        MODULE.dump(bytes(range(32)), 0x1000)


if __name__ == "__main__":
    unittest.main()
