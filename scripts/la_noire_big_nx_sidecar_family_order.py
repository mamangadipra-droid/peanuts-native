#!/usr/bin/env python3
"""Read-only ordered sidecar-family boundary and run analysis.

Reports where each literal member-path family occurs in sidecar order, family
transitions, contiguous runs, offset monotonicity, and run boundaries. This
helps determine whether families are represented by separate outer index
regions. It does not inspect or decode archive bytes, infer sizes, or mutate
source files.
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
from collections import Counter, defaultdict

PARSER_PATH = pathlib.Path(__file__).resolve().with_name("la_noire_big_nx_shader_scan.py")
SPEC = importlib.util.spec_from_file_location("scanner", PARSER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load sidecar parser: {PARSER_PATH}")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


def family(member: str) -> str:
    low = member.lower()
    if "physics" in low:
        return "physics"
    if "gridtextures" in low:
        return "gridtextures"
    if "pvscell" in low:
        return "graphics_pvscell"
    if "scenecell" in low:
        return "scenecell"
    return "generic"


def load_rows(path: pathlib.Path, archive_size: int):
    rows=[]
    with path.open("r",encoding="utf-8",errors="replace") as stream:
        for line_no,line in enumerate(stream,1):
            parsed=SCANNER.parse_index_line(line.rstrip("\n"))
            if parsed is None:
                continue
            off,container,member=parsed
            if not 0<=off<archive_size:
                raise ValueError(f"offset outside archive at sidecar line {line_no}")
            rows.append((off,container,member,line_no,family(member)))
    if len(rows)!=7722 or len({r[0] for r in rows})!=7722:
        raise ValueError(f"sidecar census mismatch rows={len(rows)}")
    return rows


def summarize_runs(rows):
    runs=[]
    for row in rows:
        if not runs or runs[-1][-1][4]!=row[4]:
            runs.append([row])
        else:
            runs[-1].append(row)
    return runs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sidecar",type=pathlib.Path)
    ap.add_argument("--archive-bytes",type=int,required=True)
    ap.add_argument("--show",type=int,default=80)
    args=ap.parse_args()
    if args.archive_bytes<=0 or not 0<=args.show<=500:
        ap.error("--archive-bytes must be positive and --show 0..500")
    rows=load_rows(args.sidecar.expanduser(),args.archive_bytes)
    counts=Counter(row[4] for row in rows)
    runs=summarize_runs(rows)
    transitions=Counter((a[4],b[4]) for a,b in zip(rows,rows[1:]) if a[4]!=b[4])
    print("LA_NOIRE_BIG_NX_SIDECAR_FAMILY_ORDER_READ_ONLY")
    print(f"ROWS {len(rows)}")
    print(f"FAMILY_COUNTS {dict(sorted(counts.items()))}")
    print(f"FAMILY_RUNS {len(runs)}")
    print(f"FAMILY_TRANSITIONS {dict(sorted(transitions.items()))}")
    print("RUN_DETAILS")
    for index,run in enumerate(runs[:args.show],1):
        first,last=run[0],run[-1]
        off_delta=last[0]-first[0]
        print(f"RUN {index} family={first[4]} count={len(run)} "
              f"line={first[3]}..{last[3]} offset=0x{first[0]:x}..0x{last[0]:x} "
              f"offset_delta=0x{off_delta:x} first_member={first[2]} last_member={last[2]}")
    if len(runs)>args.show:
        print(f"RUNS_TRUNCATED {len(runs)-args.show}")
    print("LIMITATION textual sidecar order is not proof of physical table boundaries or archive layout")
    print("DONE_READ_ONLY")


if __name__=="__main__":
    main()
