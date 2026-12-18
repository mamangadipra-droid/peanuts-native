"""Compile and exercise the per-attempt shader-capture rendezvous without Android."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "android/app/src/main/java/dev/peanuts/build/CaptureAttempt.java"
TEST = REPO / "android/app/src/jvmtest/java/dev/peanuts/build/CaptureAttemptJvmTest.java"
RUNTIME = REPO / "android/app/src/main/java/dev/peanuts/build/RuntimeShaders.java"
CAPTURE = REPO / "android/app/src/main/java/dev/peanuts/build/ShaderCapture.java"
ACTIVITY = REPO / "android/app/src/main/java/dev/nxnative/android/GameActivity.java"


class CaptureAttempt(unittest.TestCase):
    def test_capture_never_targets_gameplay_exit_record_or_unowned_pid(self):
        runtime = RUNTIME.read_text(encoding="utf-8")
        capture = CAPTURE.read_text(encoding="utf-8")
        activity = ACTIVITY.read_text(encoding="utf-8")
        self.assertIn("endGame(attempt)", runtime)
        self.assertIn("private boolean gameAlive() throws IOException", runtime)
        self.assertIn("if (processes == null) throw new IOException", runtime)
        self.assertIn('if (cancelled.getAsBoolean()) throw new IOException("Build cancelled.")', runtime)
        self.assertIn("attemptAlive(attempt)", runtime)
        self.assertIn("private Boolean attemptAlive(CaptureAttempt attempt)", runtime)
        self.assertIn("Boolean.FALSE.equals(alive)", runtime)
        self.assertIn("return null;", runtime)
        self.assertIn("CaptureAttempt.readProcessStartTicks(pid) != startTicks", runtime)
        self.assertNotIn('new File(c.getFilesDir(), "last-exit.txt")', runtime)
        self.assertNotIn("killProcess(p.pid)", runtime)
        self.assertIn('s.startsWith("NX_EXIT_RECORD=")', capture)
        self.assertIn('env.add("NX_EXIT_RECORD=" + exitRecord(a).getPath())', capture)
        self.assertIn("ShaderCapture.onNewIntent(this, i)", activity)
        self.assertIn("ShaderCapture.requested(this)", activity)
        self.assertIn("captureRequested && !dev.peanuts.build.ShaderCapture.active(this)", activity)
        self.assertIn("rejected incomplete capture intent", capture)
        self.assertEqual(activity.count("ShaderCapture.active(this)"), 1)
        self.assertIn("captureSession = captureRequested", activity)
        self.assertIn("if (!captureSession) ExitWatch.stopped()", activity)
        self.assertIn("if (captureSession) dev.peanuts.build.ShaderCapture.started(this)", activity)
        self.assertIn("else if (captureSession)", activity)
        self.assertIn("shader-capture Activity was recreated", activity)
        self.assertIn("if (!captureSession) pruneLogs(id)", activity)
        self.assertIn("if (!captureSession) dev.peanuts.launch.PlayTime.flush(this)", activity)
        self.assertIn("activityStarted(pid, CaptureAttempt.readProcessStartTicks(pid))", capture)
        self.assertIn("public static void started(Activity a) throws IOException", capture)
        self.assertIn("capture acknowledgement failed", activity)
        attempt_source = (REPO / "android/app/src/main/java/dev/peanuts/build/CaptureAttempt.java").read_text(encoding="utf-8")
        self.assertIn("Files.createTempFile(file.getParentFile().toPath()", attempt_source)
        self.assertIn("AtomicMoveNotSupportedException", attempt_source)

    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "no JDK")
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
