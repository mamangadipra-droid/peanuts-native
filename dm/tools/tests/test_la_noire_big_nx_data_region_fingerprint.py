from __future__ import annotations

import pathlib
import struct
import tempfile
import unittest

from scripts.la_noire_big_nx_data_region_fingerprint import (
    MAX_TOTAL_READ, MAX_WINDOW, FingerprintError, MemberSpec, inspect_regions,
)


def make_member(payload: bytes) -> bytes:
    header = b"trM#" + struct.pack("<IIIII", 1, len(payload), 0x1234, 0, 0)
    return header + payload


class PostHeaderFingerprintTests(unittest.TestCase):
    def test_fingerprints_post_header_without_mutating_archive(self):
        members = [make_member(bytes(range(64))), make_member(b"\x00ABCD" * 12)]
        with tempfile.TemporaryDirectory() as temp:
            archive = pathlib.Path(temp) / "sample.big.nx"
            archive.write_bytes(b"".join(members))
            before = archive.read_bytes()
            report = inspect_regions(
                archive,
                [MemberSpec("a", 0, len(members[0])),
                 MemberSpec("b", len(members[0]), len(members[1]))],
                window_bytes=32, total_read_cap=64,
            )
            self.assertEqual(report["member_count"], 2)
            self.assertEqual(report["total_bytes_read"], 64)
            self.assertEqual(report["results"][0]["fingerprint"]["bytes_read"], 32)
            self.assertEqual(archive.read_bytes(), before)

    def test_detects_known_marker_in_window(self):
        member = make_member(b"\x00\x00sges\x01\x02")
        with tempfile.TemporaryDirectory() as temp:
            archive = pathlib.Path(temp) / "sample.big.nx"
            archive.write_bytes(member)
            report = inspect_regions(
                archive, [MemberSpec("marker", 0, len(member))],
                window_bytes=16, total_read_cap=16,
            )
            self.assertEqual(report["results"][0]["fingerprint"]["markers"],
                             [{"marker": "sges", "offset": 2}])

    def test_rejects_non_trm_member(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = pathlib.Path(temp) / "sample.big.nx"
            archive.write_bytes(b"NOPE" + bytes(80))
            with self.assertRaises(FingerprintError):
                inspect_regions(archive, [MemberSpec("bad", 0, 84)])

    def test_rejects_bad_bounds_and_windows(self):
        member = make_member(b"A" * 40)
        with tempfile.TemporaryDirectory() as temp:
            archive = pathlib.Path(temp) / "sample.big.nx"
            archive.write_bytes(member)
            with self.assertRaises(FingerprintError):
                inspect_regions(archive, [MemberSpec("bad", 1, len(member))])
            with self.assertRaises(FingerprintError):
                inspect_regions(archive, [MemberSpec("bad", 0, len(member))],
                                window_bytes=MAX_WINDOW + 1)
            with self.assertRaises(FingerprintError):
                inspect_regions(archive, [MemberSpec("bad", 0, len(member))],
                                window_bytes=16, total_read_cap=MAX_TOTAL_READ + 1)

    def test_rejects_duplicate_labels_and_total_cap_overrun(self):
        member = make_member(b"B" * 40)
        with tempfile.TemporaryDirectory() as temp:
            archive = pathlib.Path(temp) / "sample.big.nx"
            archive.write_bytes(member * 2)
            specs = [MemberSpec("same", 0, len(member)),
                     MemberSpec("same", len(member), len(member))]
            with self.assertRaises(FingerprintError):
                inspect_regions(archive, specs, window_bytes=16, total_read_cap=32)
            with self.assertRaises(FingerprintError):
                inspect_regions(
                    archive,
                    [MemberSpec("a", 0, len(member)), MemberSpec("b", len(member), len(member))],
                    window_bytes=32, total_read_cap=32,
                )


if __name__ == "__main__":
    unittest.main()
