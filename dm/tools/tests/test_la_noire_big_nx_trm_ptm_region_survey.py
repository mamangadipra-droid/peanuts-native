from __future__ import annotations

import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_trm_ptm_region_survey.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_trm_ptm_region_survey", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def trm_with_ptm(ptm: bytes, *, offset: int = 0x20, total: int = 0x100) -> bytes:
    raw = bytearray(total)
    raw[:24] = b"trM#" + struct.pack("<IIIII", 1, total, total, 0, 0)
    raw[offset:offset + len(ptm)] = ptm
    return bytes(raw)


def ptm_terminal() -> bytes:
    # PTM v7 header whose pointer table starts and ends at 0x0c.
    return b"ptM#" + struct.pack("<II", 7, 12)


def ptm_one_block() -> bytes:
    # one u16 pointer entry followed by data; main points to end of table.
    body = struct.pack("<HH", 1, 0x24)
    return b"ptM#" + struct.pack("<II", 7, 16) + body + b"DATA"


class TrmPtmRegionSurveyTests(unittest.TestCase):
    def test_finds_and_validates_ptm_marker_in_trm_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "member.bin"
            path.write_bytes(trm_with_ptm(ptm_terminal()))
            result = MODULE.survey([path], window_bytes=64)
            self.assertEqual(result["files"][0]["ptm_marker_count"], 1)
            self.assertEqual(
                result["files"][0]["candidates"][0]["status"],
                "PTM_V7_CURSOR_MODEL_ACCEPTED_WITHIN_WINDOW",
            )

    def test_reports_incomplete_when_main_pointer_exceeds_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "member.bin"
            payload = b"ptM#" + struct.pack("<II", 7, 0x80)
            path.write_bytes(trm_with_ptm(payload))
            result = MODULE.survey([path], window_bytes=32)
            self.assertEqual(
                result["files"][0]["candidates"][0]["status"],
                "INCOMPLETE_WINDOW",
            )

    def test_rejects_bad_trm_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "member.bin"
            path.write_bytes(b"BAD!" + bytes(60))
            with self.assertRaises(MODULE.SurveyError):
                MODULE.survey([path])

    def test_rejects_duplicate_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "member.bin"
            path.write_bytes(trm_with_ptm(ptm_terminal()))
            with self.assertRaises(MODULE.SurveyError):
                MODULE.survey([path, path])

    def test_rejects_file_over_size_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "member.bin"
            path.write_bytes(trm_with_ptm(ptm_terminal(), total=MODULE.MAX_FILE_BYTES + 1))
            with self.assertRaises(MODULE.SurveyError):
                MODULE.survey([path])

    def test_rejects_too_many_ptm_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "member.bin"
            raw = bytearray(trm_with_ptm(ptm_terminal(), total=0x200))
            for offset in range(0x40, 0x40 + 65 * 4, 4):
                raw[offset:offset + 4] = b"ptM#"
            path.write_bytes(raw)
            with self.assertRaises(MODULE.SurveyError):
                MODULE.survey([path])


if __name__ == "__main__":
    unittest.main()
