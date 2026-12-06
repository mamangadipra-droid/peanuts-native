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
        # Survey Markdown table: | module | build-id | ...
        re.compile(r"(?im)^\s*\|\s*(main|rtld|sdk|subsdk[0-9]+)\s*\|\s*([0-9a-f]{32})\s*\|"),
    )
        re.compile(r"(?im)^\\s*\\|\\s*(main|rtld|sdk|subsdk[0-9]+)\\s*\\|\\s*([0-9a-f]{32})\\s*\\|"),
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
    missing = [name for name in MODULES if not module_ids.get(name)]
    if missing:
        raise ValueError("survey is missing exact build IDs for modules: " + ", ".join(missing))


def render_profile(title_id: str, main_build: str, module_ids: dict[str, str]) -> str:
    """Render an identity-only scaffold; it is deliberately not a runnable profile."""
    rows = [
        "# PROVISIONAL IDENTITY SCAFFOLD — NOT A RUNNABLE GAME PROFILE.",
        "# Keep outside dm/games/<title ID>; game.py would otherwise register it.",
        "# shader_map.tsv is intentionally omitted by the user's scope decision.",
        "# This file must not be supplied to Gradle or a game build.",
        "",
        f"# title_id: {title_id.upper()}",
        f"# program_id: {title_id.upper()}",
        "# name: L.A. Noire",
        f"# main_build: {main_build.lower()}",
        "# confirmed module filenames: main main.npdm rtld sdk subsdk0 subsdk1 subsdk2",
        "# confirmed SDK marker: NintendoSDK_NVN-1_3_1 / NintendoSdk_nnSdk-1_3_1",
        "# confirmed dynamic symbol evidence: main imports glslcCompile; subsdk0 defines glslcCompile",
        "",
        "# Module build IDs extracted from the supplied evidence (only exact verified rows):",
    ]
    for name in ("main", "rtld", "sdk", "subsdk0", "subsdk1", "subsdk2"):
        value = module_ids.get(name)
        if name == "main":
            value = main_build.lower()
        if value:
            rows.append(f"# {name}_build: {value}")
    rows += [
        "",
        "# Not enough verified data yet to write a usable game.tsv:",
        "# - exact build/display version and NACP/control metadata",
        "# - full build IDs for all auto-loaded modules",
        "# - final module load list from profile_guess.py against extracted ExeFS + RomFS manifest",
        "# - memory keys from profile_guess.py plus rewrite accounting",
        "# - NVN device_api from actual API/ABI inspection",
        "# - Android development build and on-device launch/gameplay validation",
        "",
        "# Explicitly deferred: shader_map.tsv and shader capture.",
        "# No UNKNOWN key/value placeholders are emitted as if this were a valid game profile.",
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
