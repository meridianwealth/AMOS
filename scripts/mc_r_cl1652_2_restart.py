"""MC gate for R-CL1652-2's ruled variant R-B (F283 / CL-1691, session A2): fresh evidence for each
tier step, rho_min 1.25, as Hussain ruled in ledger addendum 2048. Registered in
research/R-CL1652-2-weekly-tier-rule.md section 6, committed alone before this file.

THE CLAIM UNDER TEST. Restarting the step product at every tier makes each step spend its own 0.025
at that tier's learned share, while a standing product that is never restarted keeps WORKS and HARMS
valid; the carried-over rule R-A (section 4's `next_tier` on one product) instead falls to the floor
within weeks of its first step.

The engine is section 4's gate, imported and pinned by blob: only the restart loop is new here.

Run:
  py -3.14 scripts/mc_r_cl1652_2_restart.py --fresh YYYYMMDD --out artifacts/R-CL1652-2/restart_gate.json
  py -3.14 scripts/mc_r_cl1652_2_restart.py --fresh 0 --reps 20 --smoke   (crash-only, no record)
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import pathlib
import random
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

TIER_GATE = HERE / "scripts" / "mc_r_cl1652_2_tier.py"
TIER_GATE_BLOB = "9c8ceddaf94c0f426302295e0ad6dbabfcb68ecf"


def _git_blob(path: pathlib.Path) -> str:
    # git's own blob id of the file as committed: CRLF in a checkout (core.autocrlf) is undone first
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _load_tier_gate():
    got = _git_blob(TIER_GATE)
    if got != TIER_GATE_BLOB:
        raise SystemExit(f"REFUSED: {TIER_GATE.name} is blob {got}, registered {TIER_GATE_BLOB}")
    spec = importlib.util.spec_from_file_location("mc_r_cl1652_2_tier", TIER_GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _load_tier_gate()
EProcess, next_tier, poisson, rho_at = T.EProcess, T.next_tier, T.poisson, T.rho_at
TIERS, ALPHA_SIDE = T.TIERS, T.ALPHA_SIDE

R24 = {
    "red": ["R-A: section 4's carried-over next_tier at rho_min 1.25; (b) requires that more than 0.5 "
            "of its stepped replicates reach the floor within 4 weeks of the first step at lambda 1.15, "
            "rho 5"],
    "green": ["R-B: step product restarted at each tier, standing product never restarted; (a1) a "
              "fresh step product at each tier's share meets(1.25) at most 0.0355 under rho 1 and "
              "1.25; (a2) standing WORKS/HARMS and any step at most 0.0355 under W0"],
    "same_path": "scripts/mc_r_cl1652_2_tier.py (blob 9c8cedda): find_factor, EProcess, next_tier, "
                 "poisson, rho_at, TIERS, ALPHA_SIDE; to move unchanged into learning_control",
    "seeds": {"fixed": [1652, 2039], "fresh": "the run day as YYYYMMDD"},
}

RHO_MIN = 1.25
WEEKS = 156
LAMBDAS = (0.222, 1.15)
RHOS = (1.0, 1.25, 1.5, 2.0, 3.0, 5.0, 10.0)


def _week_finds(rng, s, lam, rho):
    fl, fc = poisson(rng, s * lam), poisson(rng, (1.0 - s) * lam / rho)
    arms = [True] * fl + [False] * fc
    rng.shuffle(arms)
    return arms


def run_rb(rng, lam, world, policy):
    """R-B. policy 'R' (tiers) or 'adv' (0.95 if the newest find was learned, else 0.65; no tiers)."""
    standing, step = EProcess(), EProcess()
    c, newest = TIERS[0], False
    steps, first = [], {"works": None, "harms": None, "below": None, "meets": None}
    shares = []
    for w in range(WEEKS):
        s = (0.95 if newest else 0.65) if policy == "adv" else 1.0 - c
        shares.append(1.0 - s)
        arms = _week_finds(rng, s, lam, rho_at(world, w))
        for a in arms:
            standing.add(s, a)
            step.add(s, a)
            newest = a
        if not arms:
            continue  # neither product moved, so no read can change this week
        for k, fn in (("works", standing.works), ("harms", standing.harms),
                      ("below", lambda: standing.below(RHO_MIN))):
            if first[k] is None and fn():
                first[k] = w
        if step.meets(RHO_MIN):
            if first["meets"] is None:
                first["meets"] = w
            if policy == "R" and c != TIERS[-1]:
                c = TIERS[TIERS.index(c) + 1]
                steps.append(w)
                step = EProcess()
    return {**first, "steps": steps, "final_c": c, "ctrl_share": statistics.fmean(shares)}


def run_ra(rng, lam, world):
    """R-A, the RED: section 4's next_tier on one carried-over product."""
    ep, c, steps, shares = EProcess(), TIERS[0], [], []
    for w in range(WEEKS):
        s = 1.0 - c
        shares.append(c)
        for a in _week_finds(rng, s, lam, rho_at(world, w)):
            ep.add(s, a)
        nc = next_tier(c, ep, RHO_MIN)
        if nc != c:
            steps.append(w)
        c = nc
    return {"steps": steps, "final_c": c, "ctrl_share": statistics.fmean(shares)}


