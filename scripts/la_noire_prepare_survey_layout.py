#!/usr/bin/env python3
"""Create the official survey tool's base/exefs + base/romfs layout using symlinks.

The extracted dump stays untouched; no game files are copied or modified.
Usage:
  python3 scripts/la_noire_prepare_survey_layout.py "<title folder>"
  python3 scripts/la_noire_prepare_survey_layout.py "<title folder>" --output "$HOME/la-noire-survey"
"""
from __future__ import annotations

import argparse
from pathlib import Path


def link_dir(source: Path, destination: Path) -> None:
    if not source.is_dir():
        raise SystemExit(f"[ERROR] source folder is missing: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.is_symlink():
        try:
            if destination.is_symlink() and destination.resolve() == source.resolve():
                return
        except OSError:
            pass
        raise SystemExit(f"[ERROR] destination already exists and is not our link: {destination}")
    destination.symlink_to(source.resolve(), target_is_directory=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("title_folder", type=Path, help="folder holding exefs/ and romfs/")
    ap.add_argument(
        "--output",
        type=Path,
        help="layout root (default: sibling <title folder>-survey-input)",
    )
    args = ap.parse_args()

    title = args.title_folder.expanduser().resolve()
    out = (
        args.output.expanduser().resolve()
        if args.output
        else title.with_name(title.name + "-survey-input")
    )
    exefs = title / "exefs"
    romfs = title / "romfs"

    if out == title or title in out.parents:
        raise SystemExit("[ERROR] output must be outside the original game folder to avoid modifying it")
    if out == out.parent or out in title.parents:
        raise SystemExit("[ERROR] output path is unsafe; choose a separate survey folder")
    if out.exists() and not out.is_dir():
        raise SystemExit(f"[ERROR] output path is not a directory: {out}")

    link_dir(exefs, out / "base" / "exefs")
    link_dir(romfs, out / "base" / "romfs")

    print("Survey input layout ready:")
    print(f"  dump:   {title}")
    print(f"  input:  {out}")
    print(f"  exefs:  {(out / 'base' / 'exefs').resolve()}")
    print(f"  romfs:  {(out / 'base' / 'romfs').resolve()}")
    print()
    print("No update or DLC was added. The survey will describe only this base dump.")
    print("Next:")
    print(f"  python3 scripts/build_ipa_from_nsp.py '{out}' --survey-only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
