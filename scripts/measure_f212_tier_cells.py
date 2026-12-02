r"""F212 / CL-778 step 2: how many crypto creation cells clear the toll at each
Kraken route's round-trip cost, re-measured on today's stores.

Addendum 369 counted 2,512 cells at 76 RT (tier 3) and 996 at 120 RT (tier 2)
over 73,178 crypto toll refusals on 2026-09-23. This re-runs that count with the
estate's own toll leg (`research/cost_sensitivity.py`: `fold_toll_rows`,
`fold_judged_rows`, `toll_curve`; capture per trip is cost-independent, so the
count is EXACT, not an estimate) over the live `data/loop_state/bg_progress.jsonl`.
It adds a window split at 2026-11-06 (the library's retirement, addendum 1089),
so the creation loop's own recent rows are read apart from the backlog.

READ-ONLY. Grid (RT bps, both legs): 160 tier 1 taker today; 120 tier 2 taker
(USD 2.5K volume); 76 tier 3 taker (USD 20K AoP or USD 10K volume); 80 tier 1
maker, 60 tier 2 maker and 44 tier 3 maker shown for comparison only (maker is
UNPRICED, addendum 369). Rates are from Kraken Pro's page, read 2026-12-02
(research/R-CL778-kraken-tier-route.md S1), and the account's TradeVolume.

Run: py -3.14 scripts/measure_f212_tier_cells.py [--root LIVE_ROOT] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.research import cost_sensitivity as CS  # noqa: E402

GRID = (160.0, 120.0, 80.0, 76.0, 60.0, 44.0)
SPLIT = "2026-11-06"


def _lines(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            yield line


def measure(root: str) -> dict:
    ls = os.path.join(root, "data", "loop_state")
    prog = os.path.join(ls, "bg_progress.jsonl")
    before, after = [], []
    n = 0
    for line in _lines(prog):
        if "toll gate" not in line:
            continue
        n += 1
        try:
            t = str(json.loads(line).get("t", ""))[:10]
        except json.JSONDecodeError:
            continue
        (after if t >= SPLIT else before).append(line)
    out = {"bg_progress": prog, "toll_rows": n, "split": SPLIT, "windows": {}}
    for name, rows in (("all", before + after), ("before_split", before),
                       ("since_split", after)):
        fold = CS.fold_toll_rows(rows)
        best = fold["best_capture"].get("crypto", {})
        curve = CS.toll_curve(best, GRID)
        out["windows"][name] = {
            "toll_rows": len(rows),
            "crypto_cells": len(best),
            "crypto_loop_priced_at_bps": fold["loop_priced_at_bps"].get("crypto", {}),
            "curve": [{"rt": c["cost_rt_bps"], "cells": c["cells_clearing_toll"]}
                      for c in curve],
            "fee_shift": fee_shift(rows),
            "rows_160_clearing": rows_clearing(rows),
        }
    return out


#: the taker fee leg of a round trip on each route (2 x side), Kraken Pro, read 2026-12-02
ROUTE_FEE_RT = {"tier1_today": 160.0, "tier2_volume": 120.0, "tier3_aop_or_10k": 76.0}


def fee_shift(rows) -> dict:
    """Per crypto CELL, its newest priced cost and its best capture; the cell
    clears a route when capture >= cost - 160 + the route's fee RT. Keeps each
    cell's own spread and impact, and moves only the fee leg. A cell priced
    below 160 (an fx or mis-classed row) is left out, and counted."""
    best, cost = {}, {}
    skipped = 0
    for line in rows:
        r = json.loads(line)
        m = CS.TOLL.match(str(r.get("outcome", "")))
        if not m:
            continue
        parts = str(r.get("cell", "")).split("|")
        if len(parts) < 2:
            continue
        sym = parts[0].split("@")[0]
        if CS.class_of(sym) != "crypto":
            continue
        key = tuple(parts[:3])
        best[key] = max(best.get(key, -1e9), float(m.group(1)))
        cost[key] = float(m.group(3))
    out = {}
    for name, fee in ROUTE_FEE_RT.items():
        n = 0
        for k, c in cost.items():
            if c < 160.0:
                continue
            if best[k] >= c - 160.0 + fee:
                n += 1
        out[name] = n
    out["cells"] = sum(1 for c in cost.values() if c >= 160.0)
    out["cells_priced_below_160_left_out"] = sum(1 for c in cost.values() if c < 160.0)
    return out


def rows_clearing(rows) -> dict:
    """Addendum 369's unit, checked: crypto toll ROWS priced at exactly 160
    whose capture clears each route's fee RT (rows, not distinct cells)."""
    out = {name: 0 for name in ROUTE_FEE_RT}
    total = 0
    for line in rows:
        r = json.loads(line)
        m = CS.TOLL.match(str(r.get("outcome", "")))
        if not m or m.group(3) != "160":
            continue
        sym = str(r.get("cell", "")).split("|")[0].split("@")[0]
        if CS.class_of(sym) != "crypto":
            continue
        total += 1
        cap = float(m.group(1))
        for name, fee in ROUTE_FEE_RT.items():
            if cap >= fee:
                out[name] += 1
    out["rows"] = total
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out = measure(str(a.root or LR.live_root(REPO)))
    if a.json:
        print(json.dumps(out, indent=1))
        return 0
    print(f"{out['bg_progress']}: {out['toll_rows']} toll rows (all classes)")
    for name, w in out["windows"].items():
        cur = "  ".join(f"{c['rt']:.0f}:{c['cells']}" for c in w["curve"])
        print(f"  {name:13s} rows {w['toll_rows']:7d}  crypto cells {w['crypto_cells']:6d}  "
              f"loop priced at {w['crypto_loop_priced_at_bps']}")
        print(f"                RT:cells  {cur}")
        print(f"                fee shift (own cost, fee leg moved): {w['fee_shift']}")
        print(f"                rows priced 160 clearing (369's unit): {w['rows_160_clearing']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
