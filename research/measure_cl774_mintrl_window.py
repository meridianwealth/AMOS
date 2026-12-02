"""CL-774 (F217) step 1, item (d): what a MinTRL-sized held-out window means on our stores.

R-CL-18 (ruling_register.py, IN_FORCE): *"judging is batched against a MinTRL-sized
rolling held-out"*. Today the boundary is `holdout.boundary_for_dated` at 25% by
count, and `holdout_discipline` allows a failed cell's retry only after a block of
new bars as long as the failing row's OWN MinTRL (infinite where its holdout Sharpe
is <= 0). This reads every judged row on the live stores and reports, per interval:

  * the holdout length the 25% split gave (performance.holdout.n);
  * MinTRL at a TARGET annual Sharpe (Bailey & Lopez de Prado 2012, eq. for MinTRL
    with the row's own holdout skew and raw kurtosis, z at 95% one-sided), for the
    targets below — the length a window must have for a true Sharpe of that size
    to be distinguishable from zero;
  * how many cells' 25% holdout is at least that long, and how many cells' WHOLE
    series could host a window that long at all;
  * the row's own MinTRL (the retry bar as built): finite share and median.

R1 — BASIS of the targets: chosen a priori, 0.5 and 1.0 annual, the two Sharpe
levels the plant harness plants for DRIFT/TREND (`scripts/plant_strategies.py`
PLAN) so the window question is asked at the edges the judge is tested on.
z = 1.6448536269514722 is MinTRL's 95% (`deflated_sharpe.MINTRL_CONFIDENCE`), cited.

Read-only. Deterministic: no clock, no randomness.

    py -3.14 research/measure_cl774_mintrl_window.py \
        --stores C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/loop_state \
        --out research/R-CL774-gate/mintrl_window.json
"""
from __future__ import annotations

import argparse
import json
import math
import statistics as st
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

Z95 = 1.6448536269514722
TARGETS = (0.5, 1.0)


def mintrl(sr_bar: float, skew: float, kurt_raw: float) -> float:
    """Bailey & Lopez de Prado (2012) MinTRL against a zero benchmark, per bar."""
    if sr_bar <= 0:
        return math.inf
    return 1 + (1 - skew * sr_bar + (kurt_raw - 1) / 4 * sr_bar ** 2) * (Z95 / sr_bar) ** 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stores", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    first = {}            # cell -> first row's facts (the verdict of record)
    rows_n = 0
    for name in ("bg_passes.jsonl", "bg_failures.jsonl"):
        with open(Path(a.stores) / name, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                rows_n += 1
                perf = r.get("performance") or {}
                h, d = perf.get("holdout") or {}, perf.get("development") or {}
                if not h.get("n") or not h.get("bars_per_year"):
                    continue
                cell = (r.get("instrument"), r.get("family"), r.get("interval"))
                if cell in first:
                    continue
                hd = r.get("holdout_discipline") or {}
                own = (r.get("g1_door_values") or {}).get("sample_sufficiency") or {}
                first[cell] = {
                    "interval": h.get("interval") or r.get("interval"),
                    "bpy": h["bars_per_year"], "hold_n": h["n"], "dev_n": d.get("n") or 0,
                    "skew": h.get("skewness") or 0.0, "kurt": h.get("kurtosis") or 3.0,
                    "own_mintrl": own.get("threshold"),
                    "passed": bool(r.get("final_pass")),
                    "decision": hd.get("decision")}
    by = defaultdict(list)
    for f in first.values():
        by[f["interval"]].append(f)
    report = {"rows_read": rows_n, "cells_with_performance": len(first), "by_interval": {}}
    for iv, fs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        bpy = st.median(f["bpy"] for f in fs)
        out = {"cells": len(fs), "bars_per_year": bpy,
               "holdout_n_median": st.median(f["hold_n"] for f in fs),
               "total_n_median": st.median(f["hold_n"] + f["dev_n"] for f in fs)}
        for t in TARGETS:
            sr = t / math.sqrt(bpy)
            need = [mintrl(sr, f["skew"], f["kurt"]) for f in fs]
            out[f"target_{t}"] = {
                "mintrl_median_bars": round(st.median(need), 1),
                "mintrl_normal_bars": round(mintrl(sr, 0.0, 3.0), 1),
                "mintrl_median_years": round(st.median(need) / bpy, 2),
                "holdout_already_long_enough": sum(f["hold_n"] >= n for f, n in zip(fs, need)),
                "series_could_host_it": sum(f["hold_n"] + f["dev_n"] >= n for f, n in zip(fs, need)),
                "series_could_host_it_and_keep_75pct_dev": sum(
                    f["hold_n"] + f["dev_n"] >= 4 * n for f, n in zip(fs, need))}
        own = [f["own_mintrl"] for f in fs if isinstance(f["own_mintrl"], (int, float))]
        fin = [x for x in own if math.isfinite(x)]
        out["own_mintrl_rows"] = len(own)
        out["own_mintrl_finite"] = len(fin)
        out["own_mintrl_median_finite"] = round(st.median(fin), 1) if fin else None
        out["passed_cells"] = sum(f["passed"] for f in fs)
        report["by_interval"][iv] = out
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(report, indent=2, sort_keys=True) + "\n", a.out)
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
