import importlib.util
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "dm/tools/scripts/la_noire_glslc_symbol_probe.py"


def load_probe():
    spec = importlib.util.spec_from_file_location("la_noire_glslc_symbol_probe", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ProbeHelpers(unittest.TestCase):
    def test_parse_symbols_classifies_imports_and_definitions(self):
        probe = load_probe()
        rows = [
            ("glslcCompile", False, 0),
            ("glslcCompile", True, 1),
            ("glslcCompilePreSpecialize", True, 1),
            ("nvnBootstrapLoader", False, 0),
            ("ordinary", True, 1),
        ]
        imports, definitions = probe.classify_symbols(rows)
        self.assertEqual(imports, {"glslcCompile", "nvnBootstrapLoader"})
        self.assertEqual(definitions, {"glslcCompile", "glslcCompilePreSpecialize", "ordinary"})

    def test_shader_symbol_filter(self):
        probe = load_probe()
        self.assertTrue(probe.is_shader_symbol("glslcCompile"))
        self.assertTrue(probe.is_shader_symbol("_ZshaderCache"))
        self.assertFalse(probe.is_shader_symbol("_ZN2nn2os10WaitThreadE"))

    def test_summary_reports_expected_capture_path(self):
        probe = load_probe()
        result = probe.summarize({
            "main_imports": {"glslcCompile", "nvnBootstrapLoader"},
            "module_definitions": {"subsdk0": {"glslcCompile"}},
            "host_hooks": {"glslcCompile"},
        })
        self.assertEqual(result["graphics_marker"], "NVN")
        self.assertTrue(result["glslc_compile_import"])
        self.assertEqual(result["glslc_compile_definitions"], ["subsdk0"])
        self.assertTrue(result["host_glslc_force_wrapper"])


if __name__ == "__main__":
    unittest.main()
