r"""R-CL881-1 step 4: does the lens receipt read the TRUE verdict under A (self-report) and J (artefact read, later finds only)?

The gate pre-registered in `research/R-CL881-1-breaktest-lens-record-four-steps.md`, section
"4. Step 4 — pre-registration". It prints to stdout only; each replication's store is a
temporary file inside a temporary directory the gate removes.

    py -3.14 scripts/mc_r_cl881_1_lens_record.py [--seed N] [--reps 400]

With no --seed it runs the three fixed seeds; --seed N adds the fresh seed (N must not be a
fixed one). Exit 0 when the plants behave (each RED fails, the GREEN twin passes), 1 otherwise.
The criteria V1-V3 for J are PRINTED per world and seed; they are the finding, not the exit code.

THE SHIPPED PATH: every reading is `adaptive_apex.health.lens_record.reading_for` over a store
written row by row, which reads through `adaptive_apex.research.breaktest_record.rates`.
Nothing here re-implements a rate.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import shutil
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from adaptive_apex.health.lens_record import reading_for  # noqa: E402
from adaptive_apex.research import breaktest_record as BR  # noqa: E402

R24 = {
    "red": [
        "A fails V3 in every world with m = 0.30 and lambda = 0.3 (in-test catches swamp the later finds)",
        "A fails V1 in every world with s = 0.25 (self-report reads below 6%)",
    ],
    "green": [
        "J in the world s = 0.10, a = 1.0, lambda = 1.0, m = 0.05, N = 200 meets V1, V2 and V3 on every seed",
    ],
    "same_path": "one draw set per build feeds A and J (common random numbers); both read by reading_for",
    "seeds": {"fixed": [881, 1881, 20261202], "fresh": "--seed N, not a fixed seed"},
}

LIMITS = (0.06, 0.20)            # the ratified thresholds, config/delegation_interval.yaml
Q_SELF = 0.877                   # derived from data: Salgado, (0.968 - 0.74) / (1 - 0.74)
IN_TEST_MEAN = 13 / 3            # derived from data: M1, 13 catches over 3 tests
S_GRID = (0.02, 0.10, 0.25)
A_GRID = (1.0, 0.95)
LAM_GRID = (0.3, 1.0)
M_GRID = (0.05, 0.30)
N_GRID = (60, 200)
V1_MIN, V2_MIN, V3_MAX = 0.90, 0.90, 0.05
OUTSIDE = "an item outside the prescription"


def build_rows(rng, n_builds, s, a, lam, m):
    """(A's rows, J's rows) for one replication, from one set of draws."""
    types = BR.CLAIM_TYPES
    rows_a, rows_j = [], []
    seq = 0
    for b in range(n_builds):
        tid = f"T{b}"
        ctype = types[rng.integers(len(types))]
        items = BR.prescribed_items(ctype)
        performed = rng.random(len(items)) >= s
        self_rep = performed | (rng.random(len(items)) < Q_SELF)
        art = performed & (rng.random(len(items)) < a)
        n_in = rng.poisson(IN_TEST_MEAN)
        n_later = rng.poisson(lam)
        did = [it for it, p in zip(items, performed) if p] or list(items)
        in_c = [did[rng.integers(len(did))] for _ in range(n_in)]
        later_c = [OUTSIDE if rng.random() < m else items[rng.integers(len(items))] for _ in range(n_later)]
        seq += 1
        pres = {"kind": BR.PRESCRIBED, "test_id": tid, "claim": f"build {b} survives its break test, specifically",
                "claim_type": ctype, "items": list(items), "seq": seq}
        rows_a.append(pres); rows_j.append(pres)
        seq += 1
        rows_a.append({"kind": BR.PERFORMED, "test_id": tid, "seq": seq,
                       "items": [it for it, f in zip(items, self_rep) if f]})
        rows_j.append({"kind": BR.PERFORMED, "test_id": tid, "seq": seq,
                       "items": [it for it, f in zip(items, art) if f]})
        for c in in_c:
            seq += 1
            rows_a.append({"kind": BR.CAUGHT, "test_id": tid, "seq": seq, "caught_by": c})
            rows_j.append({"kind": BR.CAUGHT, "test_id": tid, "seq": seq, "caught_by": c, "found": "in_test"})
        for c in later_c:
            seq += 1
            rows_a.append({"kind": BR.CAUGHT, "test_id": tid, "seq": seq, "caught_by": c})
            rows_j.append({"kind": BR.CAUGHT, "test_id": tid, "seq": seq, "caught_by": c, "found": "later"})
    return rows_a, rows_j


def read(rows, tmp):
    path = os.path.join(tmp, "break_tests.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    _outcome, _note, detail = reading_for(tmp, store=path, limits=LIMITS)
    if "fixed list is better" in detail:
        skim = "fixed better"
    elif "skim UNMEASURED" in detail:
        skim = "UNMEASURED"
    else:
        skim = "inside"
    if "lens is worse than the fixed list" in detail.split("||")[0]:
        mis = "worse"
    elif "misclassification UNMEASURED" in detail:
        mis = "UNMEASURED"
    else:
        mis = "inside"
    return skim, mis


def world_scores(seed, s, a, lam, m, n, reps, tmp):
    rng = np.random.default_rng([seed, int(s * 100), int(a * 100), int(lam * 10), int(m * 100), n])
    t_skim = "fixed better" if s < LIMITS[0] else "inside"
    t_mis = "worse" if m > LIMITS[1] else "inside"
    out = {}
    tallies = {p: {"v1": 0, "v2m": 0, "v2": 0, "v3": 0} for p in ("A", "J")}
    for _ in range(reps):
        ra, rj = build_rows(rng, n, s, a, lam, m)
        for p, rows in (("A", ra), ("J", rj)):
            skim, mis = read(rows, tmp)
            t = tallies[p]
            t["v1"] += skim == t_skim
            if mis != "UNMEASURED":
                t["v2m"] += 1
                t["v2"] += mis == t_mis
            t["v3"] += (m > LIMITS[1]) and mis == "inside"
    for p, t in tallies.items():
        v1 = t["v1"] / reps
        v2 = t["v2"] / t["v2m"] if t["v2m"] else None
        v3 = t["v3"] / reps
        out[p] = {"v1": v1, "v2": v2, "v2_measured": t["v2m"] / reps, "v3": v3,
                  "V1": v1 >= V1_MIN, "V2": v2 is None or v2 >= V2_MIN,
                  "V3": m <= LIMITS[1] or v3 <= V3_MAX}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--reps", type=int, default=400)
    a_ = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a_.seed is not None:
        if a_.seed in seeds:
            print(f"--seed {a_.seed} is a fixed seed; a fresh seed must differ")
            return 2
        seeds.append(a_.seed)
    tmp = tempfile.mkdtemp(prefix="mc_cl881_")
    red1 = red2 = green = True
    j_fail_v3, j_v1_short = [], []
    try:
        for seed in seeds:
            print(f"=== seed {seed} ===")
            for s, a, lam, m, n in itertools.product(S_GRID, A_GRID, LAM_GRID, M_GRID, N_GRID):
                r = world_scores(seed, s, a, lam, m, n, a_.reps, tmp)
                A, J = r["A"], r["J"]
                fmt = lambda x: "  -  " if x is None else f"{x:5.3f}"
                print(f"s={s:.2f} a={a:.2f} lam={lam:.1f} m={m:.2f} N={n:3d} | "
                      f"A v1 {fmt(A['v1'])} v2 {fmt(A['v2'])} v3 {fmt(A['v3'])} [{'ok' if A['V1'] else 'V1x'} {'ok' if A['V2'] else 'V2x'} {'ok' if A['V3'] else 'V3x'}] | "
                      f"J v1 {fmt(J['v1'])} v2 {fmt(J['v2'])} (meas {J['v2_measured']:.2f}) v3 {fmt(J['v3'])} [{'ok' if J['V1'] else 'V1x'} {'ok' if J['V2'] else 'V2x'} {'ok' if J['V3'] else 'V3x'}]")
                if m == 0.30 and lam == 0.3 and A["V3"]:
                    red1 = False
                if s == 0.25 and A["V1"]:
                    red2 = False
                if (s, a, lam, m, n) == (0.10, 1.0, 1.0, 0.05, 200) and not (J["V1"] and J["V2"] and J["V3"]):
                    green = False
                if not J["V3"]:
                    j_fail_v3.append((seed, s, a, lam, m, n))
                if A["V1"] and not J["V1"]:
                    j_v1_short.append((seed, s, a, lam, m, n))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nPLANTS: RED A fails V3 (m=0.30, lam=0.3):", "behaves" if red1 else "DOES NOT")
    print("PLANTS: RED A fails V1 (s=0.25):", "behaves" if red2 else "DOES NOT")
    print("PLANTS: GREEN J twin meets V1-V3:", "behaves" if green else "DOES NOT")
    print(f"J fails V3 in {len(j_fail_v3)} world-seeds: {j_fail_v3[:8]}")
    print(f"J fails V1 where A meets it in {len(j_v1_short)} world-seeds: {j_v1_short[:8]}")
    rule = not j_fail_v3 and not j_v1_short
    print("DECISION RULE:", "J stays the recommendation" if rule else
          "J does not meet the rule; see the pre-registration's fallback")
    return 0 if (red1 and red2 and green) else 1


if __name__ == "__main__":
    sys.exit(main())
