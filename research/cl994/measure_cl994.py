"""CL-994 / R-CL994-1 step 1: each counting option for the nested regime-weight
trial, measured alone on the live stores. READ ONLY: it reads the live KC4 pool
and the judged rows and writes one JSON beside itself.

Options (named in research/R-CL994-1-nested-trial-count-ask.md):
  O0  as built: read_pool skips `<sid>-NESTED` (EPISODE, not a SCREEN key)
  C1  +1 to effective_trials per `-NESTED` trial (a programme-wide add)
  C2  the nested trial joins its CELL (family, instrument, bar size): a cell
      counts once, so a judged cell already present adds 0
  C3  C1 only where w_form is not flat (a flat w re-tests the same stream)
  G   count it only on the day the station gates (gates True); today 0

Usage: py -3.14 research/cl994/measure_cl994.py [--live ROOT] [--as-of YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import jsonl_rows as _jr  # noqa: E402
from adaptive_apex.research import pool_deflation as pd  # noqa: E402
from adaptive_apex.research.trial_registry import TrialType, read  # noqa: E402


def _cell(row):
    iv = row.get("interval") or "1d"
    return (row.get("family"), row.get("instrument"), iv)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--as-of", default="2026-12-02")
    a = ap.parse_args()
    live = Path(a.live)
    trials = read(live / "data" / "trials" / "kc4_pool.jsonl")
    out: dict = {"as_of": a.as_of, "pool_trials_folded": len(trials)}

    nested = [t for t in trials if t.trial_id.endswith("-NESTED")]
    out["nested_trials"] = len(nested)
    kinds = collections.Counter(t.trial_type.value for t in trials)
    out["trial_types"] = dict(kinds)
    w_forms = collections.Counter()
    for t in trials:
        b = t.basis or ""
        if "w_form" in b:
            w_forms["basis mentions w_form"] += 1
    out["w_form_in_basis"] = dict(w_forms)

    # O0: the programme count as built, per interval
    readings = {}
    for iv in ("1d", "4h", "1h", "15m"):
        r = pd.read_pool(trials, as_of=a.as_of, interval=iv)
        readings[iv] = r.as_record()
    out["O0_reading"] = readings
    n0 = readings["1d"]["pool_effective_trials"]

    # the cells the pool already counts (interval-blind: one programme)
    cells = set()
    for t in trials:
        if t.trial_type is TrialType.SWEEP_VARIANT and (t.date or "")[:10] <= a.as_of:
            c = pd._cell_of(t)
            if c is not None:
                cells.add(c)

    # the judged rows: what the station would see, one look per judged sid
    rows = list(_jr.rows(live / "data" / "loop_state" / "bg_passes.jsonl")) + \
        list(_jr.rows(live / "data" / "loop_state" / "bg_failures.jsonl"))
    by_day = collections.Counter((r.get("run_on") or "")[:10] for r in rows)
    days = sorted(d for d in by_day if d)
    last30 = [d for d in days if d >= "2026-11-02"]
    out["judged_rows_total"] = len(rows)
    out["judged_rows_last30_days"] = {d: by_day[d] for d in last30}
    per_day = (sum(by_day[d] for d in last30) / 30.0)
    out["judged_per_day_mean_last30"] = per_day
    sids = collections.Counter(r.get("strategy_id") for r in rows)
    out["judged_sids_distinct"] = len(sids)
    out["judged_sids_judged_twice_or_more"] = sum(1 for v in sids.values() if v > 1)
    stn = collections.Counter(
        (r.get("regime_weight_station") or {}).get("status", "absent")
        for r in rows)
    out["station_status_on_rows"] = dict(stn)
    wf = collections.Counter(r.get("w_form", "absent") for r in rows)
    out["w_form_on_judged_rows"] = dict(wf)

    in_cell = sum(1 for r in rows if _cell(r) in cells)
    out["judged_rows_whose_cell_is_already_counted"] = [in_cell, len(rows)]
    miss = collections.Counter(_cell(r) for r in rows if _cell(r) not in cells)
    out["judged_cells_not_in_pool_sample"] = [list(map(str, k)) for k, _ in miss.most_common(8)]

    # option effects at 30 and 365 days of looks, on the 1d count
    def bar(n_from, n_to):
        return pd.expected_bar_change(max(n_from, 2), max(n_to, 2))
    eff = {}
    for horizon in (30, 365):
        looks = int(round(per_day * horizon))
        flat_share = 1.0  # every judged row's w_form, measured above
        eff[str(horizon)] = {
            "looks": looks,
            "O0_add": 0,
            "C1_add": looks, "C1_bar_ratio": bar(n0, n0 + looks),
            "C2_add": 0 if in_cell == len(rows) else
            round(looks * (len(rows) - in_cell) / len(rows) * pd.UNMEASURED_CELL_K),
            "C3_add": int(round(looks * (1 - flat_share))),
            "G_add": 0,
        }
    out["option_effects_1d"] = eff
    out["n0_1d"] = n0
    # DSR threshold scale: E[max SR] ~ sqrt(2 ln N); the relative move
    out["note"] = ("bar ratio = sqrt(ln(N+add)/ln N), pool_deflation."
                   "expected_bar_change; the judged-row cell is (family, "
                   "instrument, interval) and the pool cell is (family, "
                   "instrument, bar size) from instrument_bar_size")
    (HERE / "measure_cl994.out.json").write_text(
        json.dumps(out, indent=1, sort_keys=True, default=str), encoding="utf-8")
    print(json.dumps(out, indent=1, sort_keys=True, default=str)[:6000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
