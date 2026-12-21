r"""R-CL1135-1 gate (F284 / CL-1135): does an exposure-matched intercept stop a timing rule being sized on its
instrument's drift, without losing timers that have skill, and without touching the HOLD route?

Pre-registration: research/R-CL1135-1-edge-against-zero.md, the section "Step 4a: pre-registration 1".

    py -3.14 scripts/mc_cl1135_edge_benchmark.py --seed SEED --out artifacts/mc_cl1135/runN.json

THE OPTIONS SCORED (step 3 of the note). Every one sizes through the PRODUCTION sizer,
`adaptive_apex.testing.evidence_sizing.evidence_sizing`, on the strategy's returns, exactly as today:
  E0      today: the sized fraction as the sizer returns it (against zero).
  E3X     a timing route is sized ZERO when alpha_x = mean(r) - xbar * mean(b) <= 0, xbar = n_informative / n
          (the sizer's own counts); otherwise the E0 fraction, unchanged. The HOLD route is E0.
  E3OLS   as E3X with alpha = the OLS intercept of r on b over every bar (Jensen 1968).

THE WORLDS (all chosen a priori; daily bars, one instrument, no costs: costs are the same under every option,
so they move all three alike and decide nothing between them):
  b_t ~ Normal(MU, SIGMA), SIGMA = 0.02 a bar (a typical single-stock daily volatility).
  A timer holds x_t in {0, 1}: a two-state chain with exposure Q and switch probability 0.1 a bar (positions
  persist, as a rule's do). Skill S: on a bar where the chain says "out", the timer is "in" with probability S
  when b_t > 0; on a bar where it says "in", it is "out" with probability S when b_t < 0 (foresight of the
  bar's sign, a planted skill whose true intercept is computed from the planted draws, not asserted).
  r_t = x_t * b_t.
  W-ZERO   MU = 0,       S = 0        nothing to find
  W-BETA   MU = 0.0008,  S = 0        drift only (about 20% a year): the planted DEFECT case
  W-SKILL  MU in {0, 0.0008}, S = 0.04   a timer with skill
  W-NEG    MU = 0.0008,  S = -0.04 (the sign foresight reversed)   reported only
  W-HOLD   MU = 0.0008,  x_t = 1, route HOLD   the HOLD route
  Q in {0.3, 0.6}; N bars in {250, 1260} (1260 = G62_WINDOW_BARS); WORLDS per cell = 400.

THE CRITERIA (fixed in the pre-registration; repeated here only as code):
  C1  drift buys no more than nothing: at each Q and N, share sized by E3X in W-BETA minus share sized by E0
      in W-ZERO (a timer with nothing, under today's rule) <= 0.08.
  P1  the plant: E0 in W-BETA against E0 in W-ZERO, at N = 1260, each Q: the difference is >= 0.08 (C1's
      measure must see the defect).
  C2  skill is kept: for E3X, at N = 1260, each Q and MU, share sized(W-SKILL) >= 0.90 x E0's share there.
  C3  HOLD identity: in every W-HOLD world, E3X's fraction == E0's, exactly.
  ARM E3OLS replaces E3X only if E3OLS passes C1 and its W-SKILL share at N = 1260 exceeds E3X's by more than
      0.05 in some cell.
  F   feasibility: every deciding cell held decisions (E0 sized at least one world in it).

R24 below names the red plants and the green twins.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

R24 = {
    "red": ["P1: E0 on W-BETA against W-ZERO at N=1260 (the defect, planted: drift read as edge)"],
    "green": ["C1: E3X on the same W-BETA and W-ZERO worlds", "C3: W-HOLD, E3X identical to E0"],
    "same_path": "the production sizer evidence_sizing on every arm; E3X and E3OLS only zero a fraction",
    "seeds": {"fixed": [], "fresh": "pre-registered in research/R-CL1135-1-edge-against-zero.md"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from adaptive_apex.testing.evidence_sizing import evidence_sizing  # noqa: E402

SIGMA = 0.02
SWITCH = 0.1
QS = (0.3, 0.6)
NS = (250, 1260)
WORLDS = 400
DRIFT = 0.0008
SKILL = 0.04
C1_TOL = 0.08
C2_MIN = 0.90
ARM_MARGIN = 0.05


def draw(rng, n, mu, q, s, hold=False):
    b = [rng.gauss(mu, SIGMA) for _ in range(n)]
    if hold:
        return b, list(b), [1] * n
    x, state = [], 1 if rng.random() < q else 0
    for bt in b:
        # two-state chain with P(in->out) = SWITCH*(1-q), P(out->in) = SWITCH*q: stationary share in = q
        if state == 1 and rng.random() < SWITCH * (1 - q):
            state = 0
        elif state == 0 and rng.random() < SWITCH * q:
            state = 1
        xt = state
        if s > 0:
            if xt == 0 and bt > 0 and rng.random() < s:
                xt = 1
            elif xt == 1 and bt < 0 and rng.random() < s:
                xt = 0
        elif s < 0:
            if xt == 0 and bt < 0 and rng.random() < -s:
                xt = 1
            elif xt == 1 and bt > 0 and rng.random() < -s:
                xt = 0
        x.append(xt)
    r = [xt * bt for xt, bt in zip(x, b)]
    return b, r, x


def alpha_x(r, b, es):
    xbar = es.n_informative / es.n if es.n else 0.0
    return sum(r) / len(r) - xbar * sum(b) / len(b)


def alpha_ols(r, b):
    n = len(r)
    mb, mr = sum(b) / n, sum(r) / n
    sbb = sum((v - mb) ** 2 for v in b)
    if sbb <= 0:
        return 0.0
    beta = sum((u - mb) * (v - mr) for u, v in zip(b, r)) / sbb
    return mr - beta * mb


def score(rng, n, mu, q, s, hold=False):
    out = {"E0": 0, "E3X": 0, "E3OLS": 0, "frac_E0": 0.0, "frac_E3X": 0.0, "frac_E3OLS": 0.0,
           "true_alpha_x": 0.0, "hold_identity_breaks": 0}
    for _ in range(WORLDS):
        b, r, x = draw(rng, n, mu, q, s, hold)
        es = evidence_sizing(r)
        f0 = es.sized_fraction
        if hold:
            fx = fo = f0                                   # the HOLD route is E0 under both forms
        else:
            fx = f0 if alpha_x(r, b, es) > 0 else 0.0
            fo = f0 if alpha_ols(r, b) > 0 else 0.0
        if hold and fx != f0:
            out["hold_identity_breaks"] += 1
        for k, f in (("E0", f0), ("E3X", fx), ("E3OLS", fo)):
            out[k] += f > 0
            out["frac_" + k] += f
        xb = sum(x) / n
        out["true_alpha_x"] += sum(r) / n - xb * sum(b) / n
    for k in ("E0", "E3X", "E3OLS"):
        out["share_" + k] = out[k] / WORLDS
        out["frac_" + k] /= WORLDS
    out["true_alpha_x"] /= WORLDS
    return out


def run(seed):
    rng = random.Random(seed)
    cells = {}
    for n in NS:
        for q in QS:
            cells[f"W-ZERO|{q}|{n}"] = score(rng, n, 0.0, q, 0.0)
            cells[f"W-BETA|{q}|{n}"] = score(rng, n, DRIFT, q, 0.0)
            for mu in (0.0, DRIFT):
                cells[f"W-SKILL|{mu}|{q}|{n}"] = score(rng, n, mu, q, SKILL)
            cells[f"W-NEG|{q}|{n}"] = score(rng, n, DRIFT, q, -SKILL)
        cells[f"W-HOLD|1.0|{n}"] = score(rng, n, DRIFT, 1.0, 0.0, hold=True)
    verdict = {}
    c1, p1, c2, c1o, feas = [], [], [], [], []
    for n in NS:
        for q in QS:
            z, bt = cells[f"W-ZERO|{q}|{n}"], cells[f"W-BETA|{q}|{n}"]
            d = bt["share_E3X"] - z["share_E0"]
            c1.append((f"q={q} n={n}", round(d, 4), d <= C1_TOL))
            do = bt["share_E3OLS"] - z["share_E0"]
            c1o.append((f"q={q} n={n}", round(do, 4), do <= C1_TOL))
            feas.append((f"W-ZERO|{q}|{n}", z["E0"]))
            feas.append((f"W-BETA|{q}|{n}", bt["E0"]))
            if n == 1260:
                d0 = bt["share_E0"] - z["share_E0"]
                p1.append((f"q={q}", round(d0, 4), d0 >= C1_TOL))
                for mu in (0.0, DRIFT):
                    sk = cells[f"W-SKILL|{mu}|{q}|{n}"]
                    c2.append((f"mu={mu} q={q}", sk["share_E3X"], sk["share_E0"],
                               sk["share_E3X"] >= C2_MIN * sk["share_E0"]))
                    feas.append((f"W-SKILL|{mu}|{q}|{n}", sk["E0"]))
    c3_breaks = sum(cells[f"W-HOLD|1.0|{n}"]["hold_identity_breaks"] for n in NS)
    arm_ols = all(ok for _, _, ok in c1o) and any(
        cells[f"W-SKILL|{mu}|{q}|1260"]["share_E3OLS"] - cells[f"W-SKILL|{mu}|{q}|1260"]["share_E3X"] > ARM_MARGIN
        for mu in (0.0, DRIFT) for q in QS)
    verdict = {
        "C1": {"rows": c1, "pass": all(ok for _, _, ok in c1)},
        "P1_plant_red": {"rows": p1, "pass": all(ok for _, _, ok in p1)},
        "C2": {"rows": c2, "pass": all(r[-1] for r in c2)},
        "C3": {"hold_identity_breaks": c3_breaks, "pass": c3_breaks == 0},
        "ARM": {"E3OLS_replaces_E3X": arm_ols, "C1_for_E3OLS": c1o},
        "F": {"rows": feas, "pass": all(k > 0 for _, k in feas)},
    }
    verdict["GREEN"] = all(verdict[k]["pass"] for k in ("C1", "P1_plant_red", "C2", "C3", "F"))
    return {"seed": seed, "R24": R24, "constants": {"SIGMA": SIGMA, "SWITCH": SWITCH, "QS": QS, "NS": NS,
            "WORLDS": WORLDS, "DRIFT": DRIFT, "SKILL": SKILL, "C1_TOL": C1_TOL, "C2_MIN": C2_MIN,
            "ARM_MARGIN": ARM_MARGIN}, "cells": cells, "verdict": verdict}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rec = run(a.seed)
    text = json.dumps(rec, indent=1, default=str)
    v = rec["verdict"]
    for k in ("C1", "P1_plant_red", "C2", "C3", "F"):
        print(k, "PASS" if v[k]["pass"] else "FAIL", json.dumps({kk: vv for kk, vv in v[k].items() if kk != "pass"},
                                                              default=str))
    print("ARM", json.dumps(v["ARM"], default=str))
    print("GREEN" if v["GREEN"] else "RED")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if v["GREEN"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
