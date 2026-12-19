"""Static contract checks for the AArch64 big-stack entry; runtime coverage is t_bigstack on ARM64."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]


class BigstackContract(unittest.TestCase):
    def test_entry_uses_explicit_stack_slot_count(self):
        source = (ROOT / 'dm/host/hle_bigstack.c').read_text()
        self.assertIn('sub sp, sp, #0xb0', source)
        self.assertIn('str x15, [sp, #0xa0]', source)
        self.assertIn('ldr x13, [x9, #0xa0]', source)
        self.assertIn('cbz x13, 2f', source)
        self.assertIn('ldr x11, [x9, #0xb0]', source)
        self.assertIn('cmp x13, #1', source)
        self.assertIn('ldr x12, [x9, #0xb8]', source)
        self.assertLess(source.index('cmp x13, #1'), source.index('ldr x12, [x9, #0xb8]'))
        self.assertLess(source.index('cbz x13, 2f'), source.index('ldr x11, [x9, #0xb0]'))
        self.assertNotIn('ldp x11, x12, [x9, #0xa0]', source)
        self.assertIn('stp xzr, xzr, [sp]', source)
        self.assertIn('*sp_out = frame + 0xb0;', source)
        self.assertIn('ldr x9, [sp, #96]', source)
        self.assertIn('add sp, sp, #0xb0', source)

    def test_macro_declares_zero_one_or_two_slots(self):
        source = (ROOT / 'dm/host/hle.h').read_text()
        self.assertIn('#define HLE_FORCE_BIG_N(n,', source)
        self.assertIn('_Static_assert((n) >= 0 && (n) <= 2', source)
        self.assertIn('mov x15, #" #n', source)
        self.assertIn('HLE_FORCE_BIG_N(0, mangled, why, ret, cname, __VA_ARGS__)', source)

    def test_guard_page_covers_both_stack_ends_and_zero_slot_top(self):
        source = (ROOT / 'dm/host/tests/t_bigstack.c').read_text()
        self.assertIn('guard + size + guard', source)
        self.assertIn('mprotect(m + guard + size, guard, PROT_NONE)', source)
        self.assertIn('uintptr_t guest_sp = g_hi;', source)
        self.assertIn('HLE_FORCE_BIG_N(1,', source)
        self.assertIn('HLE_FORCE_BIG_N(2,', source)
        self.assertIn('call_on10(a10, g_hi, probe9_bs)', source)
        self.assertIn('call_on10(a10, g_hi, probe10_bs)', source)


if __name__ == '__main__':
    unittest.main()
