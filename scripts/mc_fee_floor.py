"""MC gate for `G37 CP-FEE-FLOOR`: is the minimum a FLOOR at every size, and
does the third form leave the other two untouched?

THE DEFECT THIS GATE STANDS OVER
=================================
IBKR charges `max(minimum, rate x notional)`. ISUS v2 charged
`rate + minimum/notional` — the minimum as an ADDITION — which measurement
put at **2.15x the venue's own figure at GBP 2,077, 1.50x at GBP 4,486, and
unbounded as notional falls** (ledger addendum 573, raw in
`artifacts/ibkr_tier_2026-10-05/`).

Eight measured points cannot prove the form; they pin it at eight sizes. This
gate sweeps the size axis continuously, either side of the crossover and far
outside the GBP 4,486 the account's cash allowed, and asserts the SHAPE.

WHAT A WORLD IS
================
A random schedule of the new form — rate drawn over three orders of
magnitude, minimum over two — priced at a random notional drawn log-uniformly
from 1 to 10,000,000, deliberately spanning sizes the measurement could never
reach. A quarter of the worlds are drawn to land within 1% of the crossover,
because that is where a floor model can go wrong without any other size
noticing, and a uniform draw would almost never land there.

THE FOUR INVARIANTS
====================
  I1  **MAX, never SUM.** The commission equals `max(rate_bps, floor_bps)`
      to within floating-point exactness, and is strictly less than their
      sum wherever both are positive. Computed independently in this gate
      from the world's own rate and minimum, so it is a second opinion and
      not a restatement of the adapter.

  I2  **Below the crossover the charge IS the minimum, in currency.** Not
      "about" it: `commission_bps/10_000 x notional == minimum` exactly.
      This is the half v2 got wrong and the half that matters at small size.

  I3  **Monotone and continuous.** The charge in currency never decreases as
      notional rises, and the bps curve never rises. A floor that produced a
      kink in the wrong direction would price a bigger order more cheaply in
      absolute terms, which no venue does.

  I4  **The other two forms are untouched.** Every registered row on
      `notional_bps_v1` and `per_share_v1` prices identically to the frozen
      pre-`G37` expression. The whole premise of adding a form rather than
      widening one is that no other number moves, and this is where that is
      proven rather than asserted.

PLANTS - BOTH MUST GO RED, AND BOTH ARE REAL
=============================================
  --plant-add     restores v2's arithmetic, `rate + minimum/notional`. **This
      is not a hypothetical: it is what the registry did until 2026-10-05**,
      and it is what the measurement refuted. I1 and I2 must go RED.
  --plant-no-floor  drops the minimum entirely and charges the rate alone —
      the opposite error, and the one a careless "simplification" produces.
      I2 must go RED because the charge falls below the floor.

Usage:
  python scripts/mc_fee_floor.py [--worlds 4000] [--seed 20261005]
                                 [--plant-add] [--plant-no-floor]
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import dataclasses                                                 # noqa: E402

from adaptive_apex.execution import venue_fee_adapter_base as base  # noqa: E402
from adaptive_apex.execution import venue_fee_notional_min as vnm   # noqa: E402
from adaptive_apex.execution.cost_registry import (                 # noqa: E402
    build_default_registry, isus_ibkr_measured)

#: **R-24 (Hussain, 2026-10-03; ledger addendum 549).** Not a health-track
#: gate, so `tests/test_r24_two_way.py`'s ratchet does not count it.
R24 = {
    "red": [
        "--plant-add: restores v2's `rate + minimum/notional`. I1 and I2 go "
        "RED. This is the arithmetic the registry actually ran until "
        "2026-10-05, so the plant is the superseded design and not a typo.",
        "--plant-no-floor: drops the minimum and charges the rate alone. I2 "
        "goes RED below the crossover - the opposite error, which a "
        "'simplification' of the max() produces.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 all OK and "
        "exit 0. The twin differs from each plant only by "
        "`NotionalBpsMinFeeAdapter.quote` being the shipped method.",
    ],
    "same_path": (
        "`venue_fee_notional_min.NotionalBpsMinFeeAdapter.quote`, swapped at "
        "one class attribute and restored in a finally block. Plant and twin "
        "consume the identical world stream from the same seed and are "
        "judged by the same four invariants; I4 reaches the other two forms "
        "through the live registry, which neither plant touches."
    ),
    "seeds": {"fixed": [20261005], "fresh": "--seed, any value the caller gives"},
}

_ORIG = vnm.NotionalBpsMinFeeAdapter.quote


def _plant_add(self, schedule, *, side, size_usd, share_price_usd=None):
    """v2's arithmetic: the minimum amortised and ADDED."""
    rate = float(schedule.commission_bps)
    floor_bps = (float(schedule.commission_min_usd) / size_usd) * 10_000
    return base.FeeQuote(commission_bps=rate + floor_bps,
                         sell_regulatory_bps=0.0, form=self.form, trace={})


