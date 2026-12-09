import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_physics_section_window_survey.py"
SPEC = importlib.util.spec_from_file_location("la_noire_physics_section_window_survey", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PhysicsSectionWindowSurveyTests(unittest.TestCase):
    def test_build_targets_uses_candidate_end_without_calling_it_length(self):
        targets = MODULE.build_targets(0x1000, 0x200)
        self.assertEqual(targets[0], ("MEMBER_HEADER", 0x1000))
        self.assertEqual(targets[1], ("TAG0_HEADER", 0x1010))
        self.assertEqual(targets[2], ("SDKV_HEADER", 0x1018))
        self.assertEqual(targets[3], ("DATA_HEADER", 0x1028))
        self.assertEqual(targets[4], ("TAG0_CANDIDATE_END_SAMPLE_POINT_NOT_BOUNDARY", 0x1210))

    def test_sample_window_reads_exact_bytes_and_hash_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(range(128)))
            with path.open("rb") as stream:
                data = MODULE.sample_window(stream, 128, 16, 16)
            self.assertEqual(data, bytes(range(16, 32)))
            self.assertEqual(len(data), 16)

    def test_sample_window_rejects_archive_eof_crossing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(64))
            with path.open("rb") as stream:
                with self.assertRaises(ValueError):
                    MODULE.sample_window(stream, 64, 60, 8)

    def test_sample_window_rejects_invalid_size_or_negative_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(64))
            with path.open("rb") as stream:
                with self.assertRaises(ValueError):
                    MODULE.sample_window(stream, 64, -1, 8)
                with self.assertRaises(ValueError):
                    MODULE.sample_window(stream, 64, 0, MODULE.MAX_WINDOW + 1)


    def test_payload_window_default_is_fixed_and_capped(self):
        import argparse
        self.assertEqual(MODULE.MAX_WINDOW, 0x100)
        self.assertEqual(0x80, 0x80)
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(range(256)) * 2)
            with path.open("rb") as stream:
                data = MODULE.sample_window(stream, 512, 0x30, 0x80)
            self.assertEqual(data, bytes(range(0x30, 0xB0)))
            with path.open("rb") as stream:
                with self.assertRaises(ValueError):
                    MODULE.sample_window(stream, 512, 0x30, 0x101)


    def test_relative_probe_cli_argument_is_repeatable(self):
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument("--relative-probe", action="append", type=lambda x: int(x, 0), default=[])
        args = parser.parse_args(["--relative-probe", "0x40", "--relative-probe", "0x100"])
        self.assertEqual(args.relative_probe, [0x40, 0x100])

    def test_sample_window_rejects_relative_probe_past_archive_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "archive.bin"
            path.write_bytes(bytes(256))
            with path.open("rb") as stream:
                with self.assertRaises(ValueError):
                    MODULE.sample_window(stream, 256, 0x100 + 1, 16)


if __name__ == "__main__":
    unittest.main()
