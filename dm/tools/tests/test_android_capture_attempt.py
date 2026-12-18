"""Compile and exercise the per-attempt shader-capture rendezvous without Android."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "android/app/src/main/java/dev/peanuts/build/CaptureAttempt.java"
TEST = REPO / "android/app/src/jvmtest/java/dev/peanuts/build/CaptureAttemptJvmTest.java"


@unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "no JDK")
class CaptureAttempt(unittest.TestCase):
    def test_attempt_identity_and_events(self):
        with tempfile.TemporaryDirectory(prefix="capture_attempt_") as tmp:
            subprocess.run(
                ["javac", "-Xlint:all", "-Werror", "-encoding", "UTF-8", "-d", tmp, str(SRC), str(TEST)],
                check=True, capture_output=True, text=True,
            )
            result = subprocess.run(
                ["java", "-cp", tmp, "dev.peanuts.build.CaptureAttemptJvmTest"],
                check=True, capture_output=True, text=True,
            )
            self.assertIn("CaptureAttemptJvmTest: PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
