"""F174 / CL-695, second note (R-F174-2) -- step 1: the excess-over-exposure-matched statistic under each
candidate null, measured on our paper stores.

READ-ONLY over the live stores. For each S-BG paper strategy (S-BG-7900 excluded, VOID, as in
research/measure_f174_swing_overlay.py, whose loaders this reuses):
  x_d = r_strategy,d - e_bar x r_instrument,d      (e_bar = the strategy's own mean exposure in the window)
and, for that mean:
  E1  HAC t, textbook bandwidth (screen_core.hac_t_mean, rule HAC_BANDWIDTH_RULE), normal p one-sided;
  E2  HAC t, LLSW bandwidth 1.3 sqrt(T) (HAC_BANDWIDTH_RULE_LLSW), normal p one-sided;
  E3  Markov-timer null: 199 random timers with the strategy's own time in market and mean spell, run on the
      SAME instrument returns, gross of cost; p = (1 + #null >= observed) / 200. The observed figure is NET of the
      paper record's costs, so E3 is conservative against the strategy.
Seeded (SEED below); no wall clock.

    py -3.14 research/measure_f174_2_excess.py [--root LIVE_TREE] [--out JSON]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "research"))

from adaptive_apex.research.screen_core import (HAC_BANDWIDTH_RULE,  # noqa: E402
                                                HAC_BANDWIDTH_RULE_LLSW, hac_t_mean)
from adaptive_apex.testing.forward_exposure import bar_path  # noqa: E402
import measure_f174_swing_overlay as m1  # noqa: E402

SEED = 1742           # chosen a priori
K = 199               # chosen a priori, as in the first note's gate


def norm_sf(t):
    return 0.5 * math.erfc(t / math.sqrt(2))


def markov(rng, n, p1, spell):
    p1 = min(max(p1, 1e-6), 1 - 1e-6)
    leave1 = 1.0 / max(spell, 1.0)
    leave0 = min(1.0, leave1 * p1 / (1 - p1))
    x = np.empty(n)
    x[0] = 1.0 if rng.random() < p1 else 0.0
    u = rng.random(n)
    for t in range(1, n):
        x[t] = (0.0 if u[t] < leave1 else 1.0) if x[t - 1] else (1.0 if u[t] < leave0 else 0.0)
    return x


def spells(e):
    runs, c = [], 0
    for v in e:
        if v:
            c += 1
        elif c:
            runs.append(c)
            c = 0
    if c:
        runs.append(c)
    return float(np.mean(runs)) if runs else 0.0


def one(state, sid, inst, root, rng):
    path = bar_path(state, sid)
    px = m1.closes(root, inst)
    dates = [d for d, _ in path if d in px]
    eq = dict(path)
    held = m1.held_by_date(state, sid)
    rs, rb, ex = [], [], []
    for d0, d1 in zip(dates, dates[1:]):
        rs.append(eq[d1] / eq[d0] - 1.0)
        rb.append(px[d1] / px[d0] - 1.0)
        ex.append(1.0 if held.get(d0, False) else 0.0)
    rs, rb, ex = map(np.array, (rs, rb, ex))
    eb = ex.mean()
    out = {"strategy_id": sid, "instrument": inst, "n": len(rb), "time_in_market": float(eb),
           "mean_spell": spells(ex)}
    if eb == 0:
        out["skipped"] = "never held"
        return out
    x = rs - eb * rb
    out["excess_ann_pct"] = float(x.mean() * 252 * 100)
    for name, rule in (("E1", HAC_BANDWIDTH_RULE), ("E2", HAC_BANDWIDTH_RULE_LLSW)):
        h = hac_t_mean(x, rule=rule)
        out[name] = {"t": h.t, "p": norm_sf(h.t), "bandwidth": h.bandwidth}
    null = []
    for _ in range(K):
        e2 = markov(rng, len(rb), eb, out["mean_spell"])
        null.append(float(np.mean(e2 * rb - e2.mean() * rb)))
    obs = float(x.mean())
    out["E3"] = {"p": (1 + sum(v >= obs for v in null)) / (1 + K)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(m1.LIVE))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root)
    state, inst = m1.load(root)
    rng = np.random.default_rng(SEED)
    rows = []
    for sid in sorted({r["strategy_id"] for r in state if r["strategy_id"].startswith("S-BG")}):
        if sid in m1.EXCLUDE:
            rows.append({"strategy_id": sid, "skipped": m1.EXCLUDE[sid]})
            continue
        rows.append(one(state, sid, inst.get(sid, "?"), root, rng))
    ok = [r for r in rows if "skipped" not in r]
    summ = {k: {"p_below_0.05": sum(1 for r in ok if r[k]["p"] < 0.05),
                "p_below_0.10": sum(1 for r in ok if r[k]["p"] < 0.10)} for k in ("E1", "E2", "E3")}
    summ["n"] = len(ok)
    summ["E1_vs_E3_p_gap_mean"] = float(np.mean([r["E1"]["p"] - r["E3"]["p"] for r in ok]))
    rec = {"seed": SEED, "k": K, "summary": summ, "rows": rows}
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", a.out)
    print(json.dumps(summ, indent=1))
    for r in rows:
        if "skipped" in r:
            print(r["strategy_id"], "SKIPPED", r["skipped"])
            continue
        print(f"{r['strategy_id']:<11} n={r['n']:>3} TIM={r['time_in_market']:.2f} spell={r['mean_spell']:5.1f} "
              f"exc={r['excess_ann_pct']:+7.1f}%/yr  E1 t={r['E1']['t']:+.2f} p={r['E1']['p']:.3f}  "
              f"E2 t={r['E2']['t']:+.2f} p={r['E2']['p']:.3f}  E3 p={r['E3']['p']:.3f}")


if __name__ == "__main__":
    main()
