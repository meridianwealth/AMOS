"""The gate for R-CL521-1 clause (vii): `account_sync`'s minimum time between counted
disagreements (`adaptive_apex/runtime/account_sync.py` `MIN_COUNT_GAP_S`).

    py -3.14 scripts/mc_cl521_account_sync_gap.py                # fixed seeds
    py -3.14 scripts/mc_cl521_account_sync_gap.py --seed N       # plus a fresh seed
    py -3.14 scripts/mc_cl521_account_sync_gap.py --record       # write the record
    py -3.14 scripts/mc_cl521_account_sync_gap.py --plant-count-passes  # RED is success

PRE-REGISTERED before the first run. Each world runs the SHIPPED `AccountSync` over a
reconcile schedule with its start jittered: a period of 5, 10 or 30 s (the seconds
cadence 1063 clause (vii) names), or today's 60 s from 12 cycles of 5 s plus work.

  TRANSIENT  a disagreement lasting L seconds, then agreeing: an in-flight order the
             venue has not yet listed. L is drawn from 2 to 45 s, chosen a priori as
             "under the 60 s K=2 was measured at"; no store records real durations,
             so this tests the rule at those lengths and estimates no rate.
  REAL       a disagreement that never clears.

  I1  TODAY UNCHANGED  at 60 s and above, the repair falls on exactly the pass it did
                       with no clock, on every world.
  I2  NO FALSE REPAIR  a transient shorter than MIN_COUNT_GAP_S repairs nothing at
                       any faster cadence.
  I3  REAL IS REPAIRED a real disagreement repairs by MIN_COUNT_GAP_S + one period
                       after first being seen, at every cadence.
  I4  GATE HELD        on every pass that reads a disagreement, `agrees` is False,
                       whether or not the pass was counted.
  I5  CONSECUTIVE      an agreeing pass restarts the run and its clock.
  I6  THE PRICE        the check that the rule is needed at all: with passes counted
                       as before, some transient at a faster cadence DOES repair.
                       If it never did, the rule would guard nothing.
  I7  NOT VACUOUS      each kind of world ran at each cadence.

PLANTS, each RED on its named invariant:
  --plant-count-passes  every pass counts, the pre-build rule (I2)
  --plant-gap-forever   a gap no real disagreement can outlast (I3)
  --plant-gap-at-60     the gap set at exactly today's 60 s, so a pass a hair early
                        is held and today's path moves (I1)
  --plant-hold-the-gate a pass inside the gap reads as agreeing (I4)
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import account_sync as sync  # noqa: E402

FIXED_SEEDS = (521, 1063, 451)
WORLDS = 400
FAST = (5.0, 10.0, 30.0)
TODAY = 60.0
OUT = REPO / "artifacts" / "mc_cl521_account_sync_gap"
TARGET = {"count-passes": "I2", "gap-forever": "I3", "gap-at-60": "I1",
          "hold-the-gate": "I4"}
PLANTS = tuple(TARGET)
SYM = "BTC-USD"


def _assess(s, kind, now):
    report = {"verdicts": [{"kind": kind, "identity": SYM}]}
    return s.assess(report, venue_positions=[{"symbol": SYM, "quantity": 1.0}],
                    local_positions=[], venue_orders=[], local_order_ids=set(), now=now)


def _passes(rng, period, n):
    """Pass instants. Today's period is 12 cycles of 5 s, so a pass can only be late,
    but for a clock's hair of resolution; a faster one jitters both ways by 2%."""
    t, out = rng.uniform(0, 3600), []
    for _ in range(n):
        out.append(t)
        if period >= TODAY:
            t += period + rng.uniform(-0.02, 2.0)
        else:
            t += period * rng.uniform(0.98, 1.02)
    return out


def _make(plant):
    s = sync.AccountSync()
    if plant == "gap-forever":
        s.min_gap_s = 1e9
    elif plant == "gap-at-60":
        s.min_gap_s = 60.0
    return s


def _run(rng, period, length, plant):
    """(first repair pass, its time since first seen, every disagreeing pass held)."""
    s = _make(plant)
    times = _passes(rng, period, 40)
    t0 = times[0]
    repair, held = None, True
    for i, t in enumerate(times):
        on = length is None or t - t0 < length
        count_passes = plant == "count-passes"
        if on:
            r = _assess(s, sync.MISSING_LOCALLY, None if count_passes else t)
            agrees = r.agrees
            if plant == "hold-the-gate" and s.runs.get(SYM, 0) < 2 and i > 0:
                agrees = True
            held &= not agrees
            if r.repairs and repair is None:
                repair = (i, t - t0)
        else:
            s.assess({"verdicts": []}, venue_positions=[], local_positions=[], venue_orders=[],
                     local_order_ids=set(), now=None if count_passes else t)
    return repair, held


def run(seeds, plant, n_worlds):
    inv = dict.fromkeys(("I1", "I2", "I3", "I4", "I5", "I6", "I7"), True)
    ran = {}
    price = 0
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(n_worlds):
            period = rng.choice(FAST + (TODAY,))
            length = rng.uniform(2.0, 45.0)
            # a transient, on the shipped rule
            state = rng.getstate()
            rep, held = _run(rng, period, length, plant)
            ran[(period, "transient")] = ran.get((period, "transient"), 0) + 1
            inv["I4"] &= held
            if period < TODAY and length < sync.MIN_COUNT_GAP_S:
                inv["I2"] &= rep is None
            # the same world with passes counted, the rule's reason to exist
            rng2 = random.Random()
            rng2.setstate(state)
            rep0, _ = _run(rng2, period, length, "count-passes")
            price += rep0 is not None and period < TODAY
            # a real disagreement
            state = rng.getstate()
            rep, held = _run(rng, period, None, plant)
            ran[(period, "real")] = ran.get((period, "real"), 0) + 1
            inv["I4"] &= held
            inv["I3"] &= rep is not None and rep[1] <= sync.MIN_COUNT_GAP_S + period * 1.05 + 2.0
            if period >= TODAY:
                rng2 = random.Random()
                rng2.setstate(state)
                rep0, _ = _run(rng2, period, None, "count-passes")
                inv["I1"] &= rep is not None and rep0 is not None and rep[0] == rep0[0]
    # I5, on the shipped rule, with no draw
    s = _make(plant)
    _assess(s, sync.MISSING_LOCALLY, 0.0)
    s.assess({"verdicts": []}, venue_positions=[], local_positions=[], venue_orders=[],
             local_order_ids=set(), now=70.0)
    r = _assess(s, sync.MISSING_LOCALLY, 140.0)
    inv["I5"] &= r.runs.get(SYM) == 1 and not r.repairs
    inv["I6"] &= price > 0
    inv["I7"] &= len(ran) == 2 * (len(FAST) + 1)
    return {"invariants": inv, "transients_repaired_if_passes_counted": price,
            "ran": {f"{k[0]:g}s/{k[1]}": v for k, v in sorted(ran.items())}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, f"plant_{p.replace('-', '_')}")), None)
    seeds = list(FIXED_SEEDS) + args.seed
    res = run(seeds, plant, args.worlds)
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} ("
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {res['transients_repaired_if_passes_counted']} transients repaired if "
              + f"passes are counted; {len(seeds)} seeds x {args.worlds} worlds)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, sort_keys=True) + chr(10),
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    fired = not inv[TARGET[plant]]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {TARGET[plant]}; {inv}")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
