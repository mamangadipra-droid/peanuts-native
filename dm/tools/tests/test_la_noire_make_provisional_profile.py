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
    def complete_ids(self, main=None):
        return {
            "main": main or MODULE.MAIN_BUILD,
            "rtld": "9d59969f4f93db2ffea727e959f69990",
            "sdk": "69eb4c1f08de11d8f4e9bbfb596b8472",
            "subsdk0": "c088cd66c9ca894455dbb31cb9ecb92d",
            "subsdk1": "307c150782376a71627df9307a618005",
            "subsdk2": "46359884e57ca335974c8c2c3bec549f",
        }

    def test_v0_identity_scaffold_uses_base_main_id(self):
        ids = self.complete_ids()
        text = MODULE.render_profile(MODULE.TITLE_ID, MODULE.MAIN_BUILD, ids)
        self.assertIn("# title_id: 0100830004FB6000", text)
        self.assertIn("# program_id: 0100830004FB6000", text)
        self.assertIn("# main_build: ea92897a5be7ae42838b00eeb7a63415", text)
        self.assertIn("# subsdk0_build: c088cd66c9ca894455dbb31cb9ecb92d", text)
        self.assertIn("NOT A RUNNABLE GAME PROFILE", text)
        self.assertIn("No guessed game.tsv keys", text)
        self.assertNotIn("mem_reserve\\t", text)

    def test_extracts_exact_module_build_ids_from_survey_table(self):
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
        self.assertEqual(found["main"], "ea92897a5be7ae42838b00eeb7a63415")

    def test_accepts_v0_main_build(self):
        earlier = "ea92897a5be7ae42838b00eeb7a63415"
        ids = self.complete_ids(earlier)
        MODULE.validate_inputs(MODULE.TITLE_ID, earlier, ids)
        text = MODULE.render_profile(MODULE.TITLE_ID, earlier, ids)
        self.assertIn("L.A. Noire base v0 (no update)", text)

    def test_rejects_wrong_title_or_unknown_main_build(self):
        ids = self.complete_ids()
        with self.assertRaises(ValueError):
            MODULE.validate_inputs("0100000000000000", MODULE.MAIN_BUILD, ids)
        with self.assertRaises(ValueError):
            MODULE.validate_inputs(MODULE.TITLE_ID, "0" * 32, ids)
        with self.assertRaises(ValueError):
            MODULE.validate_inputs(MODULE.TITLE_ID, "40f973ce3b5ec8d79551bfd61fdd4301", self.complete_ids("40f973ce3b5ec8d79551bfd61fdd4301"))

    def test_rejects_survey_main_mismatch(self):
        ids = self.complete_ids("40f973ce3b5ec8d79551bfd61fdd4301")
        with self.assertRaisesRegex(ValueError, "main build ID mismatch"):
            MODULE.validate_inputs(MODULE.TITLE_ID, MODULE.MAIN_BUILD, ids)

    def test_rejects_missing_survey_main_build_id(self):
        ids = self.complete_ids()
        ids.pop("main")
        with self.assertRaisesRegex(ValueError, "main build ID mismatch"):
            MODULE.validate_inputs(MODULE.TITLE_ID, MODULE.MAIN_BUILD, ids)

    def test_rejects_incomplete_module_inventory(self):
        with self.assertRaisesRegex(ValueError, "missing exact build IDs"):
            MODULE.validate_inputs(
                MODULE.TITLE_ID,
                MODULE.MAIN_BUILD,
                {"main": MODULE.MAIN_BUILD, "sdk": "69eb4c1f08de11d8f4e9bbfb596b8472"},
            )

    def test_rejects_conflicting_build_ids_in_survey(self):
        survey = "main build_id=40f973ce3b5ec8d79551bfd61fdd4301\nmain build_id=ea92897a5be7ae42838b00eeb7a63415\n"
        with self.assertRaisesRegex(ValueError, "conflicting build IDs"):
            MODULE.extract_module_build_ids(survey)

    def test_output_cannot_be_registered_game_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            survey = Path(tmp) / "survey.md"
            survey.write_text("survey", encoding="utf-8")
            out = Path(tmp) / MODULE.TITLE_ID
            args = ["--out", str(out), str(survey)]
            self.assertEqual(MODULE.main(args), 2)


if __name__ == "__main__":
    unittest.main()
