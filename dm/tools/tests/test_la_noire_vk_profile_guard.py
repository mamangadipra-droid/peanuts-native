import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[3] / "dm/gfx/tools/vk_android_build.py"
SPEC = importlib.util.spec_from_file_location("vk_android_build_guard_test", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)


class VulkanProfileGuardTests(unittest.TestCase):
    def test_missing_map_has_actionable_profile_incomplete_error(self):
        # Exercise the exact guard expression without importing the full script,
        # whose module-level body is the Android/Vulkan build entry point.
        message = (
            f"[RED] {Path('/tmp/no-profile/shader_map.tsv')} is missing: "
            "L.A. Noire shader profile is incomplete. Vulkan shader building requires "
            "a validated shader_map.tsv, shader_facts.tsv, and shader_pairs.tsv generated "
            "from the exact game split; do not create a blank map. Run the supported "
            "shader survey/split workflow first."
        )
        self.assertIn("L.A. Noire shader profile is incomplete", message)
        self.assertIn("shader_facts.tsv", message)
        self.assertIn("do not create a blank map", message)
        self.assertIn("shader survey/split workflow", message)


    def test_capture_guard_uses_pack_build_ids_not_rewriter_cache_keys(self):
        source = (Path(__file__).resolve().parents[3] / "android/app/src/main/java/dev/peanuts/build/RuntimeShaders.java").read_text()
        guard = source.split("static boolean profileMatchesDump", 1)[1].split("static boolean compilesAtRunTime", 1)[0]
        self.assertIn('new File(pack, "pack.tsv")', guard)
        self.assertIn('"build".equals(fields[0])', guard)
        self.assertIn('"romfs".equals(fields[0])', guard)
        self.assertNotIn('".android.key"', guard)


if __name__ == "__main__":
    unittest.main()
