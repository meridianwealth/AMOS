r"""MC gate for `L01 CR-PILOT-TRADE-UNIT` (fault rows CL-37, CL-38): is the
pilot's trade unit ONE definition, and does that definition hold on worlds
the measurement could not reach?

    py -3.14 scripts/mc_pilot_trade_unit.py                 # clean: exit 0 when I1-I6 OK
    py -3.14 scripts/mc_pilot_trade_unit.py --plant-flips   # today's sizing (flips/bar)  -> RED
    py -3.14 scripts/mc_pilot_trade_unit.py --plant-runs    # today's counter (return runs) -> RED
    py -3.14 scripts/mc_pilot_trade_unit.py --plant-no-prior
    py -3.14 scripts/mc_pilot_trade_unit.py --plant-sign-blind

THE DEFECTS THIS GATE STANDS OVER
==================================
CL-37: the window was sized in position FLIPS per bar and verified in ROUND
TRIPS; a trip is two flips, so the window held about half the trades the
pilot then demanded (re-measured 2026-10-05: 11 to 23 inside the sized
window, never 30, over 24 real cells; 23,360 pool kills on the minimum
against 5,808 continues — `scripts/measure_pilot_trade_unit.py`).
CL-38: the counter read trips off the NET-RETURN stream as runs of non-zero
bars — a flat close inside a position splits a trip, a costed exit bar
followed by a re-entry merges two (measured 0.73x to 2.15x of truth).

The fix is not a number. It is ONE definition — the position sequence — used
by both halves (`pilot_test.round_trips`, `trips_per_bar_from_positions`,
`run_pilot(in_sample_positions=...)`). A measurement on 117 real cells cannot
show that definition holds where no real cell goes: reversing rules, scaled
positions, trips that complete on a window's first bar, worlds with many
flat closes. This gate goes there.

WHAT A WORLD IS
================
A seeded two-state (or three-state, for reversing worlds) Markov position
sequence of `n` bars with known entry and exit hazards, so the TRUE opened
and completed trip counts are planted by construction. Net returns follow
the loop's own convention (`scripts.run_specifications.single_returns`):
the return of bar i is earned by the position held at bar i-1; half the
round-trip cost is charged on any bar whose position differs from the one
before it; a share of in-position bars are exactly zero (unchanged close).

THE SIX INVARIANTS
===================
  I1  COUNT IS EXACT. `round_trips` on the full sequence equals the planted
      (opened, completed) on every world — long-only, reversing and scaled.
  I2  THE WINDOW IS UNBIASED IN ITS OWN UNIT. Size the window with
      `trips_per_bar_from_positions` over the development span and place it
      immediately before the holdout; the mean of (true completed inside the
      window / minimum) across worlds sits within 0.15 of 1.0. Today's flips
      sizing reads about 0.5 here — the plant.
  I3  THE WINDOW COUNT IS EXACT. For every world, the pilot's count on the
      window slice (with the bar before the window as `prior`) equals the
      planted completions inside that window.
  I4  THE RUNS APPROXIMATION IS WRONG WHERE THE LOG SAYS, AND ONLY THERE.
      On worlds with flat closes inside positions it over-counts; on worlds
      with immediate re-entries after a costed exit it under-counts; on the
      KNOWN-GOOD world (no flat closes, no re-entries, zero cost) it equals
      the truth exactly. The known-good MUST pass — it is what the old
      docstring's "valid for the current long-only families" was true of.
  I5  THROUGH `run_pilot`. On a sample of worlds the real pilot, handed
      positions, reports `completed_trades` equal to the planted count and
      `count_basis == "positions"`; handed none, it reports the approximation
      and SAYS so. A positions sequence of the wrong length is REFUSED.
  I6  THE NULL WORLD REFUSES. An all-flat sequence has zero trips per bar
      and `window_bars_for` raises rather than sizing an infinite window.

PLANTS — EVERY ONE MUST GO RED, AND EACH IS A REAL DESIGN, NOT A TYPO
======================================================================
  --plant-flips       size the window with flips / bars (I2 RED). **This is
                      what every caller did until 2026-10-05.**
  --plant-runs        count with `_count_round_trips` on the window's net
                      returns (I1/I3 RED). **The counter the pilot ran.**
  --plant-no-prior    count the window slice with prior=0 (I3 RED on worlds
                      where a trip completes on the window's first bar — the
                      off-by-one a careless slice produces).
  --plant-sign-blind  treat any CHANGE in position size as a trip boundary
                      (I1 RED on scaled worlds — a sizing change is not a trade).

Not a health-track gate: `tests/test_r24_two_way.py`'s ratchet does not
count it. R-24 declared below.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import tempfile
from pathlib import Path

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from adaptive_apex.research import pilot_test as pt                 # noqa: E402
from adaptive_apex.research.pilot_test import (                     # noqa: E402
    PilotRefused, _count_round_trips, round_trips, run_pilot,
    trips_per_bar_from_positions, window_bars_for)
from adaptive_apex.research.spawn import spawn                      # noqa: E402

#: **R-24 (Hussain, 2026-10-03; ledger addendum 549).**
R24 = {
    "red": [
        "--plant-flips: the window sized at flips/bar — the arithmetic every "
        "caller ran until 2026-10-05. I2 reads ~0.5 and goes RED.",
        "--plant-runs: completed trades counted as runs of non-zero net return "
        "— the counter the pilot ran. I1 and I3 go RED on worlds with flat "
        "closes or re-entries.",
        "--plant-no-prior: the window slice counted with prior=0. I3 goes RED "
        "where a trip completes on the window's first bar.",
        "--plant-sign-blind: a change in position SIZE read as a trade "
        "boundary. I1 goes RED on scaled worlds.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I6 all OK and "
        "exit 0; the known-good world inside I4 passes under BOTH counters.",
    ],
    "same_path": (
        "`pilot_test.round_trips` / `trips_per_bar_from_positions` are the "
        "shipped functions on every path; a plant swaps the counting or "
        "sizing callable at one module attribute and restores it in a finally "
        "block. Plant and twin consume the identical world stream from the "
        "same seed and are judged by the same six invariants."
    ),
}

MIN_TRADES = 30          # the loop's own floor, carried not endorsed
SEED = 20261005


# ----------------------------------------------------------------- worlds

def make_world(rng: random.Random, *, n: int, kind: str, p_in: float, p_out: float,
               flat_share: float, reentry: float, cost: float, scaled: bool = False):
    """A position sequence with planted truth, and the loop-convention net returns.

    kind: "long" (0/1), "reverse" (-1/0/+1 with direct reversals), "scaled"
    (long with sizes 0.5 / 1.0 changing inside a position).
    `reentry` is the probability that an exit is followed by an immediate
    re-entry on the next bar (the merge case CL-38 names).
    """
    pos = []
    cur = 0
    opened = completed = 0
    pending_reentry = False
    for i in range(n):
        if cur == 0:
            if pending_reentry or rng.random() < p_in:
                cur = 1 if kind != "reverse" or rng.random() < 0.5 else -1
                opened += 1
                pending_reentry = False
        else:
            if rng.random() < p_out:
                if kind == "reverse" and rng.random() < 0.5:
                    cur = -cur                      # a reversal: one completes, one opens
                    completed += 1
                    opened += 1
                else:
                    cur = 0
                    completed += 1
                    if rng.random() < reentry:
                        pending_reentry = True
        size = cur
        if scaled and cur:
            size = cur * (0.5 if rng.random() < 0.5 else 1.0)
        pos.append(size)
    # loop-convention net returns: bar i earned by position held at i-1; half
    # cost on a change; a share of in-position closes exactly unchanged.
    net = []
    prev = 0
    for i in range(n):
        held = prev
        r = 0.0
        if held:
            r = 0.0 if rng.random() < flat_share else rng.gauss(0.0005, 0.01) * (1 if held > 0 else -1)
        if (pos[i] != 0) != (held != 0) or (pos[i] and held and (pos[i] > 0) != (held > 0)):
            r -= cost / 2
        net.append(r)
        prev = pos[i]
    return {"positions": pos, "net": net, "opened": opened, "completed": completed,
            "kind": kind, "n": n, "flat_share": flat_share, "reentry": reentry, "cost": cost}


def world_stream(rng: random.Random, worlds: int):
    out = []
    for w in range(worlds):
        kind = ("long", "long", "reverse", "scaled")[w % 4]
        p_out = rng.uniform(0.02, 0.25)
        p_in = rng.uniform(0.02, 0.25)
        flat_share = rng.choice((0.0, 0.05, 0.15, 0.3))
        reentry = rng.choice((0.0, 0.2, 0.5))
        cost = rng.choice((0.0, 0.0011, 0.016))
        n = rng.choice((1500, 3000, 6000))
        out.append(make_world(rng, n=n, kind=kind, p_in=p_in, p_out=p_out,
                              flat_share=flat_share, reentry=reentry, cost=cost,
                              scaled=(kind == "scaled")))
    return out


# ------------------------------------------------------------- the plants

def _flips_per_bar(positions, *, prior=0):
    prev = prior
    flips = 0
    for p in positions:
        if (p != 0) != (prev != 0) or (p and prev and (p > 0) != (prev > 0)):
            flips += 1
        prev = p
    return flips / len(positions) if positions else 0.0


def _runs_count(positions, net, lo, hi, prior):
    return _count_round_trips(net[lo:hi])


def _positions_count(positions, net, lo, hi, prior):
    return round_trips(positions[lo:hi], prior=prior)[1]


def _no_prior_count(positions, net, lo, hi, prior):
    return round_trips(positions[lo:hi], prior=0)[1]


def _sign_blind_round_trips(positions, *, prior=0):
    opened = completed = 0
    prev = prior
    for p in positions:
        if p != prev:
            if prev:
                completed += 1
            if p:
                opened += 1
        prev = p
    return opened, completed


# ---------------------------------------------------------------- the gate

def run(args) -> dict:
    rng = random.Random(args.seed)
    worlds = world_stream(rng, args.worlds)
    size_fn = _flips_per_bar if args.plant_flips else trips_per_bar_from_positions
    count_fn = (_runs_count if args.plant_runs else
                _no_prior_count if args.plant_no_prior else _positions_count)
    full_count = _sign_blind_round_trips if args.plant_sign_blind else round_trips

    res = {"I1": True, "I2": True, "I3": True, "I4": True, "I5": True, "I6": True}
    notes = {}

    # I1 — exact on the full sequence
    i1_fail = 0
    for w in worlds:
        if full_count(w["positions"]) != (w["opened"], w["completed"]):
            i1_fail += 1
    res["I1"] = i1_fail == 0
    notes["I1"] = f"{i1_fail}/{len(worlds)} worlds miscounted on the full sequence"

    # I2 — the sized window is unbiased in its own unit; I3 — exact inside it
    ratios, i3_fail, first_bar_cases, infeasible = [], 0, 0, 0
    for w in worlds:
        pos, net = w["positions"], w["net"]
        dev_n = int(len(pos) * 0.75)
        rate = size_fn(pos[:dev_n])
        if rate <= 0:
            infeasible += 1
            continue
        need = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=rate)
        if need > dev_n:
            infeasible += 1
            continue
        lo, hi = dev_n - need, dev_n
        prior = pos[lo - 1] if lo > 0 else 0
        truth = round_trips(pos[lo:hi], prior=prior)[1]
        ratios.append(truth / MIN_TRADES)
        got = count_fn(pos, net, lo, hi, prior)
        if got != truth:
            i3_fail += 1
        if prior and not pos[lo]:
            first_bar_cases += 1
    mean_ratio = statistics.fmean(ratios) if ratios else float("nan")
    res["I2"] = abs(mean_ratio - 1.0) <= 0.15
    notes["I2"] = (f"mean(true completed in window / {MIN_TRADES}) = {mean_ratio:.3f} over "
                   f"{len(ratios)} feasible worlds ({infeasible} infeasible on the span)")
    res["I3"] = i3_fail == 0
    notes["I3"] = (f"{i3_fail}/{len(ratios)} windows miscounted; {first_bar_cases} worlds "
                   f"have a trip completing on the window's first bar")

    # I4 — the approximation is wrong where the log says, and right on the known-good
    over = under = 0
    for w in worlds:
        if w["kind"] != "long":
            continue
        # the approximation counts runs STARTED, i.e. trips OPENED — a third,
        # smaller unit slip (at most one trip, the one still open at the end),
        # so its domain is judged against `opened`, which is what it measures
        approx = _count_round_trips(w["net"])
        if w["flat_share"] > 0 and w["reentry"] == 0 and approx > w["opened"]:
            over += 1
        if w["reentry"] > 0 and w["cost"] > 0 and w["flat_share"] == 0 and approx < w["opened"]:
            under += 1
    kg = make_world(random.Random(args.seed + 1), n=4000, kind="long", p_in=0.1, p_out=0.1,
                    flat_share=0.0, reentry=0.0, cost=0.0)
    known_good_ok = (_count_round_trips(kg["net"]) == kg["opened"]
                     == round_trips(kg["positions"])[0])
    res["I4"] = over > 0 and under > 0 and known_good_ok
    notes["I4"] = (f"approximation over-counts on {over} flat-close worlds, under-counts on "
                   f"{under} re-entry worlds; known-good world agrees under both counters: "
                   f"{known_good_ok}")

    # I5 — through run_pilot
    i5_ok, i5_n, refused_ok = True, 0, False
    with tempfile.TemporaryDirectory() as td:
        strategy = spawn(Path(td) / "spawn.jsonl", strategy_id="MC1",
                         spawned_on="2026-10-05", shape="breakout",
                         convention_cutoff="2026-08-25", instrument="SPY", bar_size="1d",
                         origin="mechanism-cited", origin_reference="Dennis & Eckhardt (1983)",
                         mechanism_stated=True, route="harness",   # F05 (creation_route)
                         e_fields={"E9_entry": "x", "E10_exit": "y", "E11_holding": "n",
                                   "E12_lookback": "20", "E13_sizing": "full",
                                   "E14_benchmark": "bh"})
        for k, w in enumerate(worlds[:40]):
            if w["kind"] != "long":
                continue
            pos, net = w["positions"], w["net"]
            dev_n = int(len(pos) * 0.75)
            rate = trips_per_bar_from_positions(pos[:dev_n])
            if rate <= 0:
                continue
            need = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=rate)
            if need > dev_n:
                continue
            labels = {f"{i:06d}": ("A" if (i // 50) % 2 else "B", "FILTERED") for i in range(dev_n)}
            # one pool per call: the registry refuses to register one trial id twice
            kw = dict(pool_path=Path(td) / f"pool_{k}_a.jsonl", strategy=strategy,
                      in_sample_returns=net[:dev_n],
                      holdout_start_index=dev_n, minimum_trades=MIN_TRADES,
                      minimum_trades_provenance="mc: the loop's a-priori 30, carried",
                      trips_per_bar=rate, regime_labels=labels, run_on=f"2026-10-{(k % 28) + 1:02d}")
            v = run_pilot(**kw, in_sample_positions=pos[:dev_n])
            lo = dev_n - v.window_bars
            truth = round_trips(pos[lo:dev_n], prior=pos[lo - 1] if lo else 0)[1]
            if v.completed_trades != truth or v.count_basis != "positions" \
                    or "counted from positions" not in v.reason:
                i5_ok = False
            v2 = run_pilot(**{**kw, "pool_path": Path(td) / f"pool_{k}_b.jsonl"})
            if v2.count_basis != "return runs (approximation)" or "approximation" not in v2.reason:
                i5_ok = False
            i5_n += 1
            if not refused_ok:
                try:
                    run_pilot(**{**kw, "pool_path": Path(td) / f"pool_{k}_c.jsonl"},
                              in_sample_positions=pos[:dev_n - 1])
                except PilotRefused:
                    refused_ok = True
        res["I5"] = i5_ok and i5_n > 0 and refused_ok
        notes["I5"] = (f"{i5_n} real pilot runs: counts exact and basis stated: {i5_ok}; "
                       f"wrong-length positions refused: {refused_ok}")

    # I6 — the null world refuses
    try:
        window_bars_for(minimum_trades=MIN_TRADES,
                        trips_per_bar=trips_per_bar_from_positions([0] * 500))
        res["I6"] = False
        notes["I6"] = "an all-flat sequence sized a window"
    except PilotRefused:
        notes["I6"] = "an all-flat sequence refuses (zero turnover)"

    return {"ok": all(res.values()), "invariants": res, "notes": notes,
            "worlds": len(worlds), "seed": args.seed,
            "plant": next((k for k in ("plant_flips", "plant_runs", "plant_no_prior",
                                       "plant_sign_blind") if getattr(args, k)), None)}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--plant-flips", action="store_true")
    ap.add_argument("--plant-runs", action="store_true")
    ap.add_argument("--plant-no-prior", action="store_true")
    ap.add_argument("--plant-sign-blind", action="store_true")
    ap.add_argument("--artifact", default=os.path.join(_ROOT, "artifacts", "mc_pilot_trade_unit.json"))
    ap.add_argument("--all-plants", action="store_true",
                    help="run clean + every plant and write one artifact; exit 0 only if "
                         "clean is GREEN and every plant is RED")
    args = ap.parse_args(argv)

    if args.all_plants:
        runs = {}
        base = argparse.Namespace(**vars(args))
        for flag in (None, "plant_flips", "plant_runs", "plant_no_prior", "plant_sign_blind"):
            ns = argparse.Namespace(**vars(base))
            for f in ("plant_flips", "plant_runs", "plant_no_prior", "plant_sign_blind"):
                setattr(ns, f, f == flag)
            r = run(ns)
            runs[flag or "clean"] = r
            print(f"{(flag or 'clean'):18} {'GREEN' if r['ok'] else 'RED  '} "
                  f"{ {k: ('OK' if v else 'RED') for k, v in r['invariants'].items()} }")
            for k, ok in r["invariants"].items():
                if not ok:
                    print(f"      {k} RED: {r['notes'][k]}")
        verdict = runs["clean"]["ok"] and all(not r["ok"] for k, r in runs.items() if k != "clean")
        out = {"R24": R24, "runs": runs, "verdict": "GREEN with every plant RED" if verdict
               else "FAILED", "seed": args.seed, "worlds": args.worlds}
        Path(args.artifact).write_text(json.dumps(out, indent=1), encoding="utf-8")
        for k, v in runs["clean"]["notes"].items():
            print(f"  {k}: {v}")
        print(f"\n{out['verdict']} -> {args.artifact}")
        return 0 if verdict else 1

    r = run(args)
    for k, ok in r["invariants"].items():
        print(f"{k}  {'OK ' if ok else 'RED'}  {r['notes'][k]}")
    print("GREEN" if r["ok"] else "RED")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
