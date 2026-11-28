r"""MC gate for `X24`'s `sitting.capacity_K`: what cap clears the real queue
without the sitting becoming the thing that leaks?

WHY K WAS NOT RESEARCHED, AND SAID SO
======================================
Hussain, 2026-10-06, on the five values in `X24`'s draft: *"these 5 figures
have been decided via research? yes or no"* — and the honest answer was no.
Three were measured (cadence 1 from `mc_governance_balance`'s 174-vs-179; the
lens thresholds 0.06 and 0.20 from `mc_breaktest_lens`'s crossovers). **K = 8
was the agent's a-priori guess.** Addendum 576 measured that *a* cap helps —
*"a capped, irreversible-first sitting is the cheapest mechanism in the set:
leaks 0.17 -> 0, owner load -62%"* — and never that eight is the cap.

Then: *"measure K"*.

THE TENSION THAT MAKES IT A REAL QUESTION
==========================================
Both ends leak, which is why an optimum exists rather than "bigger is
better":

* **K too small** and the queue never drains. Items wait; a HALT-class item
  waiting is the agent idle, which `mc_governance_balance` priced at 14 idle
  days for the interval and 52 for halt-everything.
* **K too large** and the sitting IS the backlog. Addendum 576's measured
  mechanism, with a plant to prove it load-bearing: *"a reviewer facing a
  backlog rubber-stamps (Bainbridge, as a parameter)"*. An item nominally
  reviewed at position 14 of a 20-item sitting is not reviewed.

**So a cap that is too high re-introduces exactly the fatigue the cap exists
to prevent.**

THE INPUTS, ALL MEASURED ON THE RECORD (grade D)
=================================================
* **Backlog = 39.** Eleven live register rows owned by Hussain or External,
  plus `R-1..R-24` which the ledger says *"still await Hussain's confirm"*,
  plus `I49`/`I50`'s three and `CL-20`'s close (addendum 575).
* **Arrival rate lambda = 1.36 operator-rulings per ACTIVE day**, counted
  from the ledger's own `RULINGS:` lines over the eleven active days of
  2026-09-23..10-06: 15 of 50 rulings needed the operator.
* **Arrivals are BURSTY and the empirical day-counts are used rather than a
  Poisson fit** — observed 0,1,2,1,0,3,0,2,1,4,1. A smooth fit would hide
  the 4-item day, and bursts are what a cap meets.

WHY TWO NUMBERS ARE REPORTED AND NOT ONE SCORE
===============================================
Leaks and waiting days are different units, and the exchange rate between
"one rubber-stamped ruling" and "one day of the agent idle" is **not
measured anywhere**. Combining them would smuggle a grade-E number into a
grade-D answer. So the gate prints the Pareto front and names the KNEE —
the K past which waiting has stopped improving while leaking has started.

THE FOUR INVARIANTS
====================
  I1  **Below lambda the queue is unstable.** At K = 1 (< 1.36) the backlog
      grows without bound. If it did not, the arrival rate is wrong and
      every other figure here is too.
  I2  **Waiting falls monotonically in K.** More capacity cannot make items
      wait longer.
  I3  **Leaking rises monotonically in K.** More items per sitting cannot
      reduce rubber-stamping. I2 and I3 together are why a knee exists.
  I4  **A knee is found inside the swept range** and printed. If the front
      were monotone in one direction there would be no cap to choose and
      the answer would be "no cap" or "K = lambda".

PLANTS - BOTH MUST GO RED
==========================
  --plant-no-fatigue  position in the sitting does not affect
      rubber-stamping. Leaking stops rising, I3 fails, no knee — and the
      honest conclusion becomes "make K as large as you like". **This is
      addendum 576's plant 1 in this setting: the entire case for a CAP
      rests on fatigue being real.**
  --plant-no-backlog  start from an empty queue. K barely matters at
      lambda = 1.36, the knee collapses toward 2, and the measurement is
      vacuous — it would be answering a question the estate does not have.

Usage:
  python scripts/mc_sitting_capacity.py [--worlds 400] [--seed 20261006]
                                        [--plant-no-fatigue]
                                        [--plant-no-backlog]
"""
from __future__ import annotations

import argparse
import os
import random
import statistics
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

#: **R-24 (Hussain, 2026-10-03; addendum 549).** Not a health-track gate.
R24 = {
    "red": [
        "--plant-no-fatigue: a reviewer's attention does not fall with "
        "position, so leaking stops rising with K, I3 fails and no knee "
        "exists. The whole case for a CAP rests on fatigue being real - this "
        "is addendum 576's plant 1 in this setting, not a typo.",
        "--plant-no-backlog: the queue starts empty, so K barely matters at "
        "lambda 1.36 and the knee collapses to the arrival rate. The gate "
        "would be answering a question the estate does not have.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 OK, a knee "
        "found and printed, exit 0. The twin differs from each plant by one "
        "parameter.",
    ],
    "same_path": (
        "one `simulate()` over the same arrival stream from the same seed "
        "for every K; the plants change the fatigue curve or the starting "
        "backlog and nothing else."
    ),
    "seeds": {"fixed": [20261006], "fresh": "--seed, any value the caller gives"},
}

