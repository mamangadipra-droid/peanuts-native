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
        self.assertIn("# title_id: 0100830004FB6000", text)
        self.assertIn("# program_id: 0100830004FB6000", text)
        self.assertIn("# main_build: ea92897a5be7ae42838b00eeb7a63415", text)
        self.assertIn("# subsdk0_build: c088cd66c9ca894455dbb31cb9ecb92d", text)
        self.assertIn("NOT A RUNNABLE GAME PROFILE", text)
        self.assertIn("Explicitly deferred: shader_map.tsv", text)
        self.assertNotIn("\\ntitle_id\\t", "\\n" + text)
        self.assertNotIn("\\nmodules\\t", "\\n" + text)
        self.assertNotIn("mem_reserve\\t", text)

    def test_extracts_module_build_ids_from_survey_table(self):
        survey = """| Module | Build ID | BSS |
|---|---|---:|
| main | ea92897a5be7ae42838b00eeb7a63415 | 7.2 MB |
| rtld | 9d59969f4f93db2ffea727e959f69990 | 0.0 MB |
| sdk | 69eb4c1f08de11d8f4e9bbfb596b8472 | 0.6 MB |
| subsdk0 | c088cd66c9ca894455dbb31cb9ecb92d | 0.0 MB |
| subsdk1 | 307c150782376a71627df9307a618005 | 0.1 MB |
| subsdk2 | 46359884e57ca335974c8c2c3bec549f | 0.0 MB |
"""
        found = MODULE.extract_module_build_ids(survey)
        self.assertEqual(set(found), set(MODULE.MODULES))
        self.assertEqual(found["main"], MODULE.MAIN_BUILD)
        self.assertEqual(found["subsdk0"], "c088cd66c9ca894455dbb31cb9ecb92d")

    def test_rejects_wrong_title_or_main_build(self):
        complete = {
            "main": MODULE.MAIN_BUILD,
            "rtld": "9d59969f4f93db2ffea727e959f69990",
            "sdk": "69eb4c1f08de11d8f4e9bbfb596b8472",
            "subsdk0": "c088cd66c9ca894455dbb31cb9ecb92d",
            "subsdk1": "307c150782376a71627df9307a618005",
            "subsdk2": "46359884e57ca335974c8c2c3bec549f",
        }
        with self.assertRaises(ValueError):
            MODULE.validate_inputs("0100000000000000", MODULE.MAIN_BUILD, complete)
        with self.assertRaises(ValueError):
            MODULE.validate_inputs(MODULE.TITLE_ID, "0" * 32, complete)

    def test_rejects_incomplete_module_inventory(self):
        with self.assertRaisesRegex(ValueError, "missing exact build IDs"):
            MODULE.validate_inputs(
                MODULE.TITLE_ID,
                MODULE.MAIN_BUILD,
                {"main": MODULE.MAIN_BUILD, "sdk": "69eb4c1f08de11d8f4e9bbfb596b8472"},
            )

    def test_output_cannot_be_registered_game_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            survey = Path(tmp) / "survey.md"
            survey.write_text("survey", encoding="utf-8")
            out = Path(tmp) / MODULE.TITLE_ID
            args = ["--out", str(out), str(survey)]
            self.assertEqual(MODULE.main(args), 2)


if __name__ == "__main__":
    unittest.main()
