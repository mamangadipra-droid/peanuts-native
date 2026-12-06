import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.survey_game_dump import safe_name, read_npdm, read_nso, survey

class SurveyTests(unittest.TestCase):
    def test_rejects_traversal(self):
        with self.assertRaises(ValueError):
            safe_name("../escape")

    def test_reads_nso_header(self):
        b=bytearray(0x100); b[:4]=b"NSO0"; b[0x40:0x50]=bytes(range(16))
        self.assertEqual(read_nso(bytes(b))["build_id"], bytes(range(16)).hex())

    def test_npdm_non_meta(self):
        self.assertEqual(read_npdm(b"bad"), (None,None))

    def test_title_allowlist_and_zip_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); zpath=root/"dump.zip"
            with zipfile.ZipFile(zpath,"w") as z:
                z.writestr("base/exefs/main", b"NSO0"+bytes(0xFC))
                z.writestr("base/exefs/main.npdm", b"bad")
                z.writestr("base/romfs/version.txt", "Patch=0")
            survey(zpath,"0100830004FB6000",root/"out")
            self.assertTrue((root/"out/survey.md").is_file())
            self.assertTrue((root/"out/manifest.json").is_file())
            with self.assertRaises(ValueError):
                survey(zpath,"0000000000000000",root/"bad")

if __name__ == "__main__":
    unittest.main()
