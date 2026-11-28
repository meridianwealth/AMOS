"""CL-520 / R-CL520-1, third break-test: RE-ENTRY TO T1 on a re-check.

    py -3.14 scripts/mc_cl520_t1_reentry.py [--seeds 520 1149 20261111] [--out PATH]

Hussain, on P2 (relayed by amos-assistant, 2026-11-11): *"when i say pass i
mean forward testing so it can prove its worth there"*. A once-failed row
that passes a re-check under the new delay figure RE-ENTERS T1 forward paper,
never a pass and never live; T1 and T2 judge it as any other. Extends
`scripts/mc_cl520_rejudge_policy.py`'s world (same t-stat model, same
holdout-reuse split w, same delays) without rewriting it.

THE DESIGN UNDER TEST
* as-built retire-only + P1 retire-only drift re-check at both bounds of at
  least 100 decisions (kept, unchanged: neither touches a FAILED row);
* RE-ENTRY: a row that FAILED first and re-checks at
  t_new > max(T_SIDAK2, T_PASS * pool_scale) enters T1, where pool_scale is
  `pool_deflation.expected_bar_change(K, K + m)` with every re-check counted
  (m = rows re-checked) — the re-check is a look in the KC4 pool AND the row's
  second look (Sidak). The pool's N rises by m, exactly.

R24 — PRE-REGISTERED 2026-11-11, before the first run (fork of session A6).
Population: N_FAIL = 10,000 failed-first rows per replication, of which a
base rate b in {10%, 1%, 0.1%} are REAL fast edges (t at zero delay ~ N(3,1),
decaying exp(-d/1,800 s); old delay 3,600 s, new 5 s, as the parent gate),
the rest NULL; w in {0.1, 0.3, 0.6}; 30 replications per (b, w) per seed.

T1 forward proxy (stated; the shipped judge's inputs are not simulable here):
* each re-entrant trades H = 756 forward daily bars, r ~ N(mu, 1); a REAL
  edge's net per-bar mean is its new-delay t / sqrt(T) (T = 5,000 holdout
  bars, the parent's); a NULL's is -C with C = 0.25 / sqrt(252) per bar (a
  priori: an annual Sharpe drag of 0.25 from the registry's costs), plus a
  sensitivity at C = 0;
* RETIRE = T-R14's ABSENT, as `forward_judge` rules it (*"anytime-valid upper
  bound below the registered-cost BREAK-EVEN ... alpha 0.05 one-sided"*):
  a normal-mixture confidence sequence (Robbins 1970; Howard et al. 2021),
  rho = 100 a priori, upper bound on the mean below 0, asked from the ruled
  30-informative floor. R-CL-16's stop-out is NOT modelled, so retirement
  times are UPPER bounds (it can only retire sooner);
* T2-ELIGIBLE = the forward t at or above `promotion_judge.STOP_Z` (2.576)
  at n >= 252, asked every 21 bars (a priori, monthly) — a stricter bar than
  1.96 because the look repeats; a proxy for the T2 gate, never the gate.

CRITERIA (each with its noise; ties go to NO re-entry)
C1 PRECISION: real / re-admitted per (b, w), pooled over replications, with
   a Wilson 95% CI; reported "below 50%" where the CI's upper end is under 0.5.
C2 FALSE T2: the share of re-entered NULLS reaching T2-eligible over H, Wilson
   upper bound at or under 0.025 (the creation judge's nominal one-sided
   false-pass rate, T_PASS = 1.96) at every (b, w), C = 0.25 drag.
C3 CAPACITY: extra T1 slots at 12 months, scaled to the MEASURED population
   of failed rows priced under the declared bound (16, `bg_failures.jsonl`,
   `fill_convention.plan.target` = close_plus_bound, measured 2026-11-11):
   at or under 10% of the current T1 book (49 rows, `data/tester/registry.jsonl`,
   measured), i.e. 4.9 slots. Also reported at the 2,682 sub-day failures.
C4 SAFETY, each held by a plant that must go RED:
   PL-A a re-entry that BYPASSES T1 (marked T2-eligible at entry): caught by
        "no re-entrant is T2-eligible with fewer than 252 forward bars";
   PL-B a re-entry whose re-check is NOT counted: caught by "pool N rose by
        exactly m";
   TWIN the design as specified: both invariants hold, and no re-entrant is
        LIVE without T1 and T2 flags (live is never set here at all).
RE-ENTRY HOLDS iff C2, C3 and C4 hold; C1 is reported per base rate.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research import pool_deflation as pdf  # noqa: E402

T_PASS = 1.96
T_SIDAK2 = 2.2414027276
STOP_Z = 2.5758293035489004
T = 5000
D_OLD, D_NEW, TAU_FAST = 3600.0, 5.0, 1800.0
N_FAIL = 10000
BASES = (0.10, 0.01, 0.001)
W_WORLDS = (0.1, 0.3, 0.6)
REPS = 30
H = 756
FLOOR = 30
RHO = 100.0
ALPHA = 0.05
C_DRAG = 0.25 / math.sqrt(252)
POOL_K = 5000
MEASURED_BOUND_FAILS = 16
MEASURED_SUBDAY_FAILS = 2682
BOOK = 49
CAP_SHARE = 0.10


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def failed_rows(rng, n, real, w):
    """t_old, t_new and the TRUE new-delay t for n rows that FAILED first."""
    out_old, out_new, out_true = [], [], []
    need = n
    while need > 0:
        m = max(need * 3, 64)
        if real:
            t0 = rng.normal(3.0, 1.0, m)
            tt_old, tt_new = t0 * math.exp(-D_OLD / TAU_FAST), t0 * math.exp(-D_NEW / TAU_FAST)
        else:
            tt_old = tt_new = np.zeros(m)
        shared = rng.standard_normal(m)
        to = tt_old + math.sqrt(1 - w) * shared + math.sqrt(w) * rng.standard_normal(m)
        tn = tt_new + math.sqrt(1 - w) * shared + math.sqrt(w) * rng.standard_normal(m)
        keep = to <= T_PASS
        out_old.append(to[keep]); out_new.append(tn[keep]); out_true.append(tt_new[keep])
        need -= int(keep.sum())
    cat = lambda xs: np.concatenate(xs)[:n]
    return cat(out_old), cat(out_new), cat(out_true)


def forward(rng, mu, h=H):
    """For each re-entrant: (retired_at or -1, t2_at or -1, n_active_by_month)."""
    k = len(mu)
    if k == 0:
        return np.zeros(0, int), np.zeros(0, int)
    r = rng.standard_normal((k, h)) + mu[:, None]
    s = np.cumsum(r, axis=1)
    n = np.arange(1, h + 1)
    bound = np.sqrt((n + RHO) * (np.log((n + RHO) / RHO) + 2 * math.log(1 / ALPHA)))
    upper = (s + bound) / n
    retire = (upper < 0) & (n >= FLOOR)
    t = s / np.sqrt(n)
    asked = (n >= 252) & ((n - 252) % 21 == 0)
    t2 = (t >= STOP_Z) & asked
    ret_at = np.where(retire.any(1), retire.argmax(1) + 1, -1)
    t2_at = np.where(t2.any(1), t2.argmax(1) + 1, -1)
    # a row retires or promotes at whichever comes first; the other never happens
    both = (ret_at > 0) & (t2_at > 0)
    t2_at = np.where(both & (ret_at < t2_at), -1, t2_at)
    ret_at = np.where(both & (t2_at > 0) & (t2_at < ret_at), -1, ret_at)
    return ret_at, t2_at


def one_rep(rng, b, w, drag, plant=None):
    n_real = int(round(N_FAIL * b))
    n_null = N_FAIL - n_real
    _, tn_r, true_r = failed_rows(rng, n_real, True, w)
    _, tn_n, _ = failed_rows(rng, n_null, False, w)
    m = N_FAIL                                   # every failed row is re-checked
    pool_before = POOL_K
    pool_after = pool_before + (0 if plant == "PL-B" else m)
    scale = pdf.expected_bar_change(pool_before, pool_after)
    bar = max(T_SIDAK2, T_PASS * scale)
    in_r, in_n = tn_r > bar, tn_n > bar
    mu_r = true_r[in_r] / math.sqrt(T)
    mu_n = np.full(int(in_n.sum()), -drag)
    ret_r, t2_r = forward(rng, mu_r)
    ret_n, t2_n = forward(rng, mu_n)
    fwd_bars_at_t2 = np.concatenate([t2_r[t2_r > 0], t2_n[t2_n > 0]])
    if plant == "PL-A":                          # a bypass: T2 at entry, zero forward bars
        fwd_bars_at_t2 = np.concatenate([fwd_bars_at_t2, np.zeros(int(in_n.sum()) + int(in_r.sum()))])
    months = {1: 21, 6: 126, 12: 252, 36: 756}

    def active(ret, t2, d):
        gone = ((ret > 0) & (ret <= d)) | ((t2 > 0) & (t2 <= d))
        return int((~gone).sum())
    return {
        "re_real": int(in_r.sum()), "re_null": int(in_n.sum()),
        "null_t2": int((t2_n > 0).sum()), "null_retired": int((ret_n > 0).sum()),
        "null_ret_times": ret_n[ret_n > 0].tolist(),
        "real_t2": int((t2_r > 0).sum()), "real_retired": int((ret_r > 0).sum()),
        "active": {mo: active(ret_r, t2_r, d) + active(ret_n, t2_n, d) for mo, d in months.items()},
        "inv_no_bypass": bool(np.all(fwd_bars_at_t2 >= 252)),
        "inv_counted": pool_after - pool_before == m,
        "pool_scale": scale, "bar": bar,
    }


def run(seed, drag=C_DRAG):
    rng = np.random.default_rng([seed, 1149])
    out = {}
    c2 = True
    twin_ok = True
    for b in BASES:
        for w in W_WORLDS:
            agg = {"re_real": 0, "re_null": 0, "null_t2": 0, "null_retired": 0, "real_t2": 0,
                   "real_retired": 0, "times": [], "act": {1: 0, 6: 0, 12: 0, 36: 0}}
            for _ in range(REPS):
                r = one_rep(rng, b, w, drag)
                twin_ok &= r["inv_no_bypass"] and r["inv_counted"]
                for k in ("re_real", "re_null", "null_t2", "null_retired", "real_t2", "real_retired"):
                    agg[k] += r[k]
                agg["times"] += r["null_ret_times"]
                for mo in agg["act"]:
                    agg["act"][mo] += r["active"][mo]
            re = agg["re_real"] + agg["re_null"]
            prec = wilson(agg["re_real"], re)
            ft2 = wilson(agg["null_t2"], agg["re_null"])
            c2 &= ft2[1] <= 0.025
            per_row = {mo: v / (REPS * N_FAIL) for mo, v in agg["act"].items()}
            out[f"b{b}_w{w}"] = {
                "readmitted_per_rep": re / REPS,
                "precision": [round(agg["re_real"] / re, 4) if re else None,
                              round(prec[0], 4), round(prec[1], 4)],
                "precision_below_half": prec[1] < 0.5,
                "false_t2": [agg["null_t2"], agg["re_null"], round(ft2[1], 4)],
                "null_retired_share": round(agg["null_retired"] / max(1, agg["re_null"]), 4),
                "null_retire_median_bars": (float(np.median(agg["times"])) if agg["times"] else None),
                "real_survival": round(1 - agg["real_retired"] / max(1, agg["re_real"]), 4),
                "real_to_t2": round(agg["real_t2"] / max(1, agg["re_real"]), 4),
                "slots_at_12m_measured16": round(per_row[12] * MEASURED_BOUND_FAILS, 3),
                "slots_at_12m_subday2682": round(per_row[12] * MEASURED_SUBDAY_FAILS, 2),
                "slots_by_month_measured16": {mo: round(v * MEASURED_BOUND_FAILS, 3)
                                              for mo, v in per_row.items()},
            }
    c3 = all(v["slots_at_12m_measured16"] <= BOOK * CAP_SHARE for v in out.values())
    pa = one_rep(rng, 0.01, 0.3, drag, plant="PL-A")
    pb = one_rep(rng, 0.01, 0.3, drag, plant="PL-B")
    res = {"seed": seed, "cells": out, "C2": c2, "C3": c3, "TWIN": twin_ok,
           "PL_A_red": not pa["inv_no_bypass"], "PL_B_red": not pb["inv_counted"]}
    res["C4"] = twin_ok and res["PL_A_red"] and res["PL_B_red"]
    res["REENTRY_HOLDS"] = c2 and c3 and res["C4"]
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[520, 1149, 20261111])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rows = [run(s) for s in a.seeds]
    sens = run(a.seeds[0], drag=0.0)
    gate_green = all(r["C4"] for r in rows)
    text = json.dumps({"gate": "mc_cl520_t1_reentry", "gate_verdict": "GREEN" if gate_green else "RED",
                       "reentry_holds_every_seed": all(r["REENTRY_HOLDS"] for r in rows),
                       "seeds": rows, "sensitivity_zero_drag_seed0": sens}, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text[:200])
    print("GREEN" if gate_green else "RED")
    return 0 if gate_green else 1


if __name__ == "__main__":
    sys.exit(main())
