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


if __name__ == "__main__":
    unittest.main()
