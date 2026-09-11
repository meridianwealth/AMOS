#!/usr/bin/env python
"""fault_localisation_sim.py — design_sims class
================================================

THE QUESTION (Direction 1, research-gated per H52): does the shipped
ranking function ``adaptive_apex.health.diagnostics.rank_locations`` put
the true cause at the top of the look-here list more often than the
orderings the estate would otherwise use — and does it honestly add
NOTHING when the evidence is uninformative?

WHAT IS VALIDATED (measured wiring): the sim IMPORTS rank_locations — the
exact function the human package consumes. No copy, no reimplementation;
a defect in the shipped code fails the sim.

MEASURED INPUTS: none — this is a synthetic-world sim (grade D, own sim).
RESEARCH FRAME (grade A, shape only): spectrum-based fault localisation
ranks suspects by co-occurrence strength (Abreu et al. 2007, Ochiai);
active diagnosis orders next-tests by information gain per unit cost.
CONTRARY pressure explicitly named: ranking functions look good against
weak baselines — so the baselines here include the estate's REAL
alternatives (severity ordering, which is what the WIP queue does today),
and the uninformative world exists so the function can fail honestly.

WORLDS (CRN — one world per seed, every arm consumes the same world):
  * INFORMATIVE: 8 candidates, one true cause. True cause draws
    causal_prior ~ Beta(5,2) and evidence_quality ~ Beta(5,2); decoys draw
    Beta(2,5) each. Overlapping supports — the true cause is NOT always
    the argmax, or the sim would be a tautology. information_gain ~ U(0,1),
    time_to_test ~ U(0.5, 10), materiality uniform over M1-M3,
    reversible with p=0.8 — all independent of truth.
  * UNINFORMATIVE: identical EXCEPT prior and quality draw Beta(2,2) for
    every candidate, truth-independent — there is nothing to find.

ARMS (orderings of the same candidate set):
  RANKED    — the shipped rank_locations (no materiality floor: gating is
              unit-tested; this sim isolates the ordering)
  SEVERITY  — materiality descending, input order inside a band (what the
              severity queue does today; the attribution arm)
  RECENCY   — a truth-independent per-seed permutation (reading the
              newest-touched module first)
  RANDOM    — per-seed shuffle on arm-local fixed salt (never hash())

METRICS: top-1 share (true cause first), top-3 share, mean probes-to-find
(1-indexed position of the true cause).

DECISION RULE — PRE-REGISTERED BEFORE FIRST RUN (do not edit after
results):
  CONSTRAINT LEG (self-flattery guard): in the UNINFORMATIVE world,
    |RANKED top-1 − RANDOM top-1| <= 0.03. A ranker that finds signal in
    noise is curve-fit to its own worlds; FAIL => the ranking does not
    ship as ruled, the finding is recorded.
  DIRECTION LEG: in the INFORMATIVE world, RANKED top-1 strictly exceeds
    every baseline's top-1, and RANKED mean probes-to-find is strictly
    the lowest. PASS BOTH LEGS => H52's ranking is sim-validated and the
    measured top-1 share is the DoD figure.
  Directions and orderings carry; absolute shares are world-priors and
  are NOT transferable to the estate (standing honesty note).

PARAMETER GRADES: all world priors a priori, grade E, stated inline
above; nothing measured from the estate is consumed.

CRN: numpy default_rng(seed) builds the world; arm-local randomness (the
RANDOM shuffle) uses default_rng(seed * 1000003 + 17) — fixed stable
salt, never hash() (the remediation sim's D2 lesson).

Seeds: 200 per world, base 20260909. Reproduce on Hussain's machine
before any ruling ratifies.

CORRECTION RECORD (break-your-own-fix; append, never rewrite):
  D1 (pre-run review): first draft drew the true cause's prior from
     Beta(8,1) — near-certain argmax, making the direction leg a
     tautology. Damage: a vacuous PASS. Fixed to Beta(5,2) vs Beta(2,5)
     (substantial overlap) before results existed.
  D2 (pre-run review): first draft's SEVERITY arm broke ties randomly,
     making it stochastically equal to RANDOM inside bands and flattering
     RANKED's margin over "the estate's real alternative". Fixed to
     deterministic input order inside bands before results existed.
"""

