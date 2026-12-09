import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_member_sample.py"


class MemberSampleTests(unittest.TestCase):
    def make_inputs(self, root: pathlib.Path):
        archive = root / "archive.bin"
        sidecar = root / "sidecar.txt"
        # Enough bytes for 7,722 valid unique offsets and small test samples.
        archive_data = bytes((i % 251 for i in range(8000)))
        archive.write_bytes(archive_data)
        sidecar.write_text(
            "\n".join(f"{i} : container : member/{i}.chunk.nx" for i in range(7722)) + "\n",
            encoding="utf-8",
        )
        return archive, sidecar, archive_data

    def run_sampler(self, archive, sidecar, output, *extra):
        return subprocess.run(
            [
                sys.executable, str(SCRIPT), str(archive),
                "--sidecar", str(sidecar),
                "--line", "9",
                "--bytes", "0x20",
                "--output", str(output),
                *extra,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_cli_copies_requested_prefix_to_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar, archive_data = self.make_inputs(root)
            output = root / "sample.bin"
            result = self.run_sampler(archive, sidecar, output)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(output.read_bytes(), archive_data[8:8 + 0x20])
            self.assertIn("SIDE_LINE\t9", result.stdout)
            self.assertIn("OFFSET\t0x8", result.stdout)

    def test_load_rows_rejects_non_monotonic_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar, _ = self.make_inputs(root)
            rows = sidecar.read_text(encoding="utf-8").splitlines()
            # Keep every offset unique and in range while swapping two rows.
            rows[8], rows[9] = rows[9], rows[8]
            sidecar.write_text("\\n".join(rows) + "\\n", encoding="utf-8")
            output = root / "must-not-exist.bin"
            result = self.run_sampler(archive, sidecar, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("sidecar offsets must be strictly increasing", result.stderr)
            self.assertFalse(output.exists())

    def test_cli_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar, _ = self.make_inputs(root)
            output = root / "sample.bin"
            output.write_bytes(b"keep")
            result = self.run_sampler(archive, sidecar, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(output.read_bytes(), b"keep")

    def test_cli_refuses_source_overwrite_and_eof_crossing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar, original = self.make_inputs(root)
            result = self.run_sampler(archive, sidecar, archive)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(archive.read_bytes(), original)
            output = root / "crossing.bin"
            result = subprocess.run(
                [
                    sys.executable, str(SCRIPT), str(archive),
                    "--sidecar", str(sidecar),
                    "--line", "7722",
                    "--bytes", "0x200",
                    "--output", str(output),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
