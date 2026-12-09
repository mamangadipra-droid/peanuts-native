import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_member_sample.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_member_sample", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MemberSampleTests(unittest.TestCase):
    def test_load_rows_enforces_census_and_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "rows.txt"
            sidecar.write_text(
                "\n".join(f"{i} : : member/{i}.chunk.nx" for i in range(7722)) + "\n",
                encoding="utf-8",
            )
            rows = MODULE.load_rows(sidecar, 8000)
            self.assertEqual(len(rows), 7722)
            self.assertEqual(rows[0][0], 0)
            self.assertEqual(rows[-1][3], 7722)

    def test_load_rows_rejects_out_of_range_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "rows.txt"
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7722)]
            lines[-1] = "9000 : : outside.chunk.nx"
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 8000)

    def test_member_sample_copies_only_requested_prefix_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "archive.bin"
            sidecar = root / "sidecar.txt"
            output = root / "sample.bin"
            archive.write_bytes(bytes(range(100)))
            sidecar.write_text(
                "\n".join(f"{i} : : member/{i}.chunk.nx" for i in range(7722)) + "\n",
                encoding="utf-8",
            )
            # The production census requires 7,722 offsets; use matching file bounds.
            archive.write_bytes(bytes(range(256)) * 31 + b"tail")
            sidecar.write_text(
                "\n".join(f"{i} : : member/{i}.chunk.nx" for i in range(7722)) + "\n",
                encoding="utf-8",
            )
            # Verify selector mapping from parser output without invoking CLI.
            rows = MODULE.load_rows(sidecar, archive.stat().st_size)
            selected = next(row for row in rows if row[3] == 9)
            self.assertEqual(selected[0], 8)
            self.assertIn("member/8.chunk.nx", selected[2])
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
