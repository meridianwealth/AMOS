r"""F199 / CL-59 step 1 measurement: the dates the admissibility options would read.

Read-only. For each family with a grid, it reports:

* FIX: the commit date its key first appears in the file that owns its grid
  (`scripts/run_specifications.py` or `adaptive_apex/research/rule_library.py`), from git;
* its first REGISTERED look in the live pool `data/trials/kc4_pool.jsonl`, by the row's
  `date` field (the field `pit_replay.first_look` reads) and by `registered_on` where present;
* the reservations in the live `data/trials/holdout_reservations.jsonl`.

It then counts, for the (instrument, family) cells already in the pool, the label each option
in research/R-F199-pit-replay-proofs.md Part 4 would give.

    py -3.14 research/measure_f199_cl59_dates.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod

No clock is read: "today" is the newest pool row's date.
"""
from __future__ import annotations

import argparse
import collections
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def first_commit_date(key: str, files) -> str:
    out = subprocess.run(["git", "-C", str(REPO), "log", "--reverse", "--format=%cs", "-S", f'"{key}"',
                          "--", *files], capture_output=True, text=True, check=False).stdout.split()
    return out[0] if out else ""


def pool_rows(path: Path):
    with open(path, "rb") as fh:
        for raw in fh:
            raw = raw.strip(b"\x00\r\n ")
            if not raw:
                continue
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            if isinstance(r, dict):
                yield r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--out", default=str(REPO / "artifacts" / "measure_f199_cl59" / "run_2026-11-17.json"))
    a = ap.parse_args()
    live = Path(a.live)
    import scripts.run_specifications as rs
    from adaptive_apex.research import rule_library as rl
    fams = sorted(f for f in rs.SINGLE if f in rs.GRIDS)
    fix = {}
    for f in fams:
        owner = ["adaptive_apex/research/rule_library.py"] if f in rl.ADMITTED else ["scripts/run_specifications.py"]
        fix[f] = first_commit_date(f, owner)
    first_date, first_reg = {}, {}
    cells = {}
    keys = collections.Counter()
    newest = ""
    for r in pool_rows(live / "data" / "trials" / "kc4_pool.jsonl"):
        if r.get("event") != "REGISTERED":
            continue
        keys.update(r.keys())
        f = r.get("family")
        inst = str(r.get("instrument_bar_size") or "").split(" ")[0]
        d = r.get("date") or ""
        ro = str(r.get("registered_on") or r.get("registered_at") or "")[:10]
        newest = max(newest, d)
        k = (inst, f)
        c = cells.get(k)
        if c is None or d < c[0]:
            cells[k] = (d, ro)
        if f not in first_date or d < first_date[f]:
            first_date[f] = d
        if ro and (f not in first_reg or ro < first_reg[f]):
            first_reg[f] = ro
    res = {}
    rp = live / "data" / "trials" / "holdout_reservations.jsonl"
    for line in rp.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            res[(r["instrument"], r["bar_size"])] = r
    # label counts per option over the pool's (instrument, family) cells
    o1 = collections.Counter()
    o2 = collections.Counter()
    for (inst, f), (d, _ro) in cells.items():
        rv = res.get((inst, "1d"))
        if rv is None:
            o1["UNRESERVED"] += 1
            o2["UNRESERVED"] += 1
            continue
        o1["ADMISSIBLE" if rv["reserved_on"] <= d else "WINDOW-CONTAMINATED"] += 1
        ff = fix.get(f) or ""
        o2["ADMISSIBLE" if (rv["reserved_on"] <= d and ff and rv["reserved_on"] <= ff)
           else "WINDOW-CONTAMINATED"] += 1
    out = {
        "measured_on": "2026-11-17", "pool_newest_date": newest,
        "pool_registered_keys": sorted(keys),
        "families": {f: {"fix_first_commit": fix[f], "first_look_date_field": first_date.get(f),
                         "first_registered_on": first_reg.get(f)} for f in fams},
        "reservations": [{"instrument": k[0], "bar_size": k[1], "reserved_on": v["reserved_on"],
                          "boundary_date": v["boundary_date"]} for k, v in sorted(res.items())],
        "pool_cells": len(cells),
        "option_O1_cell_first_look": dict(o1),
        "option_O2_also_before_family_fix": dict(o2),
    }
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(out, indent=1, sort_keys=True)
    write_record(text, a.out)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
