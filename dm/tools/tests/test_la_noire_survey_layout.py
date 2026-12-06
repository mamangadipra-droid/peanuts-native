import ast
import importlib.util
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts/la_noire_prepare_survey_layout.py"


class SurveyLayoutHelper(unittest.TestCase):
    def test_script_parses_and_has_safe_symlink_flow(self):
        source = SCRIPT.read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn("destination.symlink_to(source.resolve(), target_is_directory=True)", source)
        self.assertIn("The extracted dump stays untouched", source)
        self.assertIn("must be outside the original game folder", source)

    def test_layout_never_copies_game_files(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("shutil.copy", source)
        self.assertNotIn("copytree", source)
        self.assertIn("base", source)
        self.assertIn("exefs", source)
        self.assertIn("romfs", source)


if __name__ == "__main__":
    unittest.main()
