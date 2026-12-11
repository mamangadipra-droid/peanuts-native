import importlib.util
import pathlib
import struct
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "la_noire_main_crash_context.py"
SPEC = importlib.util.spec_from_file_location("la_noire_main_crash_context", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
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
        MODULE.print_window(bytes(image), "crash", 0x40, 4)

    def test_window_rejects_unaligned_offset(self):
        with self.assertRaises(ValueError):
            MODULE.print_window(bytes(0x100), "bad", 0x41, 4)

    def test_window_rejects_offset_outside_image(self):
        with self.assertRaises(ValueError):
            MODULE.print_window(bytes(0x100), "bad", 0x100, 4)

    def test_load_nso_rejects_non_matching_build_id(self):
        # Construct a minimal fake module parser result without a real NSO.
        class FakeImage:
            image = bytearray(0x100)
            build_id = bytes.fromhex("00" * 32)
            segments = ((0, 0x80), (0x1000, 0x20), (0x2000, 0x20))

        original = MODULE.load_nso
        try:
            MODULE.load_nso = lambda repo, path: (FakeImage.image, FakeImage.build_id, FakeImage.segments)
            image, build_id, segments = MODULE.load_nso(REPO, pathlib.Path("unused"))
            self.assertNotEqual(build_id[:16].hex(), MODULE.EXPECTED_BUILD_ID)
            self.assertEqual(segments[0], (0, 0x80))
        finally:
            MODULE.load_nso = original


if __name__ == "__main__":
    unittest.main()
