import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts/la_noire_prepare_survey_layout.py"


class SurveyLayoutHelper(unittest.TestCase):
    def test_default_layout_is_sibling_and_uses_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            title = root / "L.A. Noire [0100830004FB6000]"
            (title / "exefs").mkdir(parents=True)
            (title / "romfs").mkdir()
            (title / "exefs" / "main").write_bytes(b"test-main")

            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(title)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            output = root / (title.name + "-survey-input")
            self.assertTrue((output / "base" / "exefs").is_symlink())
            self.assertTrue((output / "base" / "romfs").is_symlink())
            self.assertEqual(
                (output / "base" / "exefs").resolve(),
                (title / "exefs").resolve(),
            )
            self.assertEqual(
                (output / "base" / "romfs").resolve(),
                (title / "romfs").resolve(),
            )
            self.assertEqual((title / "exefs" / "main").read_bytes(), b"test-main")

    def test_rejects_output_inside_original_dump(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            title = root / "title"
            (title / "exefs").mkdir(parents=True)
            (title / "romfs").mkdir()
            output = title / "survey-input"

            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(title), "--output", str(output)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("outside the original game folder", result.stderr)

    def test_refuses_existing_unrelated_output_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            title = root / "title"
            (title / "exefs").mkdir(parents=True)
            (title / "romfs").mkdir()
            output = root / "survey"
            (output / "base").mkdir(parents=True)
            (output / "base" / "exefs").mkdir()

            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(title), "--output", str(output)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("destination already exists", result.stderr)


if __name__ == "__main__":
    unittest.main()
