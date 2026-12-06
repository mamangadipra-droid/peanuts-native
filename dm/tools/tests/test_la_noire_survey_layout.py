import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts/la_noire_prepare_survey_layout.py"


class SurveyLayoutHelper(unittest.TestCase):
    def test_default_layout_copies_to_private_home_without_touching_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            title = root / "L.A. Noire [0100830004FB6000]"
            (title / "exefs").mkdir(parents=True)
            (title / "romfs").mkdir()
            (title / "exefs" / "main.npdm").write_bytes(b"npdm-data")
            (title / "romfs" / "version.txt").write_text("Patch=0\n", encoding="utf-8")
            output = root / "la-noire-survey-input"

            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(title), "--output", str(output)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            self.assertTrue((output / "base" / "exefs" / "main.npdm").is_file())
            self.assertTrue((output / "base" / "romfs" / "version.txt").is_file())
            self.assertFalse((output / "base" / "exefs").is_symlink())
            self.assertFalse((output / "base" / "romfs").is_symlink())
            self.assertEqual((output / "base" / "exefs" / "main.npdm").read_bytes(), b"npdm-data")
            self.assertEqual((title / "exefs" / "main.npdm").read_bytes(), b"npdm-data")
            self.assertEqual((title / "romfs" / "version.txt").read_text(encoding="utf-8"), "Patch=0\n")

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

    def test_existing_output_requires_force(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            title = root / "title"
            (title / "exefs").mkdir(parents=True)
            (title / "romfs").mkdir()
            output = root / "survey"
            output.mkdir()
            (output / "keep.txt").write_text("keep", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(title), "--output", str(output)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue((output / "keep.txt").exists())



    def test_accepts_existing_base_exefs_romfs_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            title = root / "survey-source"
            (title / "base" / "exefs").mkdir(parents=True)
            (title / "base" / "romfs").mkdir()
            (title / "base" / "exefs" / "main.npdm").write_bytes(b"npdm-data")
            (title / "base" / "romfs" / "version.txt").write_text("Patch=0\n", encoding="utf-8")
            output = root / "survey-output"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(title), "--output", str(output)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(
                (output / "base" / "exefs" / "main.npdm").read_bytes(),
                b"npdm-data",
            )
            self.assertEqual(
                (output / "base" / "romfs" / "version.txt").read_text(encoding="utf-8"),
                "Patch=0\n",
            )


if __name__ == "__main__":
    unittest.main()
