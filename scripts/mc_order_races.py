r"""MC gate for the order-race harness: every ordering, then thousands of timings.

    python scripts/mc_order_races.py                      # exhaustive to length 5 + 3000 sampled worlds
    python scripts/mc_order_races.py --max-len 6 --worlds 8000 --seed 20260930
    python scripts/mc_order_races.py --plant-forget-ambiguity
    python scripts/mc_order_races.py --plant-count-reconciler
    python scripts/mc_order_races.py --plant-no-lifecycle-gate
    python scripts/mc_order_races.py --artifact artifacts/mc_order_races.json

WHAT IT MEASURES, AND WHAT IT DOES NOT
======================================
It measures how often the bot ends up with a WRONG PICTURE of what it owns
after a sequence of venue events, not how much money that costs. The picture
is judged after the schedule SETTLES (poll, reconcile, poll), against the
scripted venue's own truth. Outcomes are the research's failure classes:

  DOUBLE_SEND       the venue accepted an order on top of exposure already
                    committed (a held position or another live order)
                    [CL-116, 2026-10-07: this read "the venue accepted two
                    orders for one position", and once F1 was fixed a
                    re-entry after an UNFILLED cancel read as one — 79
                    exhaustive schedules, none above one order's quantity]
  DIVERGED          local position != venue position after settling
  STUCK             the lifecycle waits on an order the venue ended unfilled
  REWOUND           the book read FILLED, then read non-terminal for the same order
  RECONCILER_BLIND  a divergence the wired reconciler called clean
  BLOCKED_FOREVER   settled, and the bot still cannot act (fail-closed, stuck)
  REFUSED           ReconciliationImpossibleError — a deliberate refusal
  CRASHED           any other exception — a state machine broken by an event
  CLEAN

THREE MODES, ONE ALPHABET
=========================
  scenarios   the research's named race shapes as schedules
              (`order_race_harness.SCENARIOS`) — directed, twelve of them,
              each reproducible by name
  exhaustive  every schedule of length 1..max_len over the nine events (the
              first is TICK or LOST_SUBMIT). Complete: a race that needs at
              most max_len events is either found or provably absent.
  sampled     seeded schedules of length 6..16, for the orderings too long
              to enumerate. A count, not a proof.

THE VERDICT
===========
RED if any non-CLEAN outcome other than REFUSED appears on the LIVE code
(REFUSED is the bot doing the right thing). The gate prints the FIRST
schedule that reaches each outcome, verbatim, so a RED is reproducible with
`run_schedule` and never argued from a count.

PLANTS — each must go RED
=========================
  --plant-forget-ambiguity   the ambiguity latch is forgotten after a lost
                             submit — DOUBLE_SEND must appear
  --plant-count-reconciler   the count-only reconciler is wired —
                             RECONCILER_BLIND must appear
  --plant-no-lifecycle-gate  the one-position lifecycle discipline is gone —
                             DOUBLE_SEND must appear

A plant is judged on the outcome IT removes the guard for, and the gate says
so. A plant that fails to go RED is a harness that cannot see, and the run
exits non-zero on that alone.

RATES ARE NOT MEASURED — SAID PLAINLY
=====================================
The sampled mode draws every event with equal probability. That is not how
often Kraken loses a response or lags a lookup; nobody has measured those
rates on this account (six paper trades in twenty-two days, zero closed).
The sampled counts therefore rank outcomes by how EASY they are to reach,
never by how likely. The live drift meter (`runtime/reconcile_ledger.py`)
is what would eventually supply real rates.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.runtime import order_race_harness as h   # noqa: E402

PLANT_EXPECTS = {
    "forget_ambiguity": h.DOUBLE_SEND,
    "count_reconciler": h.RECONCILER_BLIND,
    "no_lifecycle_gate": h.DOUBLE_SEND,
}


def _run(plants: h.Plants, *, max_len: int, worlds: int, seed: int) -> dict:
    ex = h.tally(h.run_schedule(s, plants) for s in h.enumerate_schedules(max_len))
    mc = h.tally(h.run_schedule(s, plants)
                 for s in h.sample_schedules(worlds, seed=seed))
    sc = h.tally(h.run_scenarios(plants).values())
    return {"scenarios": sc, "exhaustive": ex, "sampled": mc}


def _fmt_first(first: dict) -> list[str]:
    out = []
    for outcome in h.OUTCOMES:
        r = first.get(outcome)
        if r is None or outcome == h.CLEAN:
            continue
        out.append(f"    {outcome:16s} <- {' '.join(r.schedule)}")
        out.append(f"    {'':16s}    {r.detail}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-len", type=int, default=5)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-forget-ambiguity", action="store_true")
    ap.add_argument("--plant-count-reconciler", action="store_true")
    ap.add_argument("--plant-no-lifecycle-gate", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    plants = h.Plants(forget_ambiguity=a.plant_forget_ambiguity,
                      count_reconciler=a.plant_count_reconciler,
                      no_lifecycle_gate=a.plant_no_lifecycle_gate)
    res = _run(plants, max_len=a.max_len, worlds=a.worlds, seed=a.seed)

    lines = []
    for mode in ("scenarios", "exhaustive", "sampled"):
        t = res[mode]
        lines.append(f"{mode.upper()}: n={t['n']}  " + "  ".join(
            f"{k}={v}" for k, v in t["counts"].items() if v))
        lines.extend(_fmt_first(t["first"]))

    red_classes = [o for o in h.OUTCOMES if o not in (h.CLEAN, h.REFUSED)]
    seen = {o for mode in res for o, v in res[mode]["counts"].items() if v}
    red = sorted(o for o in red_classes if o in seen)

    if plants.any:
        active = [k for k in PLANT_EXPECTS if getattr(plants, k)]
        ok = all(PLANT_EXPECTS[k] in seen for k in active)
        verdict = "RED (plant seen)" if ok else "GREEN — PLANT NOT SEEN, harness is blind"
        lines.append(f"PLANT {','.join(active)} expects "
                     f"{','.join(PLANT_EXPECTS[k] for k in active)}: {verdict}")
        print("\n".join(lines))
        return 0 if ok else 2

    verdict = "RED" if red else "GREEN"
    lines.append(f"VERDICT: {verdict}" + (f" — {', '.join(red)}" if red else ""))
    print("\n".join(lines))

    if a.artifact:
        payload = {"max_len": a.max_len, "worlds": a.worlds, "seed": a.seed,
                   "verdict": verdict, "red_classes": red,
                   "scenarios": {name: {"schedule": list(r.schedule), "outcome": r.outcome,
                                        "detail": r.detail}
                                 for name, r in h.run_scenarios(plants).items()},
                   "exhaustive": {"n": res["exhaustive"]["n"], "counts": res["exhaustive"]["counts"]},
                   "sampled": {"n": res["sampled"]["n"], "counts": res["sampled"]["counts"]},
                   "first_schedule": {o: {"schedule": list(r.schedule), "detail": r.detail}
                                      for mode in res
                                      for o, r in res[mode]["first"].items()
                                      if o != h.CLEAN}}
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True),
                                    encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
