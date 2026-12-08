"""Regression tests for the Android GLSLC runtime-capture host hook.

The Android host builds HOST_C from dm/host/*.c. These tests guard that
source-discovery contract and the exact L.A. Noire GLSLC entry point.
They do not replace an NDK build or a device capture test.
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CMAKE = REPO / "android/host/CMakeLists.txt"
HOOK = REPO / "dm/host/hle_glslc.c"


class AndroidGlslcHook(unittest.TestCase):
    def test_android_host_globs_all_dm_host_c_sources(self):
        source = CMAKE.read_text(encoding="utf-8")
        self.assertIn(
            "file(GLOB HOST_C CONFIGURE_DEPENDS ${HOST}/*.c)",
            source,
            "Android HOST_C must include dm/host/*.c so hle_glslc.c is compiled",
        )
        self.assertEqual(source.count("add_library(${tgt} SHARED ${HOST_C}"), 2,
                         "per-title and generic Android hosts must both use HOST_C")

    def test_glslc_hook_wraps_the_verified_imported_symbol(self):
        source = HOOK.read_text(encoding="utf-8")
        self.assertIn('HLE_FORCE("glslcCompile"', source)
        self.assertIn('guest_sym("glslcCompile")', source)
        self.assertIn("DM_GLSLC_CAPTURE", source)
        self.assertIn("0x19866891", source)


    def test_android_hook_logs_compile_and_capture_outcomes(self):
        source = HOOK.read_text(encoding="utf-8")
        self.assertIn("glslc_capture: attempt", source)
        self.assertIn("glslc_capture: captured", source)
        self.assertIn("glslc_capture: rejected", source)
        self.assertIn("glslc_capture: write_failed", source)


if __name__ == "__main__":
    unittest.main()
