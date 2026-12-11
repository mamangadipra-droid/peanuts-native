import contextlib
import importlib.util
import io
import pathlib
import struct
import sys
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "la_noire_main_crash_context.py"
SPEC = importlib.util.spec_from_file_location("la_noire_main_crash_context", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class MainCrashContextTests(unittest.TestCase):
    def test_expected_offsets_are_aligned_and_within_text_segment(self):
        self.assertEqual(MODULE.EXPECTED_BUILD_ID, "ea92897a5be7ae42838b00eeb7a63415")
        self.assertEqual(MODULE.DEFAULTS, (("crash", 0xEA54D8), ("caller", 0xEA6610)))
        self.assertEqual(MODULE.EXPECTED_TEXT_BYTES, 0xEDE460)
        for _, offset in MODULE.DEFAULTS:
            self.assertEqual(offset % 4, 0)
            self.assertLess(offset + 4, MODULE.EXPECTED_TEXT_BYTES)

    def test_window_prints_target_word_and_neighbours(self):
        image = bytearray(0x100)
        struct.pack_into("<I", image, 0x40, 0xF9400008)
        struct.pack_into("<I", image, 0x44, 0xB9400262)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            MODULE.print_window(bytes(image), "crash", 0x40, 4)
        self.assertIn(">>> main+00000040: f9400008", out.getvalue())
        self.assertIn("main+00000044: b9400262", out.getvalue())

    def test_window_rejects_unaligned_offset(self):
        with self.assertRaises(ValueError):
            MODULE.print_window(bytes(0x100), "bad", 0x41, 4)

    def test_window_rejects_offset_outside_image(self):
        with self.assertRaises(ValueError):
            MODULE.print_window(bytes(0x100), "bad", 0x100, 4)

    def test_main_rejects_wrong_build_id(self):
        class FakeImage:
            image = bytearray(MODULE.EXPECTED_TEXT_BYTES)
            build_id = bytes.fromhex("00" * 32)
            segments = ((0, MODULE.EXPECTED_TEXT_BYTES), (0xEDF000, 0x1000), (0xEF0000, 0x1000))

        with (
            mock.patch.object(MODULE, "load_nso", return_value=(FakeImage.image, FakeImage.build_id, FakeImage.segments)),
            mock.patch.object(sys, "argv", ["la_noire_main_crash_context.py", "not-used.nso"]),
        ):
            with self.assertRaisesRegex(SystemExit, "Build ID mismatch"):
                MODULE.main()

    def test_main_rejects_wrong_text_segment(self):
        build_id = bytes.fromhex(MODULE.EXPECTED_BUILD_ID) + bytes(16)
        fake_image = bytearray(MODULE.EXPECTED_TEXT_BYTES)
        wrong_segments = ((0, MODULE.EXPECTED_TEXT_BYTES - 4), (0xEDF000, 0x1000), (0xEF0000, 0x1000))
        with (
            mock.patch.object(MODULE, "load_nso", return_value=(fake_image, build_id, wrong_segments)),
            mock.patch.object(sys, "argv", ["la_noire_main_crash_context.py", "not-used.nso"]),
        ):
            with self.assertRaisesRegex(SystemExit, "text segment mismatch"):
                MODULE.main()


if __name__ == "__main__":
    unittest.main()
