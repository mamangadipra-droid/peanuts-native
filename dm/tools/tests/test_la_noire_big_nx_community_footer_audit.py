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

    def test_record_count_uses_footer_capacity_not_sidecar_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            rows = [(0x100 + 0x20*i, f"physics/{i}.chunk.nx") for i in range(5)]
            footer = [(0x100 + 0x20*i, 8, 0x40) for i in range(4)]
            archive, sidecar = self.make_case(root, rows, footer)
            report, records, unmatched = MODULE.inspect(archive, sidecar)
            self.assertEqual(report["record_count"], 4)
            self.assertEqual(report["sidecar_matches"], 4)
            self.assertEqual(len(unmatched), 1)

    def test_real_candidate_trailer_derives_3613_records(self):
        first, count, last = MODULE.derive_record_count(8_472_138_912, 0x11A50)
        self.assertEqual(count, 3613)
        self.assertEqual(first, 8_472_138_912 - 0x11A50 + 0x0C)
        self.assertLessEqual(first + (count - 1) * 0x14, last)
        self.assertGreater(first + count * 0x14, last)

    def test_rejects_footer_without_room_for_record(self):
        with self.assertRaises(MODULE.FormatError):
            MODULE.derive_record_count(0x100, 0x1B)

    def test_reports_out_of_bounds_packed_extent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(root, [(0x3f0, "p/a")], [(0x3f0, 0x40, 0)])
            report, _, _ = MODULE.inspect(archive, sidecar)
            self.assertEqual(len(report["invalid_payload_ranges"]), 1)

    def test_reports_overlapping_main_and_raw_payload_extents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(
                root,
                [(0x100, "p/a"), (0x110, "p/b")],
                [(0x100, 8, 0x18), (0x110, 8, 0)],
            )
            report, _, _ = MODULE.inspect(archive, sidecar)
            self.assertTrue(report["overlap_pairs"])

    def test_raw_payload_is_checked_as_adjacent_extent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(root, [(0x100, "p/a")], [(0x100, 8, 16)])
            report, records, _ = MODULE.inspect(archive, sidecar)
            self.assertEqual(records[0].raw_size, 16)
            self.assertEqual(report["invalid_payload_ranges"], [])

    def test_no_raw_sentinel_is_not_read_as_a_four_gib_extent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive, sidecar = self.make_case(
                root, [(0x100, "p/a")], [(0x100, 8, MODULE.NO_RAW_SENTINEL)]
            )
            report, _, _ = MODULE.inspect(archive, sidecar)
            self.assertEqual(report["raw_size_sentinel"], 1)
            self.assertEqual(report["unknown_raw_extent_records"], [0])
            self.assertEqual(report["invalid_payload_ranges"], [])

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
