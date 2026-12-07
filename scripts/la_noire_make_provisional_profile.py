#!/usr/bin/env python3
"""Create a conservative, non-catalogued L.A. Noire game.tsv from a completed survey.

This writes only to an explicit output folder (never dm/games/<title ID>).
It deliberately does not create shader_map.tsv or add a release-catalogue entry.
Unresolved runtime/API/memory fields remain unresolved and are not guessed.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TITLE_ID = "0100830004FB6000"
# Main NSO IDs recorded from two distinct L.A. Noire dumps. The selected ID
# must match both --main-build and the main row found in the supplied survey.
KNOWN_MAIN_BUILDS = {
    "ea92897a5be7ae42838b00eeb7a63415": "unversioned survey / earlier dump",
    "40f973ce3b5ec8d79551bfd61fdd4301": "version 1.2 (v131072)",
}
DEFAULT_MAIN_BUILD = "40f973ce3b5ec8d79551bfd61fdd4301"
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
        re.compile(r"(?im)^\\s*(main|rtld|sdk|subsdk[0-9]+)\\s+(?:build(?:_id)?\\s*[:=]\\s*)?([0-9a-f]{32})\\s*$"),
        re.compile(r"(?im)^\\s*(main|rtld|sdk|subsdk[0-9]+)\\s*[:=]\\s*([0-9a-f]{32})\\s*$"),
        re.compile(r"(?im)^\\s*\\|\\s*(main|rtld|sdk|subsdk[0-9]+)\\s*\\|\\s*([0-9a-f]{32})\\s*\\|"),
    )
    for pattern in patterns:
        for name, build_id in pattern.findall(text):
            value = build_id.lower()
            previous = found.get(name)
            if previous and previous != value:
                raise ValueError(f"survey contains conflicting build IDs for {name}: {previous} and {value}")
            found[name] = value
    return found


def validate_inputs(title_id: str, main_build: str, module_ids: dict[str, str]) -> None:
    title_id = title_id.upper()
    main_build = main_build.lower()
    if title_id != TITLE_ID:
        raise ValueError(f"this helper only accepts title ID {TITLE_ID}")
    if not BUILD_ID_RE.fullmatch(main_build):
        raise ValueError("main build ID must be exactly 32 hexadecimal characters")
    if main_build not in KNOWN_MAIN_BUILDS:
        raise ValueError(
            "unknown main build ID; refusing to generate a profile. Known IDs: "
            + ", ".join(f"{k} ({v})" for k, v in KNOWN_MAIN_BUILDS.items())
        )
    survey_main = module_ids.get("main")
    if not survey_main:
        raise ValueError("survey is missing the exact main build ID")
    if survey_main != main_build:
        raise ValueError(f"main build ID mismatch: --main-build={main_build}, survey={survey_main}")
    missing = [name for name in MODULES if not module_ids.get(name)]
    if missing:
        raise ValueError("survey is missing exact build IDs for modules: " + ", ".join(missing))


def render_profile(title_id: str, main_build: str, module_ids: dict[str, str]) -> str:
    """Render an identity-only scaffold; it is deliberately not a runnable profile."""
    rows = [
        "# PROVISIONAL IDENTITY SCAFFOLD — NOT A RUNNABLE GAME PROFILE.",
        "# Keep outside dm/games/<title ID>; game.py would otherwise register it.",
        "# shader_map.tsv is intentionally omitted by the user's scope decision.",
        "# This file must not be supplied to a release build.",
        "",
        f"# title_id: {title_id.upper()}",
        f"# program_id: {title_id.upper()}",
        "# name: L.A. Noire",
        f"# main_build: {main_build.lower()}",
        f"# main_build_version: {KNOWN_MAIN_BUILDS[main_build.lower()]}",
        "# confirmed module filenames: main main.npdm rtld sdk subsdk0 subsdk1 subsdk2",
        "# confirmed SDK marker: NintendoSDK_NVN-1_3_1 / NintendoSdk_nnSdk-1_3_1",
        "# dynamic symbol evidence: main imports glslcCompile; subsdk0 defines glslcCompile",
        "",
        "# Module build IDs extracted from the supplied survey:",
    ]
    for name in ("main", "rtld", "sdk", "subsdk0", "subsdk1", "subsdk2"):
        rows.append(f"# {name}_build: {module_ids[name]}")
    rows += [
        "",
        "# Not enough verified data yet to write a usable game.tsv:",
        "# - matching v1.2 ExeFS + RomFS/control metadata from the same dump",
        "# - final module load list and memory keys from profile_guess.py",
        "# - NVN device_api from actual API/ABI inspection",
        "# - Android development build and on-device launch/gameplay validation",
        "",
        "# Explicitly deferred: shader_map.tsv and shader capture.",
        "# No UNKNOWN key/value placeholders are emitted as if this were a valid profile.",
    ]
    return "\\n".join(rows) + "\\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path, help="completed survey.md from the official survey tool")
    parser.add_argument("--out", type=Path, required=True, help="separate provisional output directory (must not be dm/games)")
    parser.add_argument("--title-id", default=TITLE_ID)
    parser.add_argument("--main-build", default=DEFAULT_MAIN_BUILD)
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
        print(f"PROVISIONAL_PROFILE\\t{target}")
        print("SHADER_MAP\\tSKIPPED_BY_SCOPE")
        print("REGISTERED_PROFILE\\tNO")
        print("BUILD_READY\\tNO")
        return 0
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
