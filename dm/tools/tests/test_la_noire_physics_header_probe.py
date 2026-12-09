import importlib.util
import pathlib
import struct
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_physics_header_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_physics_header_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PhysicsHeaderProbeTests(unittest.TestCase):
    def test_parse_sidecar_accepts_standard_and_packed_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "sample.offsets.txt"
            lines = ["0 : : root.chunk.nx"]
            lines.extend(f"{i * 16} : outer.chunkpack.nx : inner/{i}.chunk.nx" for i in range(1, 7722))
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            rows = MODULE.parse_index(path, 7722 * 16 + 1)
            self.assertEqual(len(rows), 7722)
            self.assertEqual(rows[0][0], "root.chunk.nx")
            self.assertEqual(rows[16][0], "inner/1.chunk.nx")

    def test_parse_sidecar_rejects_duplicate_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bad.offsets.txt"
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7721)]
            lines.append("1 : : duplicate.chunk.nx")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(MODULE.ProbeError):
                MODULE.parse_index(path, 10000)

    def test_parse_sidecar_rejects_out_of_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bad.offsets.txt"
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7722)]
            lines[-1] = "10000 : : outside.chunk.nx"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(MODULE.ProbeError):
                MODULE.parse_index(path, 10000)

    def test_probe_reports_known_header_tags_without_writing_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "sample.big.nx"
            sidecar = root / "sample.big.nx.offsets.txt"
            header = bytearray(0x200)
            header[:4] = MODULE.MAGIC
            struct.pack_into("<I", header, 4, 0x1234)
            header[0x20:0x24] = b"TAG0"
            header[0x28:0x34] = b"SDKV20150100"
            header[0x40:0x44] = b"WDATA"
            archive.write_bytes(header + b"\0" * 64)
            archive_size = archive.stat().st_size
            lines = ["0 : : root.chunk.nx"]
            lines.extend(f"{i} : : member/{i}.chunk.nx" for i in range(1, 7722))
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            # Keep all synthetic offsets inside the small fixture archive.
            # The parser must still enforce exactly 7,722 unique rows.
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7722)]
            lines[0] = "0 : : root.chunk.nx"
            lines[-1] = f"{archive_size - 1} : : last.chunk.nx"
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            before = archive.read_bytes()
            import contextlib
            import io
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                MODULE.inspect(archive, sidecar, [0], 0x200)
            rendered = output.getvalue()
            self.assertIn("MAGIC_03C551F1\tTrue", rendered)
            self.assertIn("TAG_TAG0\t['0x20']", rendered)
            self.assertIn("TAG_SDKV20150100\t['0x28']", rendered)
            self.assertIn("TAG_WDATA\t['0x40']", rendered)
            self.assertEqual(archive.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
