def classify_symbols(rows):
    """Return dynamic import and definition sets from nso_syms.dynsyms rows."""
    imports = {name for name, defined, _ in rows if not defined}
    definitions = {name for name, defined, _ in rows if defined}
    return imports, definitions


def is_shader_symbol(name):
    lower = name.lower()
    return "glslc" in lower or "shader" in lower


def summarize(data):
    imports = set(data["main_imports"])
    definitions = data["module_definitions"]
    compile_modules = sorted(name for name, symbols in definitions.items() if "glslcCompile" in symbols)
    return {
        "graphics_marker": "NVN" if "nvnBootstrapLoader" in imports else "NOT_CONFIRMED",
        "glslc_compile_import": "glslcCompile" in imports,
        "glslc_compile_definitions": compile_modules,
        "host_glslc_force_wrapper": "glslcCompile" in data["host_hooks"],
    }


#!/usr/bin/env python3
"""L.A. Noire ExeFS GLSLC dynamic-symbol probe.

Run in Termux after placing this file beside nso_syms.py and nso.py:
  python3 la_noire_glslc_symbol_probe.py <repo dm/host dir> <ExeFS dir>

The tool parses actual dynamic symbols from NSO modules. It does not infer symbol
imports/exports from strings. It reports whether main imports glslcCompile and
whether another ExeFS module defines it, plus the PreSpecialize-related entries.
"""
import os
import sys

def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: la_noire_glslc_symbol_probe.py <repo dm/host dir> <ExeFS dir>")

    host, exefs = sys.argv[1:]
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(repo_root, "dm", "tools"))
    import nso_syms

    main_path = os.path.join(exefs, "main")
    if not os.path.isfile(main_path):
    raise SystemExit("main NSO not found: " + main_path)

    main_symbols = nso_syms.dynsyms(nso_syms.load(main_path))
    main_imports = {name for name, defined, _ in main_symbols if not defined}
    main_definitions = {name for name, defined, _ in main_symbols if defined}

    print("MAIN_DYNAMIC_SYMBOLS")
    for name in sorted(main_imports | main_definitions):
    if is_shader_symbol(name):
        print(("IMPORT" if name in main_imports else "DEFINE") + "\\t" + name)
    print("MAIN_IMPORTS_glslcCompile", "YES" if "glslcCompile" in main_imports else "NO")
    print("MAIN_IMPORTS_glslcCompilePreSpecialize", "YES" if "glslcCompilePreSpecialize" in main_imports else "NO")

    modules = sorted(n for n in os.listdir(exefs) if n not in ("main",) and os.path.isfile(os.path.join(exefs, n)))
    found_compile = []
    found_pre = []
    for module in modules:
    path = os.path.join(exefs, module)
    try:
        entries = nso_syms.dynsyms(nso_syms.load(path))
    except Exception as exc:
        print("MODULE_SKIP\\t" + module + "\\t" + str(exc))
        continue
    for name, defined, bind in entries:
        if defined and name == "glslcCompile":
            found_compile.append(module)
            print("MODULE_DEFINE\\t" + module + "\\t" + name + "\\tbind=" + str(bind))
        if defined and name == "glslcCompilePreSpecialize":
            found_pre.append(module)
            print("MODULE_DEFINE\\t" + module + "\\t" + name + "\\tbind=" + str(bind))

    print("MODULE_DEFINES_glslcCompile", ",".join(found_compile) if found_compile else "NONE")
    print("MODULE_DEFINES_glslcCompilePreSpecialize", ",".join(found_pre) if found_pre else "NONE")
    print("HOST_HOOK_glslcCompile", "YES" if "glslcCompile" in nso_syms.host_hooks(host) else "NO")
    print("HOST_HOOK_glslcCompile_FORCED", "YES" if "glslcCompile" in nso_syms.host_hooks(host, forced=False) else "NO")



if __name__ == "__main__":
    main()
