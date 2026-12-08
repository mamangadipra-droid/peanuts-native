import importlib.util
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "la_noire_glslc_symbol_probe.py"


def load_probe():
    spec = importlib.util.spec_from_file_location("la_noire_glslc_symbol_probe", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class GLSLCSymbolProbeTests(unittest.TestCase):
    def test_classify_symbols_separates_imports_from_definitions(self):
        probe = load_probe()
        imports, definitions = probe.classify_symbols([
            ("glslcCompile", False, 0),
            ("glslcCompile", True, 1),
            ("nvnBootstrapLoader", False, 0),
            ("ordinary", True, 1),
        ])
        self.assertEqual(imports, {"glslcCompile", "nvnBootstrapLoader"})
        self.assertEqual(definitions, {"glslcCompile", "ordinary"})

    def test_shader_filter_does_not_match_unrelated_symbols(self):
        probe = load_probe()
        self.assertTrue(probe.is_shader_symbol("glslcCompile"))
        self.assertTrue(probe.is_shader_symbol("_ZshaderCache"))
        self.assertFalse(probe.is_shader_symbol("_ZN2nn2os10WaitThreadE"))

    def test_summary_requires_all_three_runtime_evidence_parts(self):
        probe = load_probe()
        complete = probe.summarize({
            "main_imports": {"nvnBootstrapLoader", "glslcCompile"},
            "module_definitions": {"subsdk0": {"glslcCompile"}},
            "host_hooks": {"glslcCompile"},
        })
        self.assertEqual(complete["graphics_marker"], "NVN")
        self.assertTrue(complete["glslc_compile_import"])
        self.assertEqual(complete["glslc_compile_definitions"], ["subsdk0"])
        self.assertTrue(complete["host_glslc_force_wrapper"])

    def test_summary_marks_missing_symbol_evidence(self):
        probe = load_probe()
        incomplete = probe.summarize({
            "main_imports": set(),
            "module_definitions": {},
            "host_hooks": set(),
        })
        self.assertEqual(incomplete["graphics_marker"], "NOT_CONFIRMED")
        self.assertFalse(incomplete["glslc_compile_import"])
        self.assertEqual(incomplete["glslc_compile_definitions"], [])
        self.assertFalse(incomplete["host_glslc_force_wrapper"])


if __name__ == "__main__":
    unittest.main()
