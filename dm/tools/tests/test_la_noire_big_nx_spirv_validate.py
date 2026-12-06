import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_spirv_validate.py"
SPEC = importlib.util.spec_from_file_location("la_noire_spirv_validate", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def instruction(opcode, words=1):
    return struct.pack("<I", (words << 16) | opcode) + (b"\0" * ((words - 1) * 4))


class SpirvWindowValidation(unittest.TestCase):
    def test_valid_minimal_module(self):
        header = struct.pack("<5I", 0x07230203, 0x00010000, 0, 1, 0)
        status, detail = MODULE.validate_module(header + instruction(0))
        self.assertEqual(status, "STRUCTURALLY_VALID_WINDOW")
        self.assertIn("instructions=1", detail)

    def test_valid_module_at_non_word_aligned_file_offset(self):
        header = struct.pack("<5I", 0x07230203, 0x00010000, 0, 1, 0)
        status, detail = MODULE.validate_module(header + instruction(0))
        self.assertEqual(status, "STRUCTURALLY_VALID_WINDOW")
        self.assertIn("instructions=1", detail)

    def test_rejects_bad_magic(self):
        data = struct.pack("<5I", 0x12345678, 0x00010000, 0, 1, 0)
        self.assertEqual(MODULE.validate_module(data)[0], "BAD_MAGIC")

    def test_rejects_zero_word_count(self):
        data = struct.pack("<5I", 0x07230203, 0x00010000, 0, 1, 0) + struct.pack("<I", 0)
        self.assertEqual(MODULE.validate_module(data)[0], "ZERO_WORD_COUNT")

    def test_cli_archive_filter_discovers_nested_romfs_archive(self):
        import subprocess
        import sys
        import tempfile

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "romfs"
            nx = root / "final" / "nx"
            nx.mkdir(parents=True)
            archive = nx / "characters.big.nx"
            archive.write_bytes(b"\x00" * 64)
            (nx / "characters.big.nx.offsets.txt").write_text(
                "0 : : sample.chunk.nx\n", encoding="utf-8"
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(root), "--archive", "characters.big.nx"],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("indexed_rows_examined=1", result.stdout)

    def test_rejects_instruction_overrun(self):
        data = struct.pack("<5I", 0x07230203, 0x00010000, 0, 1, 0) + struct.pack("<I", (5 << 16) | 1)
        self.assertEqual(MODULE.validate_module(data)[0], "INSTRUCTION_OVERRUN")


if __name__ == "__main__":
    unittest.main()