def run_fixed(rng, lam, rho, c):
    """A fresh step product held at tier c for 156 weeks: the week it first meets(1.25), or None."""
    ep, s = EProcess(), 1.0 - c
    for w in range(WEEKS):
        arms = _week_finds(rng, s, lam, rho)
        for a in arms:
            ep.add(s, a)
        if arms and ep.meets(RHO_MIN):
            return w
    return None


def _share(xs):
    return sum(1 for x in xs if x is not None) / len(xs)


def _by(xs, wk):
    return sum(1 for x in xs if x is not None and x < wk) / len(xs)


def _med(xs):
    v = sorted(x for x in xs if x is not None)
    return v[len(v) // 2] if v else None


def _nth(rs, i):
    return [r["steps"][i] if len(r["steps"]) > i else None for r in rs]


def _summary(rs, reps):
    first = _nth(rs, 0)
    stepped = [r for r in rs if r["steps"]]
    fast = [r for r in stepped if len(r["steps"]) >= 3 and r["steps"][2] - r["steps"][0] <= 4]
    return {"P_step_ever": _share(first),
            "P_first_step_by": {str(k): _by(first, k) for k in (52, 104, 156)},
            "median_first_step_week_of_stepped": _med(first),
            "median_second_step_week_of_stepped": _med(_nth(rs, 1)),
            "P_two_or_more_steps": _share(_nth(rs, 1)),
            "floor_within_4wk_of_first_step_of_stepped": (round(len(fast) / len(stepped), 4)
                                                          if stepped else None),
            "n_stepped": len(stepped),
            "P_step_in_first_year": _by(first, 52),
            "final_c": {str(t): sum(1 for r in rs if r["final_c"] == t) / reps for t in TIERS},
            "mean_control_share": round(statistics.fmean(r["ctrl_share"] for r in rs), 4)}


def run_seed(seed, reps):
    out = {}
    for lam in LAMBDAS:
        for world in RHOS + ("Wr",):
            key = f"lam{lam}|rho{world}"
            rng = random.Random(f"{seed}|{key}|RB")
            rb = [run_rb(rng, lam, world, "R") for _ in range(reps)]
            cell = {"RB": {**_summary(rb, reps),
                           "P_works_ever": _share([r["works"] for r in rb]),
                           "P_harms_ever": _share([r["harms"] for r in rb]),
                           "P_below_ever": _share([r["below"] for r in rb]),
                           "P_harms_by_104": _by([r["harms"] for r in rb], 104)}}
            rng = random.Random(f"{seed}|{key}|RA")
            cell["RA"] = _summary([run_ra(rng, lam, world) for _ in range(reps)], reps)
            if world == 1.0:
                rng = random.Random(f"{seed}|{key}|ADV")
                adv = [run_rb(rng, lam, world, "adv") for _ in range(reps)]
                cell["RB_adv"] = {"P_works_ever": _share([r["works"] for r in adv]),
                                  "P_harms_ever": _share([r["harms"] for r in adv]),
                                  "P_meets_ever": _share([r["meets"] for r in adv])}
            if world in (1.0, 1.25):
                fx = {}
                for c in TIERS:
                    rng = random.Random(f"{seed}|{key}|FIX{c}")
                    fx[str(c)] = _share([run_fixed(rng, lam, world, c) for _ in range(reps)])
                cell["fixed_start_P_meets_ever"] = fx
            out[key] = cell
    return out


def criteria(per, reps):
    bound = ALPHA_SIDE + 3 * math.sqrt(ALPHA_SIDE * (1 - ALPHA_SIDE) / reps)
    a, b = {}, {}
    for s, cells in per.items():
        bad = []
        for lam in LAMBDAS:
            for rho in (1.0, 1.25):
                for c, v in cells[f"lam{lam}|rho{rho}"]["fixed_start_P_meets_ever"].items():
                    if v > bound:
                        bad.append(f"a1|{lam}|rho{rho}|c{c}={v}")
            w0 = cells[f"lam{lam}|rho1.0"]
            for name, v in (("RB.works", w0["RB"]["P_works_ever"]), ("RB.harms", w0["RB"]["P_harms_ever"]),
                            ("RB.any_step", w0["RB"]["P_step_ever"]),
                            ("adv.works", w0["RB_adv"]["P_works_ever"]),
                            ("adv.harms", w0["RB_adv"]["P_harms_ever"])):
                if v > bound:
                    bad.append(f"a2|{lam}|{name}={v}")
        a[s] = bad
        f = cells["lam1.15|rho5.0"]["RA"]["floor_within_4wk_of_first_step_of_stepped"]
        b[s] = f is not None and f > 0.5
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
    rec = {"gate": "mc_r_cl1652_2_restart", "outcome": outcome, "criteria": crit, "per_seed": per,
           "r24": R24, "reps": a.reps, "weeks": WEEKS, "rho_min": RHO_MIN}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "\n", a.out)
    print(json.dumps({"outcome": outcome, "criteria": crit}, indent=1))
    return 0 if outcome == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
