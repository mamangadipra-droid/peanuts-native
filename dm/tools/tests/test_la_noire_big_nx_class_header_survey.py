import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_class_header_survey.py"
SPEC = importlib.util.spec_from_file_location("class_header_survey", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ClassHeaderSurveyTests(unittest.TestCase):
    def test_classifies_literal_suffixes_only(self):
        self.assertEqual(MODULE.classify("x/a.graphics.pvscell.chunk.nx"), "graphics_pvscell")
        self.assertEqual(MODULE.classify("x/a.physics.chunk.nx"), "physics")
        self.assertEqual(MODULE.classify("x/a.chunk.nx"), "generic_chunk")
        self.assertEqual(MODULE.classify("x/a.env.chunk.nx"), "env")
        self.assertEqual(MODULE.classify("x/a.chunkpack.nx"), "chunkpack")
        self.assertEqual(MODULE.classify("x/a.chunk.nx/nested"), "other")

    def test_parses_simple_and_container_index_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "index.txt"
            sidecar.write_text(
                "0 :  : intermediate/chunks/a.chunk.nx\n"
                "16 : outer.chunkpack.nx : inner/b.chunk.nx\n",
                encoding="utf-8",
            )
            rows = MODULE.parse_rows(sidecar, 64)
            self.assertEqual(rows[0][0:3], (0, "", "intermediate/chunks/a.chunk.nx"))
            self.assertEqual(rows[1][0:3], (16, "outer.chunkpack.nx", "inner/b.chunk.nx"))

    def test_rejects_duplicates_unparsed_and_out_of_bounds(self):
        for content, size in (
            ("0 :  : a.chunk.nx\n0 :  : b.chunk.nx\n", 64),
            ("invalid row\n", 64),
            ("64 :  : a.chunk.nx\n", 64),
        ):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as tmp:
                sidecar = pathlib.Path(tmp) / "index.txt"
                sidecar.write_text(content, encoding="utf-8")
                with self.assertRaises(MODULE.SurveyError):
                    MODULE.parse_rows(sidecar, size)

    def test_selection_is_deterministic_and_evenly_spaced(self):
        rows = [(i * 16, "", f"x/{i}.chunk.nx", i + 1) for i in range(10)]
        selected = MODULE.deterministic_sample(rows, "generic_chunk", 4)
        self.assertEqual([row[0] for row in selected], [0, 48, 96, 144])

    def test_signature_positions_are_exact_and_multiple(self):
        data = b"xxTAG0yyTAG0" + bytes.fromhex("03c551f1")
        found = MODULE.signature_positions(data)
        self.assertEqual(found["TAG0"], [2, 8])
        self.assertEqual(found["03c551f1"], [10])

    def test_cli_reads_fixed_windows_only_and_reports_done(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "archive.nx"
            sidecar = root / "index.txt"
            archive.write_bytes(bytes(range(256)) * 2)
            sidecar.write_text(
                "0 :  : intermediate/chunks/generic/a.chunk.nx\n"
                "16 :  : intermediate/chunks/graphics/a.graphics.pvscell.chunk.nx\n",
                encoding="utf-8",
            )
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = MODULE.main([
                    str(archive), "--sidecar", str(sidecar),
                    "--header-size", "0x40", "--samples", "1",
                    "--category", "generic_chunk", "--category", "graphics_pvscell",
                ])
            self.assertEqual(result, 0)
            text = output.getvalue()
            self.assertIn("SAMPLES_READ\t2", text)
            self.assertIn("DONE_READ_ONLY", text)
            self.assertIn("HEADER_READ_SIZE\t64", text)


if __name__ == "__main__":
    unittest.main()
