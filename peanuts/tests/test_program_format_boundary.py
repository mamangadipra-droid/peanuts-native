"""Guard the build boundary between legacy PSO records and PNTPGRP3."""

from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[2]
GRADLE = ROOT / "android/app/build.gradle"


def is_legacy_program_blob(data: bytes) -> bool:
    """Mirror the fail-closed format decision in android/app/build.gradle."""
    has_v3_magic = len(data) >= 8 and data[:8] == b"PNTPGRP3"
    return not has_v3_magic and len(data) % 64 == 0


class ProgramFormatBoundaryTests(unittest.TestCase):
    def test_three_record_v3_blob_is_64_byte_aligned_but_not_legacy(self):
        blob = b"PNTPGRP3" + struct.pack("<Q", 144) + bytes(3 * 144)
        self.assertEqual(len(blob), 448)
        self.assertEqual(len(blob) % 64, 0)
        self.assertFalse(is_legacy_program_blob(blob))

    def test_legacy_64_byte_records_remain_accepted(self):
        self.assertTrue(is_legacy_program_blob(bytes(64)))
        self.assertTrue(is_legacy_program_blob(bytes(3 * 64)))

    def test_malformed_v3_magic_is_rejected_not_reinterpreted(self):
        blob = b"PNTPGRP3" + bytes(56)
        self.assertEqual(len(blob), 64)
        self.assertFalse(is_legacy_program_blob(blob))

    def test_gradle_checks_v3_magic_before_legacy_alignment(self):
        source = GRADLE.read_text(encoding="utf-8")
        start = source.index('byte[] programBytes = progs.bytes')
        end = source.index('new File(o, "${g}.programs").bytes = programBytes', start)
        block = source[start:end]
        magic_check = block.index("hasPntpgrp3")
        rejection = block.index("if (hasPntpgrp3)")
        legacy_check = block.index("programBytes.length % 64")
        self.assertLess(magic_check, rejection)
        self.assertLess(rejection, legacy_check)
        self.assertIn("only supports legacy 64-byte records", block)


if __name__ == "__main__":
    unittest.main()
