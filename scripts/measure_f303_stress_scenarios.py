"""F303 / CL-1310, CL-1311: the two records measured on our own stores (read-only).

For every distinct daily instrument among the judged rows of a calendar-anchored family
(`timing_luck.CYCLE_BARS`), re-steps the family's registered candidate (`run_specifications.GRIDS`)
on the cached series at the row's own round-trip cost, splits at 70% of the judged span (the rows
carry no boundary date; 0.7 is chosen a priori and stated), and records the timing-luck reading.
For the crisis replay, counts every judged row's coverage of each named window from its `data`
block's first and last dates. Writes research/data/R-F303/measured_live.json.

    py -3.14 scripts/measure_f303_stress_scenarios.py [DATA_ROOT]
"""
from __future__ import annotations

import collections
import csv
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import run_specifications as rs                                    # noqa: E402
from adaptive_apex.research import stress_replay as SR             # noqa: E402
from adaptive_apex.research import timing_luck as TL               # noqa: E402

SPLIT = 0.7


def _rows(root: pathlib.Path):
    for name in ("bg_failures.jsonl", "bg_passes.jsonl", "bg_pending.jsonl"):
        p = root / "data" / "loop_state" / name
        if not p.exists():
            continue
        for line in p.open(encoding="utf-8"):
            if '"g1_state"' not in line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _series(root: pathlib.Path, inst: str):
    f = root / "data" / "cache" / (inst.replace(".", "_") + "_daily.csv")
    if not f.exists():
        return None
    out = []
    for r in csv.DictReader(f.open(encoding="utf-8")):
        try:
            v = float(r["value"])
        except (KeyError, ValueError):
            continue
        if v > 0:
            out.append((r["date"], v))
    return out


def main(argv) -> int:
    root = pathlib.Path(argv[1]) if len(argv) > 1 else REPO.parent / "Adaptive_Apex_OneClick_Prod"
    rows = list(_rows(root))
    cells = {}
    cover = collections.Counter()
    dated_rows = 0
    for r in rows:
        d = (r.get("data") or {}).get("consumed") or {}
        if d.get("first"):
            dated_rows += 1
            for w in SR.WINDOWS:
                if d["first"] <= w.start and d["last"] >= w.end:
                    cover[w.name] += 1
        fam = r.get("family")
        if fam in TL.CYCLE_BARS and r.get("interval") == "1d" and fam in rs.GRIDS:
            cost = ((r.get("cost") or {}).get("round_trip_bps") or 0.0) / 1e4
            cells.setdefault((fam, r.get("instrument")), cost)
    out = []
    for (fam, inst), cost in sorted(cells.items()):
        s = _series(root, inst)
        if not s or len(s) < rs.WARMUP + 200:
            out.append({"family": fam, "instrument": inst, "state": "NO_CACHED_SERIES"})
            continue
        cand = rs.GRIDS[fam][1]
        dates = [s[i][0] for i in range(rs.WARMUP, len(s))]
        rec = TL.reading(family=fam, interval="1d", series=s,
                         step=lambda x, f=fam, c=cand, k=cost: rs.single_returns({inst: x}, f, c, k),
                         first_index=rs.WARMUP, dates=dates, dev_end_date=dates[int(len(dates) * SPLIT)])
        h = rec.get("holdout", {})
        out.append({"family": fam, "instrument": inst, "candidate": cand, "cost": cost,
                    "state": rec["state"],
                    **{k: h.get(k) for k in ("sharpe_base", "sharpe_spread", "sharpe_sd",
                                             "base_share_at_or_below", "best_offset")}})
    swept = [o for o in out if o["state"] == "SWEPT" and o.get("base_share_at_or_below") is not None]
    summary = {"judged_rows": len(rows), "rows_with_dated_data": dated_rows,
               "window_full_coverage": dict(cover), "calendar_cells": len(cells),
               "swept": len(swept)}
    for fam in TL.CYCLE_BARS:
        f = [o for o in swept if o["family"] == fam]
        if not f:
            continue
        shares = sorted(o["base_share_at_or_below"] for o in f)
        spreads = sorted(o["sharpe_spread"] for o in f)
        summary[fam] = {"cells": len(f),
                        "base_share_median": shares[len(shares) // 2],
                        "base_top_alignment_share": sum(x >= 0.95 for x in shares) / len(f),
                        "base_bottom_half_share": sum(x <= 0.5 for x in shares) / len(f),
                        "holdout_sharpe_spread_median": spreads[len(spreads) // 2]}
    dest = REPO / "research" / "data" / "R-F303" / "measured_live.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"summary": summary, "cells": out}, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