from __future__ import annotations

import numpy as np

from adaptive_apex.health.diagnostics import CandidateLocation, rank_locations

N_CAND = 8
N_SEEDS = 200
BASE = 20260909
MATS = ("M1", "M2", "M3")


def make_world(seed: int, informative: bool):
    rng = np.random.default_rng(BASE + seed)
    true_ix = int(rng.integers(N_CAND))
    cands = []
    for i in range(N_CAND):
        if informative:
            a, b = (5, 2) if i == true_ix else (2, 5)
        else:
            a, b = 2, 2
        prior = float(rng.beta(a, b))
        quality = float(rng.beta(a, b))
        cands.append(CandidateLocation(
            location=f"loc{i}", causal_prior=prior,
            evidence_quality=quality,
            information_gain=float(rng.uniform(0, 1)),
            time_to_test=float(rng.uniform(0.5, 10)),
            reversible=bool(rng.uniform() < 0.8),
            risk=float(rng.uniform(0, 1)),
            materiality=MATS[int(rng.integers(3))],
            basis="sim world"))
    return cands, true_ix


def order_ranked(cands, seed):
    return rank_locations(cands)


def order_severity(cands, seed):
    # materiality descending; sorted() is stable, so input order holds
    # inside a band (deterministic, per correction D2)
    return sorted(cands, key=lambda c: MATS.index(c.materiality),
                  reverse=True)


def order_recency(cands, seed):
    rng = np.random.default_rng(BASE + seed + 500009)
    perm = rng.permutation(len(cands))
    return [cands[i] for i in perm]


def order_random(cands, seed):
    rng = np.random.default_rng(seed * 1000003 + 17)
    perm = rng.permutation(len(cands))
    return [cands[i] for i in perm]


ARMS = {"RANKED": order_ranked, "SEVERITY": order_severity,
        "RECENCY": order_recency, "RANDOM": order_random}


def run(informative: bool):
    stats = {arm: {"top1": 0, "top3": 0, "pos": []} for arm in ARMS}
    for seed in range(N_SEEDS):
        cands, true_ix = make_world(seed, informative)
        true_loc = f"loc{true_ix}"
        for arm, fn in ARMS.items():
            ordering = fn(list(cands), seed)
            pos = [c.location for c in ordering].index(true_loc) + 1
            stats[arm]["pos"].append(pos)
            stats[arm]["top1"] += pos == 1
            stats[arm]["top3"] += pos <= 3
    return {arm: {"top1": s["top1"] / N_SEEDS,
                  "top3": s["top3"] / N_SEEDS,
                  "mean_probes": float(np.mean(s["pos"]))}
            for arm, s in stats.items()}


def main():
    info = run(informative=True)
    noise = run(informative=False)
    print(f"fault_localisation_sim — seeds 0..{N_SEEDS-1} base {BASE}, "
          f"{N_CAND} candidates, CRN")
    print("\nINFORMATIVE world:")
    print(f"{'arm':10s} {'top1':>6s} {'top3':>6s} {'probes':>7s}")
    for arm, s in info.items():
        print(f"{arm:10s} {s['top1']:6.3f} {s['top3']:6.3f} "
              f"{s['mean_probes']:7.2f}")
    print("\nUNINFORMATIVE world:")
    for arm, s in noise.items():
        print(f"{arm:10s} {s['top1']:6.3f} {s['top3']:6.3f} "
              f"{s['mean_probes']:7.2f}")
    gap = abs(noise["RANKED"]["top1"] - noise["RANDOM"]["top1"])
    c_leg = gap <= 0.03
    d_leg = (all(info["RANKED"]["top1"] > info[a]["top1"]
                 for a in ARMS if a != "RANKED")
             and all(info["RANKED"]["mean_probes"] < info[a]["mean_probes"]
                     for a in ARMS if a != "RANKED"))
    print(f"\nCONSTRAINT leg (|noise gap| {gap:.3f} <= 0.03): "
          f"{'PASS' if c_leg else 'FAIL'}")
    print(f"DIRECTION leg (RANKED beats every arm on top1 AND probes): "
          f"{'PASS' if d_leg else 'FAIL'}")
    return info, noise, c_leg, d_leg


if __name__ == "__main__":
    main()
