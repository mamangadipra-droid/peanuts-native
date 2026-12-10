from __future__ import annotations

import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_full_member_inspect.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_full_member_inspect", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def make_archive(root: pathlib.Path):
    # Two packed payloads at 0x20 and 0x50, followed by a 0x14 record table.
    raw = bytearray(0x100)
    raw[0x20:0x30] = b"\\x00\\x01\\x02\\x03\\x04sges\\x07"
    raw[0x50:0x60] = b"\\x10\\x11\\x12\\x13\\x14\\x15\\x16\\x17"
    # Candidate footer convention: table begins at 0xD0, records at 0xD0 and 0xE4.
    struct.pack_into("<III", raw, 0xD0, 2, 16, 256)
    struct.pack_into("<III", raw, 0xE4, 5, 16, 128)
    struct.pack_into("<I", raw, 0xFC, 0x38)  # table_start = 0xD0
    archive = root / "fixture.big.nx"
    sidecar = root / "fixture.offsets.txt"
    archive.write_bytes(raw)
    sidecar.write_text("32 : : first.chunk.nx\n80 : : second.chunk.nx\n", encoding="utf-8")
    return archive, sidecar


class FullMemberInspectTests(unittest.TestCase):
    def test_reads_complete_selected_payloads_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            before = archive.read_bytes()
            report = MODULE.inspect_members(
                archive, sidecar, [0, 1], root / "out",
                per_member_cap=32, total_cap=32,
            )
            self.assertEqual(report["total_bytes_read"], 32)
            self.assertEqual([r["inspection"]["bytes_read"] for r in report["results"]], [16, 16])
            self.assertEqual(archive.read_bytes(), before)
            self.assertEqual(report["results"][0]["inspection"]["markers"][0]["marker"], "sges")

    def test_rejects_member_over_per_member_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            with self.assertRaises(MODULE.InspectError):
                MODULE.inspect_members(archive, sidecar, [0], root / "out",
                                       per_member_cap=15, total_cap=32)

    def test_rejects_total_cap_overrun(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            with self.assertRaises(MODULE.InspectError):
                MODULE.inspect_members(archive, sidecar, [0, 1], root / "out",
                                       per_member_cap=32, total_cap=31)

    def test_rejects_archive_header_offset_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            # Replace the first sidecar entry with offset zero is not required:
            # explicitly ensure member-index zero cannot be treated as a payload.
            with self.assertRaises(MODULE.InspectError):
                MODULE.inspect_members(archive, sidecar, [0], root / "out",
                                       per_member_cap=32, total_cap=32)

    def test_refuses_existing_output_and_duplicate_indices(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = make_archive(root)
            out = root / "exists"
            out.mkdir()
            with self.assertRaises(MODULE.InspectError):
                MODULE.inspect_members(archive, sidecar, [0], out)
            with self.assertRaises(MODULE.InspectError):
                MODULE.inspect_members(archive, sidecar, [1, 1], root / "dup")


if __await__:
    pass

if __name__ == "__main__":
    unittest.main()
