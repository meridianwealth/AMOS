"""MC V-gate for the stage-3 ELIGIBILITY rule (build order line 10, item 14
S3). Seed 20260916.

QUESTION. When a loop's own store does not grow overnight, the naive rule
("empty while the loop ran = finding") files on every event-gated store
(bg_passes grows on a pass, not on a run). The shipped rule
(`loop_stages.expected_to_fill`) asks the store's OWN history first: it
files only where the store filled in at least FILL_SHARE of the prior
intervals in which the loop ran, and says nothing below MIN_INTERVALS.
Does the shipped rule keep false findings on healthy event-gated stores
low WITHOUT going blind to a store that genuinely stalls?

WORLDS. A store's nightly growth is Poisson(lambda) rows per run night,
lambda in LAMBDAS (per-night rates spanning "grows on every run" to
"grows on a rare event"); the loop runs every night with probability
P_RUN. NIGHTS nights per path, N_PATHS paths per lambda, common seed.
  healthy  — lambda constant: every finding is FALSE.
  stalled  — lambda drops to 0 at night STALL_AT: a finding on or after
             STALL_AT + 1 is TRUE; the detection delay is measured.

RULES. naive: file on any run-night with zero growth. shipped: file on a
run-night with zero growth only when expected_to_fill(history) is True.
shipped_run (ADDED AFTER THE FIRST RUN, 2026-09-18, dated here): file
only when the run of consecutive quiet run-nights has chance under
QUIET_BOUND given the store's measured fill share — `quiet_run_files`.
The first run passed the gate as written and showed a 31% false rate at
lambda=1 (a store growing about once a night), which the gate did not
constrain. The gate criteria below are UNCHANGED; the second rule is
graded on the same criteria and additionally must not be worse than the
first on any lambda's false rate. The rule the module SHIPS is the one
the loop_stages grader calls; this script names which.

THE GATE, PRE-REGISTERED (before the first run):
  GREEN iff (a) shipped's false-finding rate on healthy stores with
  lambda <= 0.2 (event-gated) is under 5% of run-nights, AND (b) on
  stores with lambda >= 2 that stall, shipped files within 3 run-nights
  of the stall in at least 90% of paths, AND (c) naive's false rate on
  the event-gated stores is HIGHER than shipped's (else the shipped rule
  buys nothing and should not exist).
Exit 1 on RED.
"""
from __future__ import annotations

import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


#: R-24 (addendum 549): the two directions this gate tests, machine-readable.
R24 = {
    "red": ["stalled worlds (lambda drops to 0 at STALL_AT): shipped must file within 3 run-nights in >= 90% of paths"],
    "green": ["healthy worlds (lambda constant): shipped's false-finding rate on healthy stores under the bar"],
    "same_path": "the loop-stage filling rule over the same event-gated store, stalled vs healthy",
    "seeds": {"fixed": [20260916], "fresh": "SEED override, recorded in the ratchet when run"},
}


from adaptive_apex.health.loop_stages import (   # noqa: E402

    expected_to_fill, quiet_run_files)

SEED = 20260916
N_PATHS = 300
NIGHTS = 40
STALL_AT = 20
P_RUN = 0.9
LAMBDAS = (0.05, 0.2, 0.5, 1.0, 2.0, 5.0)
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def poisson(rng: random.Random, lam: float) -> int:
    # Knuth; fine for these rates
    L, k, p = pow(2.718281828459045, -lam), 0, 1.0
    while True:
        k += 1
        p *= rng.random()
        if p <= L:
            return k - 1


