#!/usr/bin/env python3
"""Prepare a base/exefs + base/romfs survey layout for Android / Termux.

Android shared storage does not reliably allow symlink creation. This helper
copies the extracted ExeFS and RomFS trees into a private Termux work folder;
the original dump is never modified.

Usage:
  python3 scripts/la_noire_prepare_survey_layout.py "<title folder>"
  python3 scripts/la_noire_prepare_survey_layout.py "<title folder>" --output "$HOME/la-noire-survey"
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def copy_dir(source: Path, destination: Path) -> None:
    if not source.is_dir():
        raise SystemExit(f"[ERROR] source folder is missing: {source}")
    if destination.exists() or destination.is_symlink():
        raise SystemExit(f"[ERROR] destination already exists; remove it or choose another output: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, symlinks=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("title_folder", type=Path, help="folder holding exefs/ and romfs/")
    ap.add_argument(
        "--output",
        type=Path,
        help="layout root (default: $HOME/la-noire-survey-input)",
    )
    ap.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output folder (only the output folder is removed)",
    )
    args = ap.parse_args()

    title = args.title_folder.expanduser().resolve()
    out = (
        args.output.expanduser().resolve()
        if args.output
        else (Path.home() / "la-noire-survey-input").resolve()
    )
    # Accept either the extracted-game folder (exefs/ + romfs/) or the
    # repository survey layout (base/exefs/ + base/romfs/).
    if (title / "exefs").is_dir() and (title / "romfs").is_dir():
        exefs = title / "exefs"
        romfs = title / "romfs"
    else:
        exefs = title / "base" / "exefs"
        romfs = title / "base" / "romfs"

    if out == title or title in out.parents:
        raise SystemExit("[ERROR] output must be outside the original game folder")
    if out == out.parent or out in title.parents:
        raise SystemExit("[ERROR] output path is unsafe; choose a separate survey folder")
    if out.exists() and not args.force:
        raise SystemExit(f"[ERROR] output already exists; use --force to replace the survey copy: {out}")
    if out.exists() and args.force:
        if out.is_symlink() or not out.is_dir():
            raise SystemExit(f"[ERROR] refusing to replace non-directory output: {out}")
        shutil.rmtree(out)

    try:
        copy_dir(exefs, out / "base" / "exefs")
        copy_dir(romfs, out / "base" / "romfs")
    except Exception:
        if out.exists() and out.is_dir() and not out.is_symlink():
            shutil.rmtree(out)
        raise

    print("Survey input layout ready:")
    print(f"  original dump: {title}")
    print(f"  survey copy:   {out}")
    print(f"  ExeFS copy:    {out / 'base' / 'exefs'}")
    print(f"  RomFS copy:    {out / 'base' / 'romfs'}")
    print()
    print("The original game dump was not modified. No update or DLC was added.")
    print("Next:")
    print(f"  python3 scripts/build_ipa_from_nsp.py '{out}' --survey-only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
