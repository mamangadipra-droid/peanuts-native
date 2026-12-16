"""Regression test for the app's runtime GLSLC profile detection.

Compiles RuntimeShaderMap and its plain-JVM test directly, without Android or a device.
"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
APP = REPO / 'android/app/src'
SRC = APP / 'main/java/dev/peanuts/build/RuntimeShaderMap.java'
TEST = APP / 'jvmtest/java/dev/peanuts/build/RuntimeShaderMapJvmTest.java'


@unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'no JDK')
class RuntimeShaderMapDetection(unittest.TestCase):
    def test_mixed_static_and_runtime_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            compiled = subprocess.run(
                ['javac', '-encoding', 'UTF-8', '-d', tmp, str(SRC), str(TEST)],
                capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(compiled.returncode, 0, compiled.stdout + compiled.stderr)
            result = subprocess.run(
                ['java', '-cp', tmp, 'dev.peanuts.build.RuntimeShaderMapJvmTest'],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stdout.strip(), 'ok')


if __name__ == '__main__':
    unittest.main()