def simulate(lam: float, stall: bool, seed: int) -> dict:
    rng = random.Random(seed)
    history = []              # filled? per run-night
    naive_false = naive_true = 0
    ship_false = ship_true = 0
    run_false = run_true = 0
    run_nights = 0
    first_true_ship = first_true_run = None
    stall_run_index = None
    quiet = 0
    for night in range(NIGHTS):
        if rng.random() > P_RUN:
            continue
        run_nights += 1
        rate = 0.0 if (stall and night >= STALL_AT) else lam
        if stall and night >= STALL_AT and stall_run_index is None:
            stall_run_index = run_nights
        grew = poisson(rng, rate) > 0
        is_true = stall and night >= STALL_AT
        quiet = 0 if grew else quiet + 1
        if not grew:
            if is_true:
                naive_true += 1
            else:
                naive_false += 1
            if expected_to_fill(history) is True:
                if is_true:
                    ship_true += 1
                    if first_true_ship is None:
                        first_true_ship = run_nights
                else:
                    ship_false += 1
            if quiet_run_files(history, quiet) is True:
                if is_true:
                    run_true += 1
                    if first_true_run is None:
                        first_true_run = run_nights
                else:
                    run_false += 1
        history.append(grew)
    delay = (first_true_ship - stall_run_index) if (first_true_ship and stall_run_index) else None
    delay_run = (first_true_run - stall_run_index) if (first_true_run and stall_run_index) else None
    return {"run_nights": run_nights, "naive_false": naive_false, "ship_false": ship_false,
            "run_false": run_false, "naive_true": naive_true, "ship_true": ship_true,
            "run_true": run_true, "delay": delay, "delay_run": delay_run}


def main() -> int:
    print(f"MC LOOP-STAGES seed {SEED} N={N_PATHS} nights={NIGHTS} stall_at={STALL_AT} p_run={P_RUN}")
    results = {}
    red = []
    for lam in LAMBDAS:
        for stall in (False, True):
            runs = [simulate(lam, stall, SEED + i) for i in range(N_PATHS)]
            rn = sum(r["run_nights"] for r in runs)
            # healthy stretch only counts for the false rate in stalled worlds
            healthy_nights = rn if not stall else sum(
                min(r["run_nights"], STALL_AT * 1) for r in runs)  # approx: pre-stall run-nights
            nf = sum(r["naive_false"] for r in runs) / max(healthy_nights, 1)
            sf = sum(r["ship_false"] for r in runs) / max(healthy_nights, 1)
            rf = sum(r["run_false"] for r in runs) / max(healthy_nights, 1)
            det3 = (sum(1 for r in runs if r["delay"] is not None and r["delay"] <= 3) / N_PATHS
                    if stall else None)
            det3r = (sum(1 for r in runs if r["delay_run"] is not None and r["delay_run"] <= 3) / N_PATHS
                     if stall else None)
            key = f"lam={lam}:{'stall' if stall else 'healthy'}"
            results[key] = {"naive_false_rate": round(nf, 4), "ship_false_rate": round(sf, 4),
                            "run_false_rate": round(rf, 4),
                            "detect_within_3": det3, "detect_within_3_run": det3r}
            print(f"  {key:22s} false/run-night naive={nf:.3f} first={sf:.3f} run={rf:.3f}"
                  + (f"  stall within 3: first {det3:.0%} run {det3r:.0%}" if stall else ""))
            if not stall and lam <= 0.2:
                if rf >= 0.05:
                    red.append(f"{key}: run-rule false rate {rf:.3f} >= 5%")
                if not nf > rf:
                    red.append(f"{key}: naive {nf:.3f} not above run-rule {rf:.3f} — the rule buys nothing")
            if not stall and rf > sf + 1e-9:
                red.append(f"{key}: run-rule false {rf:.3f} worse than the first rule {sf:.3f}")
            if stall and lam >= 2.0 and (det3r or 0) < 0.9:
                red.append(f"{key}: run-rule detection within 3 run-nights {det3r:.0%} < 90%")
    out = os.path.join(REPO, "data", "health", "mc_loop_stages.json")
    try:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({"seed": SEED, "results": results, "red": red}, fh, indent=1, sort_keys=True)
    except OSError:
        pass
    if red:
        print("MC LOOP-STAGES RED")
        for r in red:
            print("  -", r)
        return 1
    print("MC LOOP-STAGES GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