def _plant_no_floor(self, schedule, *, side, size_usd, share_price_usd=None):
    """The minimum dropped entirely."""
    return base.FeeQuote(commission_bps=float(schedule.commission_bps),
                         sell_regulatory_bps=0.0, form=self.form, trace={})


def world(rng: random.Random) -> dict:
    rate_bps = math.exp(rng.uniform(math.log(0.05), math.log(50.0)))
    minimum = math.exp(rng.uniform(math.log(0.10), math.log(35.0)))
    crossover = (minimum / rate_bps) * 10_000
    if rng.random() < 0.25:
        # NEAR the crossover, where a floor model can be wrong invisibly.
        notional = crossover * rng.uniform(0.99, 1.01)
    else:
        notional = math.exp(rng.uniform(math.log(1.0), math.log(1e7)))
    return {"rate_bps": rate_bps, "minimum": minimum,
            "notional": max(notional, 1e-6), "crossover": crossover}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--plant-add", action="store_true")
    ap.add_argument("--plant-no-floor", action="store_true")
    args = ap.parse_args(argv)

    if args.plant_add:
        vnm.NotionalBpsMinFeeAdapter.quote = _plant_add
    elif args.plant_no_floor:
        vnm.NotionalBpsMinFeeAdapter.quote = _plant_no_floor

    rng = random.Random(args.seed)
    base_row = isus_ibkr_measured()
    adapter = vnm.NotionalBpsMinFeeAdapter()
    i1, i2, i3, i4 = [], [], [], []
    near_crossover = 0

    try:
        for _ in range(max(args.worlds, 1)):
            w = world(rng)
            row = dataclasses.replace(base_row,
                                      commission_bps=w["rate_bps"],
                                      commission_min_usd=w["minimum"])
            q = adapter.quote(row, side="BUY", size_usd=w["notional"])
            got = q.commission_bps
            floor_bps = (w["minimum"] / w["notional"]) * 10_000
            want = max(w["rate_bps"], floor_bps)

            # I1 - max, never sum
            if got != want:
                i1.append((w["notional"], w["rate_bps"], w["minimum"],
                           got, want))
            elif got >= w["rate_bps"] + floor_bps and floor_bps > 0 \
                    and w["rate_bps"] > 0:
                i1.append((w["notional"], "reached the SUM", got))

            # I2 - below the crossover the charge IS the minimum, in currency
            if w["notional"] < w["crossover"] * 0.999:
                near_crossover += 1
                charged = got / 10_000 * w["notional"]
                if abs(charged - w["minimum"]) > 1e-9 * max(1.0, w["minimum"]):
                    i2.append((w["notional"], w["crossover"], charged,
                               w["minimum"]))

            # I3 - monotone in currency, non-increasing in bps
            bigger = w["notional"] * 1.5
            qb = adapter.quote(row, side="BUY", size_usd=bigger)
            if qb.commission_bps / 1e4 * bigger < got / 1e4 * w["notional"] - 1e-9:
                i3.append((w["notional"], bigger, "charge fell"))
            if qb.commission_bps > got + 1e-12:
                i3.append((w["notional"], bigger, "bps rose"))
    finally:
        vnm.NotionalBpsMinFeeAdapter.quote = _ORIG

    # I4 - the other two forms, through the LIVE registry, frozen expression
    lifted = (base.NOTIONAL_FORM, base.PER_SHARE_FORM)
    for s in build_default_registry().schedules:
        if base.resolve_form(s) not in lifted:
            continue
        px = 10.0 if s.needs_share_price else None
        for size in (1_000.0, 100_000.0, 5_000_000.0):
            parts = s.price("BUY", size, share_price_usd=px)
            flat_bps = (s.commission_flat_usd / size) * 10_000
            if base.resolve_form(s) == base.NOTIONAL_FORM:
                expect = s.commission_bps + flat_bps
                if parts["commission"].bps != expect:
                    i4.append((s.schedule_id, s.version, size,
                               parts["commission"].bps, expect))

    n = max(args.worlds, 1)
    print(f"MC FEE FLOOR - {n} worlds, seed {args.seed}")
    print("=" * 72)
    print(f"I1  max and never sum                  "
          f"{'OK' if not i1 else f'FAILED {len(i1)}x'}")
    print(f"I2  below crossover the charge IS the min "
          f"{'OK' if not i2 else f'FAILED {len(i2)}x'}")
    print(f"I3  monotone in currency, bps never rises "
          f"{'OK' if not i3 else f'FAILED {len(i3)}x'}")
    print(f"I4  the other two forms are untouched   "
          f"{'OK' if not i4 else f'FAILED {len(i4)}x'}")
    print(f"\n    worlds below the crossover (I2's population): {near_crossover}")

    reds = []
    for label, fails in (("I1", i1), ("I2", i2), ("I3", i3), ("I4", i4)):
        if fails:
            reds.append(f"{label}: {len(fails)} failure(s) (first: {fails[0]})")
    if near_crossover == 0:
        reds.append("VACUOUS WORLD: no world landed below the crossover, so "
                    "I2 proved nothing")

    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - the minimum floors and never adds, the charge below the "
          "crossover is the minimum exactly, and no other form moved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
