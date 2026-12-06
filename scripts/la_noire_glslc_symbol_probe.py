#!/usr/bin/env python3
"""Inspect L.A. Noire ExeFS dynamic symbols relevant to NVN and GLSLC.

Usage:
  python3 scripts/la_noire_glslc_symbol_probe.py <repo dm/host dir> <ExeFS dir>

This reads actual NSO dynamic-symbol tables. It does not infer imports or
exports from strings and does not modify the supplied game dump.
"""
import os
import sys


def classify_symbols(rows):
    """Separate imports and definitions returned by nso_syms.dynsyms()."""
    imports = {name for name, defined, _ in rows if not defined}
    definitions = {name for name, defined, _ in rows if defined}
    return imports, definitions


def is_shader_symbol(name):
    """Return whether a dynamic symbol name is shader/GLSLC related."""
    lowered = name.lower()
    return "glslc" in lowered or "shader" in lowered


def summarize(data):
    """Build a compact evidence summary from parsed dynamic symbols."""
    imports = set(data["main_imports"])
    module_definitions = data["module_definitions"]
    compile_modules = sorted(
        module for module, symbols in module_definitions.items()
        if "glslcCompile" in symbols
    )
    return {
        "graphics_marker": (
            "NVN" if "nvnBootstrapLoader" in imports else "NOT_CONFIRMED"
        ),
        "glslc_compile_import": "glslcCompile" in imports,
        "glslc_compile_definitions": compile_modules,
        "host_glslc_force_wrapper": "glslcCompile" in data["host_hooks"],
    }


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        raise SystemExit(
            "usage: la_noire_glslc_symbol_probe.py "
            "<repo dm/host dir> <ExeFS dir>"
        )

    host, exefs = argv
    main_path = os.path.join(exefs, "main")
    if not os.path.isfile(main_path):
        raise SystemExit("main NSO not found: " + main_path)

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tools_dir = os.path.join(repo_root, "dm", "tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import nso_syms

    main_symbols = nso_syms.dynsyms(nso_syms.load(main_path))
    main_imports, main_definitions = classify_symbols(main_symbols)

    print("MAIN_DYNAMIC_SYMBOLS")
    for name in sorted(main_imports | main_definitions):
        if is_shader_symbol(name):
            kind = "IMPORT" if name in main_imports else "DEFINE"
            print(kind + "\\t" + name)
    print(
        "MAIN_IMPORTS_glslcCompile",
        "YES" if "glslcCompile" in main_imports else "NO",
    )
    print(
        "MAIN_IMPORTS_glslcCompilePreSpecialize",
        "YES" if "glslcCompilePreSpecialize" in main_imports else "NO",
    )

    modules = sorted(
        name for name in os.listdir(exefs)
        if name != "main" and os.path.isfile(os.path.join(exefs, name))
    )
    found_compile = []
    found_pre = []
    module_definitions = {}
    for module in modules:
        path = os.path.join(exefs, module)
        try:
            entries = nso_syms.dynsyms(nso_syms.load(path))
        except Exception as exc:
            print("MODULE_SKIP\\t" + module + "\\t" + str(exc))
            continue
        _, definitions = classify_symbols(entries)
        module_definitions[module] = definitions
        for name, defined, bind in entries:
            if not defined:
                continue
            if name == "glslcCompile":
                found_compile.append(module)
                print(
                    "MODULE_DEFINE\\t" + module + "\\t" + name
                    + "\\tbind=" + str(bind)
                )
            elif name == "glslcCompilePreSpecialize":
                found_pre.append(module)
                print(
                    "MODULE_DEFINE\\t" + module + "\\t" + name
                    + "\\tbind=" + str(bind)
                )

    print(
        "MODULE_DEFINES_glslcCompile",
        ",".join(found_compile) if found_compile else "NONE",
    )
    print(
        "MODULE_DEFINES_glslcCompilePreSpecialize",
        ",".join(found_pre) if found_pre else "NONE",
    )
    hooks = nso_syms.host_hooks(host)
    forced_hooks = nso_syms.host_hooks(host, forced=False)
    print("HOST_HOOK_glslcCompile", "YES" if "glslcCompile" in hooks else "NO")
    print(
        "HOST_HOOK_glslcCompile_FORCED",
        "YES" if "glslcCompile" in forced_hooks else "NO",
    )

    summary = summarize({
        "main_imports": main_imports,
        "module_definitions": module_definitions,
        "host_hooks": hooks,
    })
    print("SUMMARY_GRAPHICS", summary["graphics_marker"])
    print(
        "SUMMARY_GLSLC_PATH",
        "CONFIRMED"
        if summary["glslc_compile_import"]
        and summary["glslc_compile_definitions"]
        and summary["host_glslc_force_wrapper"]
        else "INCOMPLETE",
    )


if __name__ == "__main__":
    main()