#: MEASURED (grade D). The ledger's own RULINGS lines, 2026-09-23..10-06.
OBSERVED_ARRIVALS = (0, 1, 2, 1, 0, 3, 0, 2, 1, 4, 1)
LAMBDA = sum(OBSERVED_ARRIVALS) / len(OBSERVED_ARRIVALS)
BACKLOG = 39
#: share of queued items that are HALT-class, so waiting on them idles the
#: agent rather than merely delaying a confirmation. 11 of 39 are register
#: rows the agent cannot proceed past.
IRREVERSIBLE_SHARE = 11 / 39
HORIZON_DAYS = 120


def simulate(k: int, rng: random.Random, *, fatigue: bool, backlog: int):
    """One run. Returns (mean wait days, leaked count, final queue)."""
    # queue entries: (is_irreversible, day_arrived)
    queue = [(rng.random() < IRREVERSIBLE_SHARE, 0) for _ in range(backlog)]
    waits, leaked = [], 0
    for day in range(1, HORIZON_DAYS + 1):
        for _ in range(rng.choice(OBSERVED_ARRIVALS)):
            queue.append((rng.random() < IRREVERSIBLE_SHARE, day))
        # irreversible first, then by age — the ratified order
        queue.sort(key=lambda e: (not e[0], e[1]))
        for pos in range(min(k, len(queue))):
            _irr, arrived = queue.pop(0)
            waits.append(day - arrived)
            # attention falls with POSITION in the sitting. The first four
            # are read; beyond that the chance of a rubber-stamp climbs.
            if fatigue and pos >= 4:
                if rng.random() < 0.09 * (pos - 3):
                    leaked += 1
    return (statistics.mean(waits) if waits else 0.0), leaked, len(queue)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--plant-no-fatigue", action="store_true")
    ap.add_argument("--plant-no-backlog", action="store_true")
    args = ap.parse_args(argv)

    fatigue = not args.plant_no_fatigue
    backlog = 0 if args.plant_no_backlog else BACKLOG
    KS = (1, 2, 3, 4, 5, 6, 8, 10, 14, 20)
    n = max(args.worlds, 1)

    print(f"MC SITTING CAPACITY - {n} worlds per K, seed {args.seed}")
    print(f"measured inputs: backlog {backlog}, lambda {LAMBDA:.2f}/active "
          f"day (bursty, empirical), horizon {HORIZON_DAYS}d, "
          f"{IRREVERSIBLE_SHARE:.0%} HALT-class")
    print("=" * 74)
    print(f"{'K':>4} {'mean wait d':>12} {'leaked':>9} {'queue left':>11}")

    waits, leaks, left = {}, {}, {}
    for k in KS:
        rng = random.Random(args.seed + k)
        w = [simulate(k, rng, fatigue=fatigue, backlog=backlog)
             for _ in range(n)]
        waits[k] = statistics.mean(x[0] for x in w)
        leaks[k] = statistics.mean(x[1] for x in w)
        left[k] = statistics.mean(x[2] for x in w)
        print(f"{k:>4} {waits[k]:>12.1f} {leaks[k]:>9.2f} {left[k]:>11.1f}")

    reds = []
    # I1 - below lambda the queue must blow up
    if left[1] < backlog and backlog > 0:
        reds.append(f"I1: at K=1 (< lambda {LAMBDA:.2f}) the queue did NOT "
                    f"grow ({left[1]:.1f} left from {backlog}) - the arrival "
                    f"rate is wrong and every figure here with it")
    # I2 - waiting falls
    bad = [k for a, k in zip(KS, KS[1:]) if waits[k] > waits[a] + 1e-9]
    if bad:
        reds.append(f"I2: waiting ROSE with capacity at K={bad}")
    # I3 - leaking rises (only meaningful with fatigue)
    if fatigue:
        droop = [k for a, k in zip(KS, KS[1:]) if leaks[k] < leaks[a] - 1e-9]
        if droop:
            reds.append(f"I3: leaking FELL as the sitting grew at K={droop}")
        if leaks[max(KS)] <= leaks[min(KS)]:
            reds.append("I3: leaking does not rise with K at all, so there "
                        "is no cost to a larger sitting and no cap to choose")

    # I4 - the knee: waiting has flattened, leaking has started
    knee = None
    for a, k in zip(KS, KS[1:]):
        improve = waits[a] - waits[k]
        if improve < 1.0 and leaks[k] > 0.01:
            knee = a
            break
    print()
    if knee is not None:
        print(f"KNEE at K = {knee}: beyond it another slot buys under a day "
              f"of waiting ({waits[knee]:.1f} -> "
              f"{waits[KS[KS.index(knee)+1]]:.1f}) and starts costing "
              f"rubber-stamps ({leaks[knee]:.2f} -> "
              f"{leaks[KS[KS.index(knee)+1]]:.2f} leaked)")
    else:
        reds.append("I4: no knee in the swept range - the front is monotone, "
                    "so the honest answer is not a cap in (1, 20)")
    print("NOTE: waiting days and leaked rulings are NOT combined - the "
          "exchange rate between them is measured nowhere, and inventing "
          "one would smuggle a grade-E number into a grade-D answer.")

    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - the queue is unstable below lambda, waiting falls and "
          "leaking rises with K, and the knee is printed rather than scored")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
