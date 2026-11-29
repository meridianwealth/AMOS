r"""MC gate for `G12 CP-IMPACT-IMPORT`: one rule, and the import changed no figure.

    python scripts/mc_impact_import.py [--worlds 4000] [--seed 20260926]
    python scripts/mc_impact_import.py --plant-strict-boundary
    python scripts/mc_impact_import.py --plant-full-spread
    python scripts/mc_impact_import.py --plant-bid-side-touch

WHY NOT JUST RE-RUN THE SCRIPT AND COMPARE
============================================
The row's pin reads *"its figures are unchanged (measured: they already agree,
83.7521 and 1.0000)"*. **Those figures are not in
`artifacts/break_impact_answer.json` any more** — checked 2026-09-26 — because
that script fetches Kraken's LIVE order book and the artifact has been
regenerated since addendum 371 measured them. So "re-run it and compare" cannot
verify this row, and claiming those two numbers today would be claiming a
measurement nobody can reproduce.

**What holds instead is stronger: the two implementations agree on ANY book.**
That is a deterministic identity, and this gate proves it over random books
including the exact boundary case.

THE BOUNDARY IS THE WHOLE RULE
================================
The rule is *the half-spread until the order exceeds the quantity resting at the
touch, and the walked cost after that*. Its only interesting input is
`notional == top_of_book_notional` **exactly**, where `<=` and `<` disagree — so
a fixed share of worlds is drawn at precisely that notional rather than left to
chance.

INVARIANTS
============
  I1  the module's `impact_bps` is BIT-IDENTICAL to the frozen inline expression
  I2  at `notional == top` exactly, both take the HALF-SPREAD branch (`<=`)
  I3  the module's `regime` agrees with which branch the arithmetic took
  I4  an EMPTY book RAISES `ImpactMisuse` — the inline form raised `IndexError`
      off `book["asks"][0]`, which reads as a crash and not as a refusal, and
      this is what the import adds beyond de-duplication
  I5  `top_of_book_notional` is the ASK side's first level, never the bid's

PLANTS — each must go RED
==========================
  --plant-strict-boundary  `<` instead of `<=`, which differs on exactly one
                           input and is the most likely hand-rewrite
  --plant-full-spread      the full spread instead of the half
  --plant-bid-side-touch   the touch quantity taken from the bid side
"""
from __future__ import annotations

import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import impact_estimate as ie               # noqa: E402


def _frozen_inline(*, notional, asks, mid, spread_bps):
    """VERBATIM the expression `scripts/break_impact_answer.py` carried at
    commit cf37dcd, before the import. Not imported from anywhere: a reference
    that moves with the thing it checks proves nothing."""
    half_spread = spread_bps / 2.0
    top = asks[0][0] * asks[0][1]
    w = ie.walk_the_book(asks, notional, mid=mid)
    return half_spread if notional <= top else w["impact_vs_mid_bps"]


def world(rng: random.Random) -> dict:
    mid = 10 ** rng.uniform(0.0, 5.0)
    spread_bps = rng.choice([0.0, 0.5, 2.0, 12.0, 80.0])
    n_levels = rng.randrange(1, 12)
    asks, price = [], mid * (1 + spread_bps / 2e4)
    for _ in range(n_levels):
        size = 10 ** rng.uniform(-3.0, 2.0)
        asks.append((price, size))
        price *= (1 + rng.uniform(1e-5, 5e-3))
    bids = [(mid * (1 - spread_bps / 2e4), 10 ** rng.uniform(-3.0, 2.0))]
    top = asks[0][0] * asks[0][1]
    pick = rng.random()
    if pick < 0.20:
        notional = top                       # THE BOUNDARY, drawn on purpose
    elif pick < 0.60:
        notional = top * rng.uniform(0.01, 0.999)
    else:
        notional = top * rng.uniform(1.001, 50.0)
    return {"asks": asks, "bids": bids, "mid": mid, "spread_bps": spread_bps,
            "notional": notional, "top": top, "at_boundary": pick < 0.20}


