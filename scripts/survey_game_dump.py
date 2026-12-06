#!/usr/bin/env python3
"""Read-only metadata survey for user-provided extracted Switch game dump ZIPs.

This intentionally does not build APKs, write game.tsv, change release catalogs,
or guess compatibility. It inventories the supplied files, checks main.npdm's
program ID and parses NSO build IDs where possible.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import zipfile
from collections import Counter
from pathlib import PurePosixPath
from pathlib import Path

ALLOWED = {"0100830004FB6000", "010032C00AC58000"}
MAX_ENTRIES = 250_000
MAX_UNCOMPRESSED = 25 * 1024**3

def safe_name(name: str) -> str:
    name = name.replace("\\", "/")
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"unsafe archive path: {name!r}")
    return str(p)

def read_npdm(data: bytes) -> tuple[str | None, int | None]:
    if len(data) < 0x80 or data[:4] != b"META":
        return None, None
    flags = struct.unpack_from("<I", data, 0x0C)[0]
    off, size = struct.unpack_from("<II", data, 0x70)
    if off + size > len(data) or size < 0x18 or data[off:off+4] != b"ACI0":
        return None, flags
    program_id = struct.unpack_from("<Q", data, off + 0x10)[0]
    return f"{program_id:016X}", flags

def read_nso(data: bytes) -> dict:
    if len(data) < 0x100 or data[:4] != b"NSO0":
        return {"format": data[:4].decode("ascii", "replace"), "valid_nso_header": False}
    return {
        "format": "NSO0",
        "valid_nso_header": True,
        "build_id": data[0x40:0x60].hex(),
        "flags": struct.unpack_from("<I", data, 0x0C)[0],
        "file_bytes": len(data),
    }

def survey(archive: Path, title_id: str, output: Path) -> None:
    target = title_id.upper()
    if target not in ALLOWED:
        raise ValueError("title ID is not on the allowlist")
    output.mkdir(parents=True, exist_ok=True)
    records = []
    total = 0
    with zipfile.ZipFile(archive) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        if len(infos) > MAX_ENTRIES:
            raise ValueError(f"archive has too many entries: {len(infos)}")
        for info in infos:
            name = safe_name(info.filename)
            total += info.file_size
            if total > MAX_UNCOMPRESSED:
                raise ValueError("archive expands beyond 25 GiB limit")
            parts = [p for p in PurePosixPath(name).parts if p not in ("", ".")]
            lower = [p.lower() for p in parts]
            rec = {"path": name, "bytes": info.file_size}
            if lower and lower[-1] in {"main", "main.npdm"}:
                data = z.read(info)
                if lower[-1] == "main":
                    rec["module"] = read_nso(data)
                else:
                    pid, flags = read_npdm(data)
                    rec["npdm_program_id"] = pid
                    rec["npdm_flags"] = flags
                    rec["npdm_matches_requested_title"] = pid == target if pid else None
            # Manifest only: record archive names and first bytes for format identification.
            if info.file_size:
                with z.open(info) as f:
                    rec["header_hex"] = f.read(32).hex()
            records.append(rec)
    if not records:
        raise ValueError("archive contains no files")
    (output / "manifest.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    paths = [r["path"] for r in records]
    top = Counter(PurePosixPath(p).parts[0] for p in paths if PurePosixPath(p).parts)
    report = [
        f"# Read-only dump survey — {target}", "",
        "> Metadata inventory only. This report does not imply game compatibility or create a Peanuts profile.", "",
        f"- Archive: {archive.name}",
        f"- Files: {len(records):,}",
        f"- Declared uncompressed size: {total / 1024**3:.2f} GiB",
        f"- Top-level entries: {', '.join(f'{k} ({v})' for k,v in top.most_common())}",
        "",
        "## Executable identity", "",
    ]
    npdms = [r for r in records if "npdm_program_id" in r]
    mains = [r for r in records if "module" in r]
    report += [f"- main.npdm program IDs: {', '.join(str(r['npdm_program_id']) for r in npdms) or 'not found'}",
               f"- main module build IDs: {', '.join(str(r['module'].get('build_id')) for r in mains) or 'not found'}",
               "", "## Large and format-marked assets", ""]
    large = sorted(records, key=lambda r:r["bytes"], reverse=True)[:50]
    report += [f"- `{r['path']}` — {r['bytes']:,} bytes; header `{r.get('header_hex','')}`" for r in large]
    report += ["", "## Next gate", "",
        "Use the repository's complete profile survey and toolchain on a supported development host after the actual dump is available. ",
        "Do not infer memory, shader, module-load, or patch settings from this inventory.", ""]
    (output / "survey.md").write_text("\n".join(report), encoding="utf-8")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("archive", type=Path)
    ap.add_argument("--title-id", required=True)
    ap.add_argument("--output", type=Path, default=Path("survey"))
    args=ap.parse_args()
    survey(args.archive,args.title_id,args.output)

if __name__ == "__main__":
    main()
