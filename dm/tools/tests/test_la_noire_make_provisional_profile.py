import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_make_provisional_profile.py"
SPEC = importlib.util.spec_from_file_location("la_noire_make_provisional_profile", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ProvisionalProfileTests(unittest.TestCase):
    def test_known_identity_is_written_without_shader_map(self):
        text = MODULE.render_profile(
            MODULE.TITLE_ID,
            MODULE.MAIN_BUILD,
            {"main": MODULE.MAIN_BUILD, "subsdk0": "c088cd66c9ca894455dbb31cb9ecb92d"},
        )
        self.assertIn("title_id\\t0100830004FB6000", text)
        self.assertIn("program_id\\t0100830004FB6000", text)
        self.assertIn("main=ea92897a5be7ae42838b00eeb7a63415", text)
        self.assertIn("modules\\tmain sdk subsdk0 subsdk1 subsdk2", text)
        self.assertNotIn("shader_map.tsv\\t", text)
        self.assertNotIn("shader_map.tsv", text.split("# ---- Shader ----", 1)[1].split("# ----", 1)[0])

    def test_rejects_wrong_title_or_main_build(self):
        with self.assertRaises(ValueError):
            MODULE.validate_inputs("0100000000000000", MODULE.MAIN_BUILD, {})
        with self.assertRaises(ValueError):
            MODULE.validate_inputs(MODULE.TITLE_ID, "0" * 32, {})

    def test_output_cannot_be_registered_game_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            survey = Path(tmp) / "survey.md"
            survey.write_text("survey", encoding="utf-8")
            out = Path(tmp) / MODULE.TITLE_ID
            args = ["--out", str(out), str(survey)]
            self.assertEqual(MODULE.main(args), 2)


if __name__ == "__main__":
    unittest.main()
