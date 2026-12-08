import importlib.util
import pathlib
import struct
import tempfile
import unittest
from collections import defaultdict

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_tail_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_tail_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TailProbeHelpersTests(unittest.TestCase):
    def test_load_rows_uses_repository_parser_and_keeps_single_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sidecar = root / "sample.offsets.txt"
            lines = []
            for i in range(7722):
                lines.append(f"{i * 16} : : member/{i}.chunk.nx")
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            rows = MODULE.load_rows(sidecar, 7722 * 16 + 1)
            self.assertEqual(len(rows), 7722)
            self.assertEqual(rows[0][0], 0)
            self.assertEqual(rows[-1][0], 7721 * 16)

    def test_load_rows_rejects_duplicate_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sidecar = root / "bad.offsets.txt"
            lines = ["0 : : first.chunk.nx"]
            lines.extend(f"{i} : : member/{i}.chunk.nx" for i in range(1, 7721))
            lines.append("1 : : duplicate.chunk.nx")
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 10000)

    def test_load_rows_rejects_offsets_outside_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            sidecar = root / "bad.offsets.txt"
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7722)]
            lines[-1] = "99999 : : outside.chunk.nx"
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 50000)



    def test_probe_contains_alignment_sweep(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("for alignment in range(stride):", source)
        self.assertIn("alignment=0x{alignment:x}", source)

if __name__ == "__main__":
    unittest.main()
