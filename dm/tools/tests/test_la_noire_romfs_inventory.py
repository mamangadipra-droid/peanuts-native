import ast
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_romfs_inventory.py"


class RomfsInventorySyntaxTests(unittest.TestCase):
    def test_inventory_script_is_valid_python(self):
        source = SCRIPT.read_text(encoding="utf-8")
        ast.parse(source, filename=str(SCRIPT))

    def test_documentation_is_not_appended_after_main_guard(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("Full `props.big.nx` sidecar cross-check", source)
        self.assertNotIn("## Next read-only inventory pass", source)


if __name__ == "__main__":
    unittest.main()
