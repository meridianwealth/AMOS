r"""How much evidence before the tier split (R-CL-14) may move? — the floor, simulated.

    py -3.14 scripts/mc_tier_floor.py [--reps 4000] [--seed 20261013]

THE QUESTION (Hussain, 2026-10-13, in session): *"i think the number 30 is
too high. can we research and break test"* — the floor of 30 per tier before
`tier_budget.re_rule` may move the 50/35/15 split.

WHAT IS SIMULATED. Three tiers with true survival rates per attempt; each
phase spends a fixed number of attempts split by the CURRENT shares; each
attempt survives with its tier's rate (binomial). At each phase end the rule
under test re-rules the split exactly as `adaptive_apex/research/tier_budget.py`
does (share = w * prior + (1 - w) * normalised rate, w = 0.5, the build's
a-priori weight), or refuses and holds the split. Over a fixed horizon the
estate's objective is SURVIVING STRATEGIES; a rule is judged by the survivors
it produces against never re-ruling, and by how often its first move goes the
WRONG way (budget toward a truly worse tier).

THE MEASURED INPUTS (derived from data, 2026-10-13):
  * survival per attempt: 11 creation FINAL PASSes in 5,030 tiered attempts
    (known_known 5 / 2,011; known_unknown 6 / 3,019) — 0.22%, from the
    creation loop's progress ledger;
  * survivors per phase: 23 passes over 2026-08-28..2026-10-02 in the pass
    ledger, ~0.5 a day; the hunt's phase is a calendar QUARTER (its own
    `phase 2026-Q4` tag), so ~45 survivors a phase at that pace, i.e. about
    20,000 attempts a phase at 0.22%. A run at a quarter of that pace is
    reported beside it, because the pace has been ZERO since 2026-10-02.

WORLDS: the unknown-unknown tier's true rate is a multiple of the others' —
0 (it finds nothing), 0.5, 1 (equal), 2 and 4 (it is the better route) — and
one world where known_known is 1.5x the rest.

RULES: never re-rule; the code's rule with a floor of F SURVIVORS per tier
(F = 1, 3, 5, 10, 20, 30); the code's rule with its CURRENT floor of 30
ATTEMPTS per tier (`creation_feedback.tier_counts` counts attempts as
"spawned"); and a floor-free Bayesian rule, each tier's rate shrunk to the
pooled rate by a Beta prior worth one phase's expected survivors per tier.

Seeded; no clock; writes one JSON record per (seed, reps) under `artifacts/`
and refuses to overwrite one (the folder is append-only).
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np

PRIOR = np.array([0.50, 0.35, 0.15])
TIERS = ("known_known", "known_unknown", "unknown_unknown")
W = 0.5
BASE_RATE = 11 / 5030
HORIZON = 8                      # phases (quarters): two years


def rerule(n, k, rule, base):
    """The split a rule returns from cumulative attempts n and survivors k
    (arrays over tiers), or None to hold. `form` is "add" — the build's
    w * prior + (1 - w) * rate / sum(rate), whose implicit baseline is an EQUAL
    split — or "mul", w * prior + (1 - w) * prior * rate / sum(prior * rate),
    which holds the prior exactly when the rates are equal."""
    kind, f, form = rule
    if kind == "never":
        return None
    if kind == "survivors" and (k < f).any():
        return None
    if kind == "attempts" and (n < f).any():
        return None
    if kind == "bayes":
        a = f * base / max(base, 1e-12)          # prior worth f survivors at the pooled rate
        pooled = k.sum() / max(n.sum(), 1)
        rate = (k + a) / (n + a / max(pooled, 1e-12)) if pooled > 0 else np.zeros(3)
    else:
        rate = np.where(n > 0, k / np.maximum(n, 1), 0.0)
    if rate.sum() <= 0:
        return None
    if form == "mul":
        target = PRIOR * rate
        return W * PRIOR + (1 - W) * target / target.sum()
    return W * PRIOR + (1 - W) * rate / rate.sum()


def run_world(rates, attempts, rule, reps, rng):
    survivors = np.zeros(reps)
    first_wrong = 0
    first_moves = 0
    first_phase = []
    better = int(np.argmax(rates)) if np.ptp(rates) > 0 else None
    for r in range(reps):
        share = PRIOR.copy()
        n = np.zeros(3)
        k = np.zeros(3)
        moved = False
        for ph in range(HORIZON):
            a = rng.multinomial(attempts, share)
            s = rng.binomial(a, rates)
            n += a
            k += s
            survivors[r] += s.sum()
            new = rerule(n, k, rule, BASE_RATE)
            if new is not None:
                if not moved and better is not None:
                    first_moves += 1
                    first_phase.append(ph + 1)
                    if new[better] < share[better] - 1e-9 or new[better] < PRIOR[better] - 1e-9:
                        first_wrong += 1
                moved = True
                share = new
    return {"survivors_mean": float(survivors.mean()),
            "first_move_wrong": (first_wrong / first_moves) if first_moves else None,
            "moved_share_of_runs": first_moves / reps if better is not None else None,
            "first_move_phase_median": float(np.median(first_phase)) if first_phase else None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261013)
    args = ap.parse_args(argv)
    rng = np.random.default_rng(args.seed)
    worlds = {f"uu_x{m}": np.array([1.0, 1.0, m]) * BASE_RATE for m in (0.0, 0.5, 1.0, 2.0, 4.0)}
    worlds["kk_x1.5"] = np.array([1.5, 1.0, 1.0]) * BASE_RATE
    rules = [("never", 0, "add")]
    for form in ("add", "mul"):
        rules += [("survivors", f, form) for f in (1, 3, 5, 10, 20, 30)] + \
                 [("attempts", 30, form), ("bayes", 1, form)]
    paces = {"measured_pace": 20000, "quarter_pace": 5000}
    out = {"inputs": {"base_rate": BASE_RATE, "horizon_phases": HORIZON, "w": W,
                      "prior": PRIOR.tolist(), "reps": args.reps, "seed": args.seed,
                      "paces_attempts_per_phase": paces},
           "results": {}}
    for pname, att in paces.items():
        for wname, rates in worlds.items():
            for rule in rules:
                key = f"{pname}|{wname}|{rule[2]}|{rule[0]}:{rule[1]}"
                out["results"][key] = run_world(rates, att, rule, args.reps, rng)
                res = out["results"][key]
                print(f"{key:42s} surv {res['survivors_mean']:7.1f}  wrong1st "
                      f"{res['first_move_wrong'] if res['first_move_wrong'] is None else round(res['first_move_wrong'], 3)}"
                      f"  moved {res['moved_share_of_runs']}  phase {res['first_move_phase_median']}")
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "artifacts",
                        f"mc_tier_floor_seed{args.seed}_reps{args.reps}.json")
    if os.path.exists(path):
        # artifacts/ is append-only (CL-205, CL-232): a re-run never rewrites a record
        raise SystemExit(f"refused: {os.path.normpath(path)} exists; change --seed or --reps")
    with open(path, "x", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print("wrote", os.path.normpath(path))


if __name__ == "__main__":
    main()
