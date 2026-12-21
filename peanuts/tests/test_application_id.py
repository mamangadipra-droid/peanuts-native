import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
GRADLE = (ROOT / "android/app/build.gradle").read_text()
MANIFEST = (ROOT / "android/app/src/main/AndroidManifest.xml").read_text()
UPDATER = (ROOT / "android/app/src/main/java/dev/nxnative/android/Updater.java").read_text()
FRONTENDS = (ROOT / "peanuts-docs/development/android/FRONTENDS.md").read_text()

class ApplicationIdTests(unittest.TestCase):
    def test_production_application_id(self):
        self.assertIn(
            'applicationId ((nxApp == "peanuts" && nxAppId == "peanuts") ? "com.mamangadipra.peanutsnative"',
            GRADLE,
        )

    def test_namespace_is_preserved(self):
        self.assertIn("namespace 'dev.nxnative.android'", GRADLE)

    def test_other_apps_keep_their_own_package_mapping(self):
        self.assertIn('"dev.nxnative.android.$nxAppId"', GRADLE)
        self.assertIn('nxApp ? "dev.nxnative.android.$nxAppId" : "dev.nxnative.android"', GRADLE)
        self.assertIn("def nxAppId = providers.gradleProperty('nxAppId').getOrElse(nxApp)", GRADLE)
        self.assertNotIn('"com.mamangadipra.peanutsnative"', GRADLE.replace(
            'applicationId ((nxApp == "peanuts" && nxAppId == "peanuts") ? "com.mamangadipra.peanutsnative"',
            ''
        ))

    def test_release_default_is_unchanged(self):
        self.assertIn("getOrElse('false') == 'true'", GRADLE)
        self.assertIn("versionName nxVersion", GRADLE)

    def test_launcher_alias_follows_application_id(self):
        self.assertIn('android:name="${applicationId}.Launch"', MANIFEST)
        self.assertIn('android:name="dev.peanuts.launch.LaunchActivity"', MANIFEST)

    def test_updater_uses_production_package(self):
        self.assertIn(
            'BuildConfig.APPLICATION_ID.equals("com.mamangadipra.peanutsnative")',
            UPDATER,
        )

    def test_frontend_documentation_uses_new_package(self):
        self.assertIn("com.mamangadipra.peanutsnative", FRONTENDS)

if __name__ == "__main__":
    unittest.main(verbosity=2)
