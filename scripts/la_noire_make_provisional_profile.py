#!/usr/bin/env python3
"""Create a conservative, non-catalogued L.A. Noire game.tsv from a completed survey.

This writes only to an explicit output folder (never dm/games/<title ID>).
It deliberately does not create shader_map.tsv or add a release-catalogue entry.
The input is the survey report emitted by build_ipa_from_nsp.py; unresolved
runtime/API/memory fields remain unresolved and are not guessed.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TITLE_ID = "0100830004FB6000"
MAIN_BUILD = "ea92897a5be7ae42838b00eeb7a63415"
MODULES = ("main", "rtld", "sdk", "subsdk0", "subsdk1", "subsdk2")
BUILD_ID_RE = re.compile(r"^[0-9a-f]{32}$")


def read_survey(path: Path) -> str:
    if not path.is_file():
        raise ValueError(f"survey file does not exist: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def extract_module_build_ids(text: str) -> dict[str, str]:
    """Read exact module build IDs only from explicit survey rows."""
    found: dict[str, str] = {}
    patterns = (
        re.compile(r"(?im)^\s*(main|rtld|sdk|subsdk[0-9]+)\s+(?:build(?:_id)?\s*[:=]\s*)?([0-9a-f]{32})\s*$"),
        re.compile(r"(?im)^\s*(main|rtld|sdk|subsdk[0-9]+)\s*[:=]\s*([0-9a-f]{32})\s*$"),
    )
    for pattern in patterns:
        for name, build_id in pattern.findall(text):
            found[name] = build_id.lower()
    return found


def validate_inputs(title_id: str, main_build: str, module_ids: dict[str, str]) -> None:
    if title_id.upper() != TITLE_ID:
        raise ValueError(f"this helper only accepts title ID {TITLE_ID}")
    if not BUILD_ID_RE.fullmatch(main_build.lower()):
        raise ValueError("main build ID must be exactly 32 lowercase/uppercase hex characters")
    if main_build.lower() != MAIN_BUILD:
        raise ValueError(f"main build ID does not match the evidenced executable: expected {MAIN_BUILD}")
    if module_ids.get("main") and module_ids["main"] != MAIN_BUILD:
        raise ValueError("survey main build ID conflicts with the supplied ExeFS evidence")


def render_profile(title_id: str, main_build: str, module_ids: dict[str, str]) -> str:
    rows = [
        "# PROVISIONAL ONLY — generated from a survey; not a supported-game profile.",
        "# Do not move this file into dm/games/<title ID>/ until the complete profile is validated.",
        "# shader_map.tsv is intentionally omitted; no shader-map entries are fabricated.",
        "# Missing module build IDs must be filled from the actual ExeFS survey, never inferred.",
        "",
        "# ---- Identity (verified) ----",
        f"title_id\t{title_id.upper()}",
        f"program_id\t{title_id.upper()}",
        "",
        "# ---- App (display label only; version not asserted) ----",
        "name\tL.A. Noire (provisional)",
        "ipa\tLANoire.ipa",
        "app_category\tpublic.app-category.games",
        "",
        "# ---- Versions ----",
        "# Do not infer a package/update version from RomFS version.txt.",
        "# The user's dump was reported as base-game-only; control metadata/display version remains unverified.",
    ]
    mods = ("main", "rtld", "sdk", "subsdk0", "subsdk1", "subsdk2")
    build_parts = [f"{name}={module_ids[name]}" for name in mods if name in module_ids]
    build_parts.insert(0, f"main={main_build.lower()}")
    rows.append("build\tUNKNOWN\tUNKNOWN\t" + "\t".join(build_parts[1:]) if len(build_parts) > 1 else
                f"build\tUNKNOWN\tUNKNOWN\tmain={main_build.lower()}")
    rows += [
        "package\tUNKNOWN",
        "# shader_versions intentionally omitted until real version metadata and shader source selection are available.",
        "",
        "# ---- Files (survey identity) ----",
        "modules\tmain sdk subsdk0 subsdk1 subsdk2",
        "# rtld is loaded by Horizon, not listed as an auto-loaded NSO module in the profile.",
        "",
        "# ---- Runtime / memory ----",
        "# mem_reserve, mem_alias, mem_stack, app_pool and sys_resource are intentionally unset here.",
        "# Static survey values are not a replacement for the runtime/memory checks required by this port.",
        "# device_api is also intentionally unset: SDK 1.3.1 does not prove NVN API major/minor.",
        "",
        "# ---- Shader ----",
        "# shader_map.tsv omitted by user scope decision.",
        "# Do not use this file for a build. It is an identity scaffold only.",
        "",
        "# ---- Evidence gate ----",
        "# Verified from user survey/screenshots: title ID, main build ID, ExeFS module filenames, SDK marker 1.3.1, main imports glslcCompile, subsdk0 exports glslcCompile.",
        "# Required before promoting: full build IDs for each listed module, NACP/control display version, validated module list, NVN device_api/API negotiation,",
        "# measured memory profile, exact RomFS/ExeFS matching, then Android development build and device launch test.",
    ]
    return "\n".join(rows) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path, help="completed survey.md from the official survey tool")
    parser.add_argument("--out", type=Path, required=True, help="separate provisional output directory (must not be dm/games)")
    parser.add_argument("--title-id", default=TITLE_ID)
    parser.add_argument("--main-build", default=MAIN_BUILD)
    args = parser.parse_args(argv)
    try:
        text = read_survey(args.survey)
        module_ids = extract_module_build_ids(text)
        validate_inputs(args.title_id, args.main_build, module_ids)
        out = args.out.expanduser().resolve()
        if out.name.lower() == TITLE_ID.lower() or "dm/games" in out.as_posix():
            raise ValueError("output must remain separate from the registered dm/games profile tree")
        out.mkdir(parents=True, exist_ok=True)
        target = out / "game.tsv"
        target.write_text(render_profile(args.title_id, args.main_build, module_ids), encoding="utf-8")
        print(f"PROVISIONAL_PROFILE\t{target}")
        print("SHADER_MAP\tSKIPPED_BY_SCOPE")
        print("REGISTERED_PROFILE\tNO")
        print("BUILD_READY\tNO")
        return 0
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
