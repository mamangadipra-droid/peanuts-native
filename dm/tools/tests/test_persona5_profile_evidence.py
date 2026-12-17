# Tests for the experimental Persona 5 Strikers profile
#
# These checks are metadata guardrails only. Runtime memory remains provisional
# until the normal ExeFS/NPDM profile generation and heap check are run.

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROFILE = ROOT / "games" / "0100801011C3E000"

sys.path.insert(0, str(ROOT / "games"))
from profile_guess import heap_signals  # noqa: E402


class Persona5StrikersProfileEvidence(unittest.TestCase):
    def test_profile_identity_and_modules_match_the_reported_build(self):
        text = (PROFILE / "game.tsv").read_text()
        self.assertIn("title_id\t0100801011C3E000", text)
        self.assertIn(
            "build\tv0\t1.0.0\tmain=c4df04f647bdc727926348bd9a9918c8"
            "\tsubsdk0=721b196b95fde7248f270bdbcad7ac53"
            "\tsdk=0444aea83c4abc8f12a7ac7ba5c0dd3a",
            text,
        )
        self.assertIn("modules\tmain subsdk0 sdk", text)

    def test_unmeasured_memory_values_are_explicitly_provisional(self):
        text = (PROFILE / "game.tsv").read_text()
        self.assertIn(
            "# Provisional values from the earlier profile; require on-device validation.",
            text,
        )
        for key in ("mem_reserve", "mem_alias", "mem_stack", "app_pool", "sys_resource"):
            self.assertRegex(text, rf"(?m)^{key}\t")

    def test_partial_profile_does_not_crash_heap_signals(self):
        profile = {"mem_used": "0x4000000"}
        self.assertEqual(heap_signals("", profile), {})
        self.assertEqual(
            heap_signals("SetHeapSize OOM: req 0x86000000 > cap 0x68000000\\n", profile),
            {},
        )
        self.assertEqual(
            heap_signals("[mem] alias region mapped up to +4.20 GB\\n", profile),
            {},
        )

    def test_device_pool_fit_signal_sets_the_profile_used_memory(self):
        log = (
            "[dm] [mem] SetHeapSize 0xc9400000 + modules 0x4200000 "
            "> app pool 0xcd500000 (used memory reported 0x4000000 + bss 0)\n"
        )
        signals = heap_signals(log, {"mem_used": "0x4000000"})
        self.assertEqual(signals["mem_used"][0], "0x4600000")
        profile = (PROFILE / "game.tsv").read_text()
        self.assertIn("mem_used\t0x4600000", profile)

    def test_startup_crash_record_does_not_claim_a_root_cause(self):
        text = (PROFILE / "README.md").read_text()
        self.assertIn("SIGSEGV", text)
        self.assertIn("SEGV_MAPERR", text)
        self.assertIn("0x9fff30", text)
        self.assertIn("main+0x4c3d40", text)
        self.assertIn("does **not** establish", text)
        self.assertIn("not the helper's `SetHeapSize OOM:", text)
        self.assertIn("0xc9400000 + modules 0x4200000 > app pool 0xcd500000", text)
        self.assertIn("mem_used=0x4600000", text)
        self.assertIn("not the host heap-check result", text)
        self.assertIn("retrying in 2 MiB decrements", text)
        self.assertIn("does not show whether the retry succeeded", text)

    def test_disassembly_records_the_null_region_base_path(self):
        text = (PROFILE / "README.md").read_text()
        self.assertIn("main+0x4c3d40: str x10, [x9]", text)
        self.assertIn("main+0x4c3d34: add x9, x0, x1", text)
        self.assertIn("0x00a00000 - 0xd0", text)
        self.assertIn("main+0x68cfe0", text)
        self.assertIn("selector/index 0", text)
        self.assertIn("getter at `main+0x68cfe0` later returns slot 0 as null", text)
        self.assertIn("nine-slot **memory-region table**", text)
        self.assertIn("main+0x68d5a0", text)
        self.assertIn("main+0x68d8d0", text)
        self.assertIn("0x36400000", text)
        self.assertIn("0x100000", text)
        self.assertIn("host allocation callback", text)
        self.assertIn("allocation did not yield a pointer", text)


    def test_region_allocator_probe_sites_are_safe_and_report_the_result(self):
        text = (PROFILE / "README.md").read_text()
        self.assertIn(
            "DM_PROBE=main:3f0,main:404,main:502480,main:5024a0,main:5024b0,main:5024bc,main:5024c8,main:68d5d8",
            text,
        )
        for site in ("502480", "5024a0", "5024b0", "5024bc", "5024c8", "68d5d8"):
            self.assertIn(f"`main+0x{site}`", text)
        self.assertIn("`main+0x404`", text)
        self.assertIn("AllocateMemoryBlock", text)
        self.assertIn("reached only when `AllocateMemoryBlock` returns success", text)
        self.assertIn("the following call to `main+0x220`", text)
        self.assertIn("`main+0x408` instruction is `adrp x0`", text)
        self.assertIn("not a safe probe site", text)
        self.assertIn("installed but never hit", text)
        self.assertIn("pool-size guard being zero", text)
        self.assertIn("not evidence by itself", text)

    def test_heap_values_must_come_from_the_normal_heap_check(self):
        text = (PROFILE / "README.md").read_text()
        self.assertIn("profile_guess.heap_signals", text)
        self.assertIn("raw log", text)
        self.assertIn("Do not infer a replacement memory layout", text)


if __name__ == "__main__":
    unittest.main()
