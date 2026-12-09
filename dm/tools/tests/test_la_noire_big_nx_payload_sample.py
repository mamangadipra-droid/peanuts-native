import importlib.util
import pathlib
import struct
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_payload_sample.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_payload_sample", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
import sys
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def make_fixture(root):
    archive = root / "sample.big.nx"
    sidecar = root / "sample.big.nx.offsets.txt"
    raw = bytearray(0x180)
    raw[0x20:0x30] = b"0123456789ABCDEF"
    raw[0x40:0x50] = b"fedcba9876543210"
    struct.pack_into("<III", raw, 0x134, 2, 16, 0x100)
    struct.pack_into("<III", raw, 0x148, 4, 16, 0x200)
    struct.pack_into("<I", raw, 0x17C, 0x58)
    archive.write_bytes(raw)
    sidecar.write_text("32 : : first.chunk.nx\n64 : : second.chunk.nx\n", encoding="utf-8")
    return archive, sidecar


class PayloadSampleTests(unittest.TestCase):
    def test_reads_bounded_samples_without_mutating_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_fixture(root)
            before = archive.read_bytes()
            out = root / "out-new"
            report = MODULE.sample_payloads(archive, sidecar, out, [0, 1], sample_bytes=4, total_cap=8)
            self.assertEqual(report["total_bytes_read"], 8)
            self.assertEqual([x["bytes_read"] for x in report["samples"]], [4, 4])
            self.assertEqual(archive.read_bytes(), before)
            self.assertTrue((out / "sample-report.json").is_file())

    def test_refuses_existing_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_fixture(root)
            out = root / "already-exists"
            out.mkdir()
            with self.assertRaises(MODULE.SampleError):
                MODULE.sample_payloads(archive, sidecar, out, [0])

    def test_enforces_total_byte_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_fixture(root)
            with self.assertRaises(MODULE.SampleError):
                MODULE.sample_payloads(archive, sidecar, root / "cap", [0, 1],
                                       sample_bytes=256, total_cap=1)

    def test_rejects_bad_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_fixture(root)
            with self.assertRaises(MODULE.SampleError):
                MODULE.sample_payloads(archive, sidecar, root / "bad-index", [99])

    def test_rejects_duplicate_indices(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_fixture(root)
            with self.assertRaises(MODULE.SampleError):
                MODULE.sample_payloads(archive, sidecar, root / "duplicates", [0, 0])


if __name__ == "__main__":
    unittest.main()
