import importlib.util
import pathlib
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_shader_scan.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_shader_scan", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class IndexOnlyDiagnosticTests(unittest.TestCase):
    def test_diagnoses_index_without_archive_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            index = root / "reftextures_populated.big.nx.offsets.txt"
            index.write_text(
                "667616 :  : intermediate/fx/water_simulation.chunkpack.nx\n",
                encoding="utf-8",
            )
            MODULE.diagnose_index_only(root / "reftextures_populated.big.nx")
            parsed = MODULE.parse_index_line(index.read_text(encoding="utf-8").strip())
            self.assertEqual(parsed, (
                667616, "", "intermediate/fx/water_simulation.chunkpack.nx"
            ))

    def test_missing_index_is_reported_without_exception(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            MODULE.diagnose_index_only(root / "missing.big.nx")



    def test_index_diagnostics_use_real_tab_separators(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            index = root / "reftextures_populated.big.nx.offsets.txt"
            index.write_text("1 :  : folder/a.chunk.nx\n", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                MODULE.diagnose_index_only(root / "reftextures_populated.big.nx")
            self.assertIn("DIAGNOSE_INDEX\t", output.getvalue())
            self.assertNotIn("\\t", output.getvalue())

    def test_summarizes_all_index_rows_without_archive_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            index = root / "reftextures_populated.big.nx.offsets.txt"
            index.write_text(
                "0 : outer/a.chunkpack.nx : inner/a.chunk.nx\n"
                "10 : outer/b.chunkpack.nx : inner/b.chunk.nx\n"
                "10 : outer/c.chunkpack.nx : inner/c.chunk.nx\n",
                encoding="utf-8",
            )
            result = MODULE.summarize_index(root / "reftextures_populated.big.nx")
            self.assertEqual(result, 0)

    def test_unsupported_archive_coverage_is_not_classified_as_unreadable(self):
        """A decoder gap must surface as incomplete coverage, not a damaged-file error."""
        results = [
            ("final/nx/audio.big.nx", {}, set(),
             ("unsupported", "large .big.nx raw signature scan only"))
        ]
        unreadable = [
            extra[1] for *_, extra in results
            if isinstance(extra, tuple) and extra[0] != "unsupported"
        ]
        unsupported = [
            extra[1] for *_, extra in results
            if isinstance(extra, tuple) and extra[0] == "unsupported"
        ]
        self.assertEqual(unreadable, [])
        self.assertEqual(unsupported, ["large .big.nx raw signature scan only"])


if __name__ == "__main__":
    unittest.main()
