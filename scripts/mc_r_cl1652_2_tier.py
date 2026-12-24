"""MC gate for R-CL1652-2 (F283 / CL-1691, session A2): the weekly tier-change rule for the live
no-learning control. Registered in research/R-CL1652-2-weekly-tier-rule.md section 4 (372aef5d), with
its dated note (4d0e19a6): the engine is written HERE, not in learning_control, because the cluster is
ruling-blocked; if Hussain adopts R, the build moves `find_factor`, `EProcess` and `next_tier` into
learning_control unchanged and a test pins them against this file.

THE CLAIM UNDER TEST. An always-valid mixture likelihood ratio over finds, each find weighted at its
week's learned share s, keeps its false alarm at or below 0.025 a side under weekly reads for three
years, including when the share is chosen from the data (R's own tiers, and an adversarial policy),
while an uncorrected weekly read of the cumulative exact p does not.

Run:
  py -3.14 scripts/mc_r_cl1652_2_tier.py --fresh YYYYMMDD --out artifacts/R-CL1652-2/gate.json
  py -3.14 scripts/mc_r_cl1652_2_tier.py --fresh 0 --reps 20 --smoke   (crash-only, no record)
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adaptive_apex.health.learning_control import conditional_p  # noqa: E402

R24 = {
    "red": ["O1: the cumulative exact conditional p read every week at 0.025, first crossing acts; "
            "(b) requires it to read WORKS under W0 at lambda 1.15 in more than 0.05 of replicates"],
    "green": ["R: the e-process tiers; (a) false WORKS, HARMS and meets(1.5) at most 0.0355 under W0 "
              "(and rho 1.5 for meets), with R's own tiers and adversarial tiers"],
    "same_path": "learning_control.conditional_p (imported); find_factor, EProcess, next_tier "
                 "(here, to move unchanged into learning_control on adoption)",
    "seeds": {"fixed": [1652, 2039], "fresh": "the run day as YYYYMMDD"},
}

# --- the engine (to move into learning_control unchanged on adoption) -------------------------
TIERS = (0.35, 0.20, 0.10, 0.05)
RHO_GRID = (1.5, 2.0, 3.0, 5.0, 10.0)
ALPHA_SIDE = 0.025
RHO_MINS = (1.25, 1.5, 2.0)
_TRACK = tuple(sorted(set(RHO_GRID) | {1.0 / r for r in RHO_GRID} | {1.0} | set(RHO_MINS)))


def find_factor(rho: float, s: float, learned: bool) -> float:
    """The likelihood of a find's arm under rate ratio rho, over its likelihood under equal rates.
    A find falls in the learned arm with probability rho s / (rho s + 1 - s)."""
    d = rho * s + 1.0 - s
    return (rho / d) if learned else (1.0 / d)


class EProcess:
    """Cumulative log likelihood of every find's arm under each tracked rho, at its week's s."""

    def __init__(self):
        self.L = {r: 0.0 for r in _TRACK}
        self.n = 0

    def add(self, s: float, learned: bool) -> None:
        if not 0.0 < s < 1.0:
            raise ValueError(f"learned share {s} must be in (0, 1)")
        for r in _TRACK:
            d = r * s + 1.0 - s
            self.L[r] += math.log((r * s / d) if learned else ((1.0 - s) / d))
        self.n += 1

    def _mix(self, alts, base) -> float:
        lb = self.L[base]
        return statistics.fmean(math.exp(self.L[a] - lb) for a in alts)

    def works(self) -> bool:
        return self._mix(RHO_GRID, 1.0) >= 1.0 / ALPHA_SIDE

    def harms(self) -> bool:
        return self._mix(tuple(1.0 / r for r in RHO_GRID), 1.0) >= 1.0 / ALPHA_SIDE

    def meets(self, rho_min: float) -> bool:
        alts = tuple(r for r in _TRACK if r > rho_min)
        return self._mix(alts, rho_min) >= 1.0 / ALPHA_SIDE

    def below(self, rho_min: float) -> bool:
        alts = tuple(r for r in _TRACK if r < rho_min)
        return self._mix(alts, rho_min) >= 1.0 / ALPHA_SIDE


def next_tier(c: float, ep: EProcess, rho_min: float) -> float:
    """R: one tier down when the always-valid lower bound on rho reaches rho_min; else hold."""
    if c not in TIERS:
        raise ValueError(f"control share {c} is not a tier {TIERS}")
    i = TIERS.index(c)
    if ep.meets(rho_min) and i + 1 < len(TIERS):
        return TIERS[i + 1]
    return c


# --- the world ---------------------------------------------------------------------------------
WEEKS = 156
LAMBDAS = (0.222, 1.15)
RHOS = (1.0, 1.5, 2.0, 3.0, 5.0, 10.0)


def poisson(rng, mu):
    if mu <= 0:
        return 0
    lim, k, p = math.exp(-mu), 0, 1.0
    while True:
        p *= rng.random()
        if p <= lim:
            return k
        k += 1


def rho_at(world_rho, week):
    if world_rho == "Wr":
        return 3.0 if week < 52 else 1.0 / 3.0
    return world_rho


def one(rng, lam, world_rho, policy, rho_min):
    """One replicate. policy: 'R' (next_tier) or 'adv' (0.95 if newest find learned, else 0.65)."""
    ep = EProcess()
    c = TIERS[0]
    newest_learned = False
    first = {"works": None, "harms": None, "meets": {m: None for m in RHO_MINS}, "step": None,
             "o1_works": None, "o1_harms": None, "below": None}
    nL = nC = kL = kC = 0
    ctrl_share = []
    for w in range(WEEKS):
        s = (0.95 if newest_learned else 0.65) if policy == "adv" else 1.0 - c
        ctrl_share.append(1.0 - s)
        rho = rho_at(world_rho, w)
        fl, fc = poisson(rng, s * lam), poisson(rng, (1.0 - s) * lam / rho)
        arms = [True] * fl + [False] * fc
        rng.shuffle(arms)
        for a in arms:
            ep.add(s, a)
            newest_learned = a
        nL, nC, kL, kC = nL + s, nC + (1.0 - s), kL + fl, kC + fc
        if first["works"] is None and ep.works():
            first["works"] = w
        if first["harms"] is None and ep.harms():
            first["harms"] = w
        if first["below"] is None and ep.below(rho_min):
            first["below"] = w
        for m in RHO_MINS:
            if first["meets"][m] is None and ep.meets(m):
                first["meets"][m] = w
        if fl + fc:
            if first["o1_works"] is None:
                p = conditional_p(kL, max(1, round(1000 * nL)), kC, max(1, round(1000 * nC)), "greater")
                if p is not None and p < ALPHA_SIDE:
                    first["o1_works"] = w
            if first["o1_harms"] is None:
                p = conditional_p(kL, max(1, round(1000 * nL)), kC, max(1, round(1000 * nC)), "less")
                if p is not None and p < ALPHA_SIDE:
                    first["o1_harms"] = w
        if policy == "R":
            nc = next_tier(c, ep, rho_min)
            if nc != c and first["step"] is None:
                first["step"] = w
            c = nc
    first["ctrl_share"] = statistics.fmean(ctrl_share)
    first["final_c"] = c
    return first


def fixed_read(rng, lam, rho):
    """F: one exact conditional read at week 156, s fixed at 0.65."""
    kL = poisson(rng, 0.65 * lam * WEEKS)
    kC = poisson(rng, 0.35 * lam / rho * WEEKS)
    p = conditional_p(kL, 650, kC, 350, "greater")
    return p is not None and p < ALPHA_SIDE


def share(xs):
    return sum(1 for x in xs if x is not None) / len(xs)


def by(xs, wk):
    return sum(1 for x in xs if x is not None and x < wk) / len(xs)


def med(xs):
    v = sorted(x for x in xs if x is not None)
    return None if len(v) * 2 < len(xs) else v[len(xs) // 2]


def run_seed(seed, reps, rho_min=1.5):
    out = {}
    for lam in LAMBDAS:
        for world in RHOS + ("Wr",):
            for policy in (("R", "adv") if world == 1.0 else ("R",)):
                key = f"lam{lam}|rho{world}|{policy}"
                rng = random.Random(f"{seed}|{key}")
                rs = [one(rng, lam, world, policy, rho_min) for _ in range(reps)]
                frng = random.Random(f"{seed}|{key}|F")
                cell = {
                    "P_works_ever": share([r["works"] for r in rs]),
                    "P_harms_ever": share([r["harms"] for r in rs]),
                    "P_meets_ever": {str(m): share([r["meets"][m] for r in rs]) for m in RHO_MINS},
                    "P_below_ever": share([r["below"] for r in rs]),
                    "P_o1_works_ever": share([r["o1_works"] for r in rs]),
                    "P_o1_harms_ever": share([r["o1_harms"] for r in rs]),
                    "P_step_by": {str(k): by([r["step"] for r in rs], k) for k in (52, 104, 156)},
                    "median_step_week": med([r["step"] for r in rs]),
                    "P_harms_by_104": by([r["harms"] for r in rs], 104),
                    "median_harms_week": med([r["harms"] for r in rs]),
                    "mean_control_share": round(statistics.fmean(r["ctrl_share"] for r in rs), 4),
                    "final_c": {str(t): sum(1 for r in rs if r["final_c"] == t) / reps for t in TIERS},
                }
                if world not in ("Wr",) and policy == "R":
                    cell["F_power_156"] = sum(fixed_read(frng, lam, world) for _ in range(reps)) / reps
                out[key] = cell
    return out


def criteria(per, reps):
    bound = ALPHA_SIDE + 3 * math.sqrt(ALPHA_SIDE * (1 - ALPHA_SIDE) / reps)
    a, b = {}, {}
    for s, cells in per.items():
        bad = []
        for lam in LAMBDAS:
            for pol in ("R", "adv"):
                c = cells[f"lam{lam}|rho1.0|{pol}"]
                for name in ("P_works_ever", "P_harms_ever"):
                    if c[name] > bound:
                        bad.append(f"{lam}|{pol}|{name}={c[name]}")
                if c["P_meets_ever"]["1.5"] > bound:
                    bad.append(f"{lam}|{pol}|meets1.5={c['P_meets_ever']['1.5']}")
            c15 = cells[f"lam{lam}|rho1.5|R"]
            if c15["P_meets_ever"]["1.5"] > bound:
                bad.append(f"{lam}|rho1.5|meets1.5={c15['P_meets_ever']['1.5']}")
        a[s] = bad
        b[s] = cells["lam1.15|rho1.0|R"]["P_o1_works_ever"] > 0.05
    return {"bound": round(bound, 4), "a_failures": a, "a_every_seed": all(not v for v in a.values()),
            "b_red_caught": b, "b_every_seed": all(b.values())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.smoke:
        per = {"0": run_seed(0, a.reps)}
        print(json.dumps({"smoke": True, "cells": len(per["0"])}))
        return 0
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per = {str(s): run_seed(s, a.reps) for s in seeds}
    crit = criteria(per, a.reps)
    if not crit["b_every_seed"]:
        outcome = "VOID-RED-NOT-CAUGHT"
    else:
        outcome = "PASS" if crit["a_every_seed"] else "FAIL"
    rec = {"gate": "mc_r_cl1652_2_tier", "outcome": outcome, "criteria": crit, "per_seed": per,
           "r24": R24, "reps": a.reps, "weeks": WEEKS}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "\n", a.out)
    print(json.dumps({"outcome": outcome, "criteria": crit}, indent=1))
    return 0 if outcome == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
