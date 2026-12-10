import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO / "dm" / "host" / "hle_sf.c"
HEADER = REPO / "dm" / "host" / "hle.h"

class HleServiceDiagnosticTests(unittest.TestCase):
    def test_big_stack_service_failure_uses_saved_guest_caller(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("HLE_FORCE_BIG(\"_ZN2nn2sf4hipc20ConnectToHipcService", source)
        self.assertIn("dm_bigstack_caller(__builtin_return_address(0))", source)
        self.assertIn("guest-caller=%p", source)
        self.assertNotIn("caller=%p; returning ResultNotRegistered", source)

    def test_big_stack_caller_helper_is_declared(self):
        header = HEADER.read_text(encoding="utf-8")
        self.assertIn("void *dm_bigstack_caller(void *ra);", header)

if __name__ == "__main__":
    unittest.main()
