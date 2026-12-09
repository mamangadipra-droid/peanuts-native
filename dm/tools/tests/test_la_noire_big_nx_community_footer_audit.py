import importlib.util
import pathlib
import struct
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_community_footer_audit.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_community_footer_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def write_fixture(root, rows, records, trailer_distance):
    archive = root / "fixture.big.nx"
    sidecar = root / "fixture.big.nx.offsets.txt"
    raw = bytearray(0x400)
    for offset, payload in records:
        raw[offset:offset + len(payload)] = payload
    table_start = len(raw) - trailer_distance + 0x0c
    for index, (offset, packed, raw_size) in enumerate(rows):
        struct.pack_into("<III", raw, table_start + index * 0x14,
                         offset // 16, packed, raw_size)
    struct.pack_into("<I", raw, len(raw) - 4, trailer_distance)
    archive.write_bytes(raw)
    sidecar.write_text("".join(f"{off} : : {name}\n" for off, name in rows_sidecar), encoding="utf-8")
    return archive, sidecar


class CommunityFooterAuditTests(unittest.TestCase):
    def make_case(self, root, side_rows, footer_rows, trailer=0x60):
        archive = root / "fixture.big.nx"
        sidecar = root / "fixture.big.nx.offsets.txt"
        raw = bytearray(0x400)
        for index, (off, packed, raw_size) in enumerate(footer_rows):
            start = 0x400 - trailer + 0x0c + index * 0x14
            struct.pack_into("<III", raw, start, off // 16, packed, raw_size)
        struct.pack_into("<I", raw, 0x3fc, trailer)
        archive.write_bytes(raw)
        sidecar.write_text("".join(f"{off} : : {name}\n" for off, name in side_rows), encoding="utf-8")
        return archive, sidecar

    def test_derives_record_count_from_footer_not_sidecar_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            # 0x60 footer region = 0x0c prefix + 4 * 0x14 records? table span is
            # trailer - 0x0c - 4, hence 4 records for trailer 0x60.
            rows = [(0x100 + 0x20*i, f"physics/{i}.chunk.nx") for i in range(5)]
            footer = [(0x100 + 0x20*i, 8, 0x40) for i in range(4)]
            archive, sidecar = self.make_case(root, rows, footer)
            report, records, unmatched = MODULE.inspect(archive, sidecar)
            self.assertEqual(report["record_count"], 4)
            self.assertEqual(report["sidecar_matches"], 4)
            self.assertEqual(len(unmatched), 1)

    def test_rejects_non_integral_footer_record_array(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(root, [(0x100, "p/a")], [(0x100, 8, 4)], trailer=0x5f)
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect(archive, sidecar)

    def test_reports_out_of_bounds_packed_extent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(root, [(0x3f0, "p/a")], [(0x3f0, 0x40, 4)])
            report, _, _ = MODULE.inspect(archive, sidecar)
            self.assertEqual(len(report["invalid_packed_ranges"]), 1)

    def test_reports_overlapping_packed_extents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(
                root,
                [(0x100, "p/a"), (0x110, "p/b")],
                [(0x100, 0x20, 0), (0x110, 0x10, 0)],
            )
            report, _, _ = MODULE.inspect(archive, sidecar)
            self.assertTrue(report["overlap_pairs"])

    def test_raw_size_is_not_treated_as_an_archive_extent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(root, [(0x100, "p/a")], [(0x100, 8, 0xFFFFFFFF)])
            report, records, _ = MODULE.inspect(archive, sidecar)
            self.assertEqual(records[0].raw_size, 0xFFFFFFFF)
            self.assertEqual(report["invalid_packed_ranges"], [])

    def test_rejects_duplicate_or_unsorted_sidecar_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "fixture.big.nx"
            sidecar = root / "fixture.big.nx.offsets.txt"
            archive.write_bytes(bytearray(0x400))
            sidecar.write_text("32 : : a\n16 : : b\n", encoding="utf-8")
            with self.assertRaises(MODULE.FormatError):
                MODULE.inspect(archive, sidecar)


if __name__ == "__main__":
    unittest.main()
