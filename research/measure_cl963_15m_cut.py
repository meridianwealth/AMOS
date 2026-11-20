"""CL-963's own-store measurement, READ ONLY: which EODHD 15m caches carry the
clock-cut mark (CL-518), what phase their stamps sit on, when each was fetched,
and whether the creation loop has visited the uncut ones at 15m since.

    py -3.14 research/measure_cl963_15m_cut.py --root PATH --since 2026-11-10 --out PATH

Both --root and --since are required: no tree is guessed and no clock is read.
Writes only --out.
"""
import argparse
import collections
import glob
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    by_day = collections.Counter()
    phase = {True: collections.Counter(), False: collections.Counter()}
    files = {True: 0, False: 0}
    uncut_symbols = set()
    for p in glob.glob(os.path.join(a.root, "data", "cache", "*_15m.provenance.json")):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if d.get("vendor") != "eodhd-intraday":
            continue
        cut = "cut" in d
        by_day[(d.get("fetched_on", "?"), cut)] += 1
        files[cut] += 1
        if not cut:
            uncut_symbols.add(d.get("symbol"))
        try:
            for ln in open(p.replace(".provenance.json", ".csv"), encoding="utf-8").read().splitlines()[1:]:
                if len(ln) > 15:
                    phase[cut][int(ln[14:16]) % 15] += 1
        except (OSError, ValueError):
            continue
    visited = set()
    prog = os.path.join(a.root, "data", "loop_state", "bg_progress.jsonl")
    with open(prog, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "15m" not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            cell, t = str(r.get("cell", "")), str(r.get("t", ""))
            if "15m" in cell and t >= a.since:
                visited.add(cell.split("|")[0].split("@")[0])
    share = {("cut" if k else "uncut"): {m: round(v / max(1, sum(phase[k].values())), 4)
                                         for m, v in sorted(phase[k].items())} for k in (True, False)}
    out = {"files": {"cut": files[True], "uncut": files[False]},
           "fetched_on": {f"{d}|{'cut' if c else 'uncut'}": n for (d, c), n in sorted(by_day.items())},
           "phase_share": share,
           "uncut_visited_at_15m_since": {"since": a.since,
                                          "visited": len(uncut_symbols & visited),
                                          "of": len(uncut_symbols)}}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True), a.out)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
