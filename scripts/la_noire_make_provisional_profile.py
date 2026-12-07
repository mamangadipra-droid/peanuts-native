#!/usr/bin/env python3
"""Create a conservative, non-catalogued L.A. Noire identity scaffold.

Writes only to an explicit output folder, never dm/games/<title ID>.
This deliberately does not create shader_map.tsv or add a release-catalogue entry.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TITLE_ID = "0100830004FB6000"
KNOWN_MAIN_BUILDS = {
    "ea92897a5be7ae42838b00eeb7a63415": "earlier surveyed executable (version unconfirmed)",
    "40f973ce3b5ec8d79551bfd61fdd4301": "L.A. Noire 1.2 (v131072)",
}
MAIN_BUILD = "40f973ce3b5ec8d79551bfd61fdd4301"
MODULES = ("main", "rtld", "sdk", "subsdk0", "subsdk1", "subsdk2")
BUILD_ID_RE = re.compile(r"^[0-9a-f]{32}$")


def read_survey(path: Path) -> str:
    if not path.is_file():
        raise ValueError(f"survey file does not exist: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def extract_module_build_ids(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    patterns = (
        re.compile(r"(?im)^\s*(main|rtld|sdk|subsdk[0-9]+)\s+(?:build(?:_id)?\s*[:=]\s*)?([0-9a-f]{32})\s*$"),
        re.compile(r"(?im)^\s*(main|rtld|sdk|subsdk[0-9]+)\s*[:=]\s*([0-9a-f]{32})\s*$"),
        re.compile(r"(?im)^\s*\|\s*(main|rtld|sdk|subsdk[0-9]+)\s*\|\s*([0-9a-f]{32})\s*\|"),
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
    if title_id.upper() != TITLE_ID:
        raise ValueError(f"this helper only accepts title ID {TITLE_ID}")
    main_build = main_build.lower()
    if not BUILD_ID_RE.fullmatch(main_build):
        raise ValueError("main build ID must be exactly 32 hexadecimal characters")
    if main_build not in KNOWN_MAIN_BUILDS:
        raise ValueError("unknown main build ID; refusing to create a scaffold")
    if module_ids.get("main") != main_build:
        raise ValueError(
            f"main build ID mismatch: requested {main_build}, survey has {module_ids.get('main', 'no main build ID')}"
        )
    missing = [name for name in MODULES if not module_ids.get(name)]
    if missing:
        raise ValueError("survey is missing exact build IDs for modules: " + ", ".join(missing))


def render_profile(title_id: str, main_build: str, module_ids: dict[str, str]) -> str:
    rows = [
        "# PROVISIONAL IDENTITY SCAFFOLD — NOT A RUNNABLE GAME PROFILE.",
        "# Keep outside dm/games/<title ID>; game.py would otherwise register it.",
        "# shader_map.tsv is intentionally omitted by scope.",
        "# This file must not be supplied to a release build.",
        "",
        f"# title_id: {title_id.upper()}",
        f"# program_id: {title_id.upper()}",
        "# name: L.A. Noire",
        f"# main_build: {main_build.lower()}",
        f"# main_build_version: {KNOWN_MAIN_BUILDS[main_build.lower()]}",
        "# confirmed module filenames: main main.npdm rtld sdk subsdk0 subsdk1 subsdk2",
        "# SDK marker evidence: NintendoSDK_NVN-1_3_1 / NintendoSdk_nnSdk-1_3_1",
        "",
        "# Exact module build IDs extracted from the supplied survey:",
    ]
    for name in MODULES:
        rows.append(f"# {name}_build: {module_ids[name]}")
    rows += [
        "",
        "# Still required for a runnable profile:",
        "# - matching versioned ExeFS, RomFS and application metadata from the same dump",
        "# - final module load list and memory requirements from profile_guess.py and rewrite accounting",
        "# - NVN API/device ABI inspection",
        "# - shader extraction/capture and generated shader tables",
        "# - Android build plus on-device launch/menu/gameplay validation",
        "",
        "# No guessed game.tsv keys, shader_map.tsv or release catalogue entry are generated.",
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
