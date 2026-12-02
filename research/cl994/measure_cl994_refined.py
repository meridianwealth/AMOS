"""CL-994 / R-CL994-1 "step 1 again": the refined reader R, measured alone on the
live pool. READ ONLY. A research reader, not the build: it wraps the shipped
`pool_deflation.read_pool` and adds what R would add, so the two can be compared on
the same rows.

R: a `-NESTED` EPISODE joins its (family, instrument, bar size) cell. A cell already
counted adds nothing; a cell present only through a look counts UNMEASURED_CELL_K.
A look whose basis reads a w other than `flat` adds one trial of its own. The
reading records looks read, cells added and non-flat looks counted.

The synthetic looks are one per judged row of the last 30 days that is not the
hold route (which never calls the station), dated on the row's run_on, carrying
the writer's own basis format, `(w=<form>)`, with w flat as every row on record.
A second run plants the same looks with w volatility-scaled.
"""
from __future__ import annotations

import collections
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from adaptive_apex.governance import jsonl_rows as _jr  # noqa: E402
from adaptive_apex.research import pool_deflation as pd  # noqa: E402
from adaptive_apex.research.trial_registry import Trial, TrialType, read  # noqa: E402

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data")
_W = re.compile(r"\(w=([a-z-]+)\)")


def read_pool_r(trials, *, as_of, interval):
    trials = list(trials)
    base = pd.read_pool(trials, as_of=as_of, interval=interval)
    day = as_of[:10]
    cells = {pd._cell_of(t) for t in trials
             if t.trial_type is TrialType.SWEEP_VARIANT and (t.date or "")[:10] <= day}
    cells.discard(None)
    looks, new_cells, non_flat = 0, set(), 0
    for t in trials:
        if (t.date or "")[:10] > day or t.trial_type is not TrialType.EPISODE:
            continue
        if not t.trial_id.endswith("-NESTED"):
            continue
        looks += 1
        c = pd._cell_of(t)
        if c is not None and c not in cells:
            new_cells.add(c)
        m = _W.search(t.basis or "")
        if m is None or m.group(1) != "flat":      # unreadable w counts, fails closed
            non_flat += 1
    add = len(new_cells) * pd.UNMEASURED_CELL_K + non_flat
    return base.effective_trials + add, {"looks": looks, "cells_added": len(new_cells),
                                         "non_flat_counted": non_flat}


def looks_from_rows(w_form):
    rows = list(_jr.rows(LIVE / "loop_state" / "bg_passes.jsonl")) + \
        list(_jr.rows(LIVE / "loop_state" / "bg_failures.jsonl"))
    out = []
    for r in rows:
        if (r.get("run_on") or "") < "2026-11-02" or r.get("family") == "buy_and_hold":
            continue
        out.append(Trial(
            trial_id=f"{r['strategy_id']}-NESTED", date=r["run_on"][:10],
            trial_type=TrialType.EPISODE, strategy_id=r["strategy_id"],
            family=r.get("family"),
            instrument_bar_size=f"{r.get('instrument')} {r.get('interval') or '1d'}",
            basis=f"nested regime test, default case (w={w_form}); ONE trial per R-CL-09"))
    return out


def main():
    pool = list(read(LIVE / "trials" / "kc4_pool.jsonl"))
    res = {}
    for w in ("flat", "volatility-scaled"):
        looks = looks_from_rows(w)
        both = pool + looks
        n0 = pd.read_pool(both, as_of="2026-12-02", interval="1d").effective_trials
        nr, rec = read_pool_r(both, as_of="2026-12-02", interval="1d")
        shuffled = list(both)
        random.Random(994).shuffle(shuffled)
        nr_s, _ = read_pool_r(shuffled, as_of="2026-12-02", interval="1d")
        series = [read_pool_r(both, as_of=d, interval="1d")[0]
                  for d in ("2026-11-05", "2026-11-15", "2026-11-25", "2026-12-02")]
        res[w] = {"synthetic_looks": len(looks), "O0": n0, "R": nr, "R_minus_O0": nr - n0,
                  "record": rec, "order_free": nr_s == nr,
                  "monotonic_series": series,
                  "monotonic": all(a <= b for a, b in zip(series, series[1:])),
                  "bar_ratio": pd.expected_bar_change(n0, nr) if nr > n0 else 1.0}
    (HERE / "measure_cl994_refined.out.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
