"""CL-666 / F162, second run: WHAT a crowded T1 costs, and the control derived from it.

    py -3.14 scripts/mc_cl666_g62_false_confirmation.py [--seeds 666 1149 20261113] [--out PATH]

Hussain, via amos-assistant 2026-11-13, sending asks 2 and 3 back: paper trading
declares no capacity limit (the 4.9-slot bar was CL-520's own C3, enforced by
nothing), so NAME the constraint a crowded T1 imposes, MEASURE it, RE-DERIVE the
control from it. Ask 1 is RULED (ledger d11fdeb3): a re-entrant's clock stops on
forward EDGE evidence, ARCH-06 section 43 G6-2.

THE CANDIDATE CONSTRAINTS, and where each is measured
* COMPUTE AND DATA: measured on the stores, not simulated
  (research/R-CL666-reentrant-time-limit.md section 6).
* READABILITY: not measurable; stated as judgement.
* FALSE CONFIRMATION AT G6-2: this run. The shipped bound is
  `evidence_sizing._evidence_sizing`, `edge_lower_95 = mean - Z_95 * se` with
  Z_95 = 1.96, a FIXED-SAMPLE interval. `scheduler.eligibility_from_evidence`
  reads it at every allocation trigger, as n grows. A null held in forward
  paper is asked again and again. A fixed-n interval peeked at repeatedly
  loses its error rate (Armitage, McPherson & Rowe 1969), and CL-520's run
  showed nulls are not cleaned up (K3: 97 to 98% still in T1 at 24 months).

R24 — PRE-REGISTERED 2026-11-13, before the first run (session A3, wt-A3).
World: `scripts/mc_cl520_t1_reentry.py`'s, imported unchanged (failed rows,
re-check bar, b in {10%, 1%, 0.1%}, w in {0.1, 0.3, 0.6}, null drag 0.25 annual
Sharpe with a zero-drag sensitivity), REPS = 10 per cell per seed. Forward
window H = 1,260 daily bars. G6-2 is asked once per bar from the ruled
30-observation floor. That is a priori: the evidence block is rewritten every
hourly cycle, and a daily-bar strategy's mean moves once a day.

ARMS (the G6-2 question only; ABSENT retirement as the parent, the earlier
event wins)
A0 SHIPPED: confirm the first bar n >= 30 with mean - 1.96 * sd / sqrt(n) > 0.
A1 ANYTIME-VALID: confirm the first bar with (S_n - B_n) / n > 0, where B_n is
   the normal-mixture boundary of the parent's ABSENT rule (rho = 100, the
   parent's a-priori constant) at one-sided alpha 0.025. That is G6-2's own
   "95%" two-sided, read one-sided. Same floor.
CONTROL a single look at a fixed n = 252 with A0's arithmetic must hold the
   nominal 0.025 on nulls at zero drag; otherwise the harness is wrong.

CRITERIA (each with its noise)
Q1 THE CONSTRAINT, NAMED: A0's per-null false confirmation within 24 and 60
   months, Wilson 95%. It is THE constraint iff its Wilson lower bound at 60
   months, zero drag, exceeds 0.025, the nominal error G6-2 states.
Q2 THE CONTROL HOLDS: A1's per-null false confirmation within 60 months, Wilson
   upper bound <= 0.025, at both drags, at every cell.
Q3 WHAT THE CONTROL COSTS: the share of real re-entrants confirmed within 60
   months, A1 against A0, and the median bars to confirmation. Reported; no bar.
Q4 THE BOOK-LEVEL COUNT: expected false confirmations among re-entered nulls at
   60 months, per 1,800 re-checked rows (20 a day x 90 days, the first run's
   D = 90), A0 against A1. Reported.
PLANTS: PL-F, A0 itself, must breach Q2's bar; it is the defect the control
   exists for. CONTROL as above must hold. A1 must hold Q2.
RECOMMEND A1 for re-entrants iff Q1 names the constraint and Q2 holds; then
no cap and no horizon. If Q1 does not name it, recommend nothing new: report
that no measured constraint binds.

TRIAL 2 — PRE-REGISTERED 2026-11-13 after trial 1, before its own run; a NEW,
COUNTED trial, not an amendment. Trial 1 (record g62_trial1_2026-11-13.json)
stands as RED.
* Why: Q2 failed on small N per cell. The b = 10% cells held 269 to 329 nulls,
  and A1's point estimates were 0.1 to 0.9% everywhere.
* Changed: REPS 10 -> 40 (`--reps`).
* One arm added: A2, ARCH-06 section 43 G6-2's own text, "over a
  PRE-REGISTERED window". The bound is asked ONCE, at n = W, with A0's
  arithmetic, unless the row was retired first; W in {504, 1260}, a priori two
  and five years.
* Unchanged: Q1 to Q4 and the plants. Q2 now applies to A1 and to each A2.
* RECOMMEND: the arm meeting Q2 with the larger Q3 (real confirmations within
  60 months); ties go to A2, the architecture's own text.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location(
    "mc_cl520_t1_reentry", ROOT / "scripts" / "mc_cl520_t1_reentry.py")
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

H = 1260
# F74 / CL-855 (session A6, 2026-11-19): the bare run is TRIAL 2, the pre-registered and counted trial the ledger
# records GREEN (docstring, "REPS 10 -> 40"); trial 1's 10 reps stands RED on its own record
# (g62_trial1_2026-11-13.json) and stays reachable with --reps 10. The bare run read trial 1 and was RED since 27b309fe.
REPS = 40
Z = 1.959963984540054          # evidence_sizing.Z_95, verbatim
ALPHA_ONE = 0.025
ROWS_90D = 1800
MONTHS = {24: 504, 60: 1260}
CHUNK = 400


def first_true(mask):
    return np.where(mask.any(1), mask.argmax(1) + 1, -1)


W_ONCE = (504, 1260)
ARMS = ("A0", "A1") + tuple(f"A2_W{w}" for w in W_ONCE)


def paths(rng, mu):
    """(retired, then one confirmation array per ARMS entry) bars per row, -1
    for never; for each arm the earlier of retire and confirm wins."""
    k = len(mu)
    outs = [np.zeros(0, int)] * (1 + len(ARMS))
    if k == 0:
        return outs
    res = [[] for _ in outs]
    n = np.arange(1, H + 1)
    ret_b = np.sqrt((n + P.RHO) * (np.log((n + P.RHO) / P.RHO) + 2 * math.log(1 / P.ALPHA)))
    conf_b = np.sqrt((n + P.RHO) * (np.log((n + P.RHO) / P.RHO) + 2 * math.log(1 / ALPHA_ONE)))
    floor = n >= P.FLOOR
    for i in range(0, k, CHUNK):
        m = mu[i:i + CHUNK]
        r = rng.standard_normal((len(m), H)) + m[:, None]
        s = np.cumsum(r, axis=1)
        s2 = np.cumsum(r * r, axis=1)
        mean = s / n
        var = np.maximum((s2 - n * mean * mean) / np.maximum(n - 1, 1), 1e-12)
        ret = first_true(((s + ret_b) / n < 0) & floor)
        a0 = first_true((mean - Z * np.sqrt(var / n) > 0) & floor)
        a1 = first_true(((s - conf_b) / n > 0) & floor)
        once = []
        for w in W_ONCE:
            hit = mean[:, w - 1] - Z * np.sqrt(var[:, w - 1] / w) > 0
            once.append(np.where(hit, w, -1))
        for j, c in enumerate([a0, a1] + once, start=1):
            c = np.where((ret > 0) & (c > 0) & (ret < c), -1, c)
            res[j].append(c)
        res[0].append(ret)
    return [np.concatenate(x) for x in res]


def control(rng, n_rows=20000, n=252):
    r = rng.standard_normal((n_rows, n))
    m, sd = r.mean(1), r.std(1, ddof=1)
    k = int((m - Z * sd / math.sqrt(n) > 0).sum())
    return k, n_rows, P.wilson(k, n_rows)


def by(c, d):
    return int(((c > 0) & (c <= d)).sum())


def run(seed, drag=P.C_DRAG, reps=REPS):
    rng = np.random.default_rng([seed, 662])
    cells = {}
    q2 = {arm: True for arm in ARMS[1:]}
    q1_hits = []
    for b in P.BASES:
        for w in P.W_WORLDS:
            a = {"re_real": 0, "re_null": 0}
            for arm in ARMS:
                for mo in MONTHS:
                    a[f"null_{arm}_{mo}"] = 0
                    a[f"real_{arm}_{mo}"] = 0
                a[f"real_{arm}_bars"] = []
            for _ in range(reps):
                n_real = int(round(P.N_FAIL * b))
                _, tn_r, true_r = P.failed_rows(rng, n_real, True, w)
                _, tn_n, _ = P.failed_rows(rng, P.N_FAIL - n_real, False, w)
                bar = max(P.T_SIDAK2, P.T_PASS * P.pdf.expected_bar_change(P.POOL_K, P.POOL_K + P.N_FAIL))
                in_r, in_n = tn_r > bar, tn_n > bar
                rp = paths(rng, true_r[in_r] / math.sqrt(P.T))[1:]
                npth = paths(rng, np.full(int(in_n.sum()), -drag))[1:]
                a["re_real"] += int(in_r.sum())
                a["re_null"] += int(in_n.sum())
                for arm, rc, nc in zip(ARMS, rp, npth):
                    for mo, d in MONTHS.items():
                        a[f"null_{arm}_{mo}"] += by(nc, d)
                        a[f"real_{arm}_{mo}"] += by(rc, d)
                    a[f"real_{arm}_bars"] += rc[rc > 0].tolist()
            cell = {"re_real": a["re_real"], "re_null": a["re_null"]}
            for arm in ARMS:
                for mo in MONTHS:
                    k = a[f"null_{arm}_{mo}"]
                    lo, hi = P.wilson(k, a["re_null"])
                    cell[f"null_false_conf_{arm}_m{mo}"] = [round(k / max(1, a["re_null"]), 4),
                                                            round(lo, 4), round(hi, 4)]
                    cell[f"real_conf_{arm}_m{mo}"] = round(a[f"real_{arm}_{mo}"] / max(1, a["re_real"]), 4)
                bars = a[f"real_{arm}_bars"]
                cell[f"real_median_bars_{arm}"] = float(np.median(bars)) if bars else None
            nulls_per_row = a["re_null"] / (reps * P.N_FAIL)
            reals_per_row = a["re_real"] / (reps * P.N_FAIL)
            for arm in ARMS:
                cell[f"book_false_conf_m60_{arm}_per1800"] = round(
                    nulls_per_row * ROWS_90D * cell[f"null_false_conf_{arm}_m60"][0], 2)
                cell[f"book_real_conf_m60_{arm}_per1800"] = round(
                    reals_per_row * ROWS_90D * cell[f"real_conf_{arm}_m60"], 2)
            for arm in ARMS[1:]:
                q2[arm] &= cell[f"null_false_conf_{arm}_m60"][2] <= ALPHA_ONE
            q1_hits.append(cell["null_false_conf_A0_m60"][1] > ALPHA_ONE)
            cells[f"b{b}_w{w}"] = cell
    pl_f_red = any(c["null_false_conf_A0_m60"][2] > ALPHA_ONE for c in cells.values())
    return {"seed": seed, "drag": drag, "reps": reps, "cells": cells, "Q1_named": all(q1_hits),
            "Q2_holds": q2, "PL_F_red": pl_f_red}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[666, 1149, 20261113])
    ap.add_argument("--reps", type=int, default=REPS)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    ck, cn, cw = control(np.random.default_rng([a.seeds[0], 252]))
    control_ok = cw[0] <= ALPHA_ONE <= cw[1]
    rows = ([run(s, reps=a.reps) for s in a.seeds]
            + [run(s, drag=0.0, reps=a.reps) for s in a.seeds])
    zero = [r for r in rows if r["drag"] == 0.0]
    q1 = all(r["Q1_named"] for r in zero)
    q2 = {arm: all(r["Q2_holds"][arm] for r in rows) for arm in ARMS[1:]}
    q3 = {arm: float(np.mean([c[f"real_conf_{arm}_m60"] for r in rows for c in r["cells"].values()]))
          for arm in ARMS[1:]}
    ok = [arm for arm in ARMS[1:] if q2[arm]]
    best = None
    if q1 and ok:
        top = max(q3[x] for x in ok)
        tied = [x for x in ok if abs(q3[x] - top) < 1e-9]
        best = next((x for x in tied if x.startswith("A2")), tied[0])
    green = control_ok and all(r["PL_F_red"] for r in zero) and bool(ok)
    text = json.dumps({"gate": "mc_cl666_g62_false_confirmation",
                       "gate_verdict": "GREEN" if green else "RED",
                       "reps": a.reps,
                       "control_single_look": [ck, cn, [round(x, 4) for x in cw], control_ok],
                       "Q1_false_confirmation_is_the_constraint": q1,
                       "Q2_holds_by_arm": q2,
                       "Q3_mean_real_conf_m60_by_arm": {k: round(v, 4) for k, v in q3.items()},
                       "recommend": (f"{best} for re-entrants; no cap, no horizon" if best
                                     else "no arm holds, or no measured constraint binds"),
                       "runs": rows}, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text[:600])
    print("GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