def run(worlds: int, seed: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"boundary": 0, "inside": 0, "walks": 0}

    for _ in range(worlds):
        w = world(rng)
        got = ie.piecewise_impact_bps(
            notional=w["notional"], levels=w["asks"], mid=w["mid"],
            spread_bps=w["spread_bps"])
        want = _frozen_inline(notional=w["notional"], asks=w["asks"],
                              mid=w["mid"], spread_bps=w["spread_bps"])

        if got["impact_bps"] != want:
            fails["I1"].append((w["notional"], w["top"], got["impact_bps"], want))

        inside = w["notional"] <= w["top"]
        counted["inside" if inside else "walks"] += 1
        if w["at_boundary"]:
            counted["boundary"] += 1
            if got["impact_bps"] != w["spread_bps"] / 2.0:
                fails["I2"].append(("boundary did not take the half-spread",
                                    got["impact_bps"], w["spread_bps"] / 2.0))

        want_regime = "inside the touch" if inside else "walks the book"
        if got["regime"] != want_regime:
            fails["I3"].append((got["regime"], want_regime, w["notional"], w["top"]))

        if got["top_of_book_notional"] != w["asks"][0][0] * w["asks"][0][1]:
            fails["I5"].append(("top is not the ask side's first level",
                                got["top_of_book_notional"]))

    # ---- I4, once: an empty book is a refusal, not a crash
    try:
        ie.piecewise_impact_bps(notional=1.0, levels=[], mid=100.0,
                                spread_bps=2.0)
        fails["I4"].append(("an empty book did not raise",))
    except ie.ImpactMisuse as exc:
        if "not a zero impact" not in str(exc):
            fails["I4"].append(("raised without the reason", str(exc)[:70]))
    except Exception as exc:                                   # noqa: BLE001
        fails["I4"].append((f"wrong type {type(exc).__name__}", str(exc)[:60]))

    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-strict-boundary", action="store_true")
    ap.add_argument("--plant-full-spread", action="store_true")
    ap.add_argument("--plant-bid-side-touch", action="store_true")
    a = ap.parse_args(argv)

    planted, real = [], ie.piecewise_impact_bps
    if a.plant_strict_boundary:
        planted.append("strict-boundary")

        def strict(*, notional, levels, mid, spread_bps, side="BUY"):
            if not levels:
                raise ie.ImpactMisuse("no depth supplied: an empty book is not "
                                      "a zero impact")
            top = levels[0][0] * levels[0][1]
            if notional < top:                       # `<` not `<=`
                return {"impact_bps": spread_bps / 2.0,
                        "regime": "inside the touch",
                        "top_of_book_notional": top, "basis": "planted"}
            w = ie.walk_the_book(levels, notional, mid=mid, side=side)
            return {"impact_bps": w["impact_vs_mid_bps"],
                    "regime": "walks the book", "top_of_book_notional": top,
                    "basis": "planted"}
        ie.piecewise_impact_bps = strict
    if a.plant_full_spread:
        planted.append("full-spread")

        def full(*, notional, levels, mid, spread_bps, side="BUY"):
            out = real(notional=notional, levels=levels, mid=mid,
                       spread_bps=spread_bps, side=side)
            if out["regime"] == "inside the touch":
                out = {**out, "impact_bps": spread_bps}
            return out
        ie.piecewise_impact_bps = full
    if a.plant_bid_side_touch:
        planted.append("bid-side-touch")

        def bidside(*, notional, levels, mid, spread_bps, side="BUY"):
            out = real(notional=notional, levels=levels, mid=mid,
                       spread_bps=spread_bps, side=side)
            return {**out, "top_of_book_notional": levels[-1][0] * levels[-1][1]}
        ie.piecewise_impact_bps = bidside

    r = run(a.worlds, a.seed)
    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC impact import — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  {c['inside']} inside the touch, {c['walks']} walking the book, "
          f"{c['boundary']} drawn AT the boundary")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")
    if c["boundary"] == 0:
        print("  WARNING: the boundary was never drawn — I2 says nothing")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
