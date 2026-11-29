r"""MC gate for `G08 CP-SURFACE`: a band, and an UNRESOLVED width is not zero.

    python scripts/mc_cost_surface.py [--worlds 3000] [--seed 20260926]
    python scripts/mc_cost_surface.py --plant-zero-width-as-measured
    python scripts/mc_cost_surface.py --plant-floor-as-worst
    python scripts/mc_cost_surface.py --plant-partial-band

WHY AN MC GATE HERE
=====================
**TEN of the twelve registered schedules are UNRESOLVED** — corrected
2026-09-26 when `G15 CP-BAND` landed (addendum 440); it read "every one of the
twelve" until then. Two resolved rows out of twelve still means the live registry
barely exercises the resolved branch, and it exercises no BOUNDARY between them at
all, so a test over real data would still never see most of this module.

This draws schedules with RANDOM subsets of the four banded components declared
unmeasured, so both branches and every boundary between them get swept.

INVARIANTS
============
  I1  RESOLVED: the width is the quadrature of the banded components' own
      widths, and `worst = point + width`, `best = max(0, point - width)`
  I2  UNRESOLVED: `worst_case_bps`, `best_case_bps` and `contains()` all RAISE,
      and the message names EVERY unmeasured component — a partial list is a
      caller who fixes one and thinks they are done
  I3  the FLOOR is a genuine lower bound: `point <= floor <= worst` whenever the
      width resolves, and when it does not, the floor counts the measured widths
      and nothing else
  I4  `float(band)` and `int(band)` raise, always, in both branches
  I5  `point_bps` is EXACTLY the registry's `total_bps` — the surface invents no
      number of its own

PLANTS — each must go RED
==========================
  --plant-zero-width-as-measured  treat an undeclared width as 0.0 and resolve.
                                  **This is the live defect the row closes**:
                                  eight schedules reporting a 0.000 band while
                                  marked "interim, UNMEASURED".
  --plant-floor-as-worst          `worst_case_bps` returns the floor instead of
                                  raising, so a lower bound is used as an upper
                                  one — the error the floor's asymmetry exists
                                  to prevent.
  --plant-partial-band            combine only the measured widths and call the
                                  band RESOLVED, which understates the total.
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import cost_surface as cs                # noqa: E402
from adaptive_apex.execution.cost_registry import (                   # noqa: E402
    Amount, CostRegistry, CostSchedule, build_default_registry,
)

BANDED = cs.BANDED_COMPONENTS
AS_OF = dt.date(2026, 9, 26)


def world(rng: random.Random) -> dict:
    """A one-schedule registry with a random subset of widths declared unmeasured."""
    base = rng.choice(list(build_default_registry().schedules))
    s = CostSchedule(**dict(base.__dict__))
    s.schedule_id = f"MC_{rng.randrange(10**6)}"
    s.instrument_id = f"MCX{rng.randrange(10**6)}-USD"
    s.effective_from = dt.date(2026, 1, 1)
    s.effective_to = None
    s.recorded_at = dt.date(2026, 1, 1)
    # widths that ARE populated on the schedule
    s.spread_spread_bps = rng.choice([0.0, 0.65, 4.18, 21.43])
    s.slippage_spread_bps = rng.choice([0.0, 1.0, 7.5])
    # the declaration under test: any subset, including empty and all four
    k = rng.randrange(0, len(BANDED) + 1)
    s.unmeasured_uncertainty = tuple(rng.sample(list(BANDED), k))
    reg = CostRegistry()
    reg.register(s)
    return {"schedule": s, "registry": reg,
            "size_usd": 10 ** rng.uniform(2.0, 7.0),
            "side": rng.choice(["BUY", "SELL_TO_CLOSE"]),
            "share_price_usd": (10 ** rng.uniform(0.0, 3.0)
                                if s.needs_share_price else None)}


def run(worlds: int, seed: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"resolved": 0, "unresolved": 0, "contains_true": 0}

    for _ in range(worlds):
        w = world(rng)
        s = w["schedule"]
        band = cs.surface(instrument_id=s.instrument_id, venue_id=s.venue,
                          account_class=s.account_class, side=w["side"],
                          size_usd=w["size_usd"], as_of=AS_OF,
                          share_price_usd=w["share_price_usd"],
                          registry=w["registry"],
                          fee_state_root=os.devnull + "_absent")

        # ---- I5: the surface invents no number
        if band.point_bps != band.estimate.total_bps:
            fails["I5"].append((s.schedule_id, band.point_bps,
                                band.estimate.total_bps))

        # ---- I4: never a number
        for coerce in (float, int):
            try:
                coerce(band)
                fails["I4"].append((s.schedule_id, coerce.__name__, "coerced"))
            except cs.CostSurfaceMisuse:
                pass

        declared = set(s.unmeasured_uncertainty)
        expect_unresolved = bool(declared & set(BANDED))
        measured_sq = sum(
            (band.estimate.components[c].spread_bps ** 2)
            for c in BANDED
            if c not in declared and isinstance(band.estimate.components.get(c), Amount))

        if expect_unresolved:
            counted["unresolved"] += 1
            if band.resolved:
                fails["I2"].append((s.schedule_id, "resolved although declared",
                                    sorted(declared)))
                continue
            named = set(band.unmeasured)
            if named != (declared & set(BANDED)):
                fails["I2"].append((s.schedule_id, "named set wrong",
                                    sorted(named), sorted(declared & set(BANDED))))
            for prop in ("worst_case_bps", "best_case_bps"):
                try:
                    getattr(band, prop)
                    fails["I2"].append((s.schedule_id, prop, "did not raise"))
                except cs.CostSurfaceMisuse as exc:
                    if prop == "worst_case_bps":
                        for c in named:
                            if c not in str(exc):
                                fails["I2"].append(
                                    (s.schedule_id, "message omits", c))
            try:
                band.contains(band.point_bps)
                fails["I2"].append((s.schedule_id, "contains", "did not raise"))
            except cs.CostSurfaceMisuse:
                pass
            # ---- I3, unresolved branch: the floor counts the measured widths
            want = band.point_bps + math.sqrt(measured_sq)
            if abs(band.worst_case_floor_bps - want) > 1e-9:
                fails["I3"].append((s.schedule_id, band.worst_case_floor_bps, want))
        else:
            counted["resolved"] += 1
            if not band.resolved:
                fails["I1"].append((s.schedule_id, "unresolved although declared none"))
                continue
            want_w = math.sqrt(measured_sq)
            if abs(band.width.bps - want_w) > 1e-9:
                fails["I1"].append((s.schedule_id, "width", band.width.bps, want_w))
            if abs(band.worst_case_bps - (band.point_bps + want_w)) > 1e-9:
                fails["I1"].append((s.schedule_id, "worst", band.worst_case_bps))
            if abs(band.best_case_bps
                   - max(0.0, band.point_bps - want_w)) > 1e-9:
                fails["I1"].append((s.schedule_id, "best", band.best_case_bps))
            # ---- I3, resolved branch: point <= floor <= worst
            if not (band.point_bps - 1e-9 <= band.worst_case_floor_bps
                    <= band.worst_case_bps + 1e-9):
                fails["I3"].append((s.schedule_id, "floor out of bounds",
                                    band.worst_case_floor_bps))
            if band.contains(band.point_bps):
                counted["contains_true"] += 1
            else:
                fails["I1"].append((s.schedule_id, "point not in its own band"))

    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-zero-width-as-measured", action="store_true")
    ap.add_argument("--plant-floor-as-worst", action="store_true")
    ap.add_argument("--plant-partial-band", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_zero_width_as_measured:
        planted.append("zero-width-as-measured")

        def naive(estimate, unmeasured_declared):
            total_sq = sum(p.spread_bps ** 2 for p in
                           (estimate.components.get(c) for c in BANDED)
                           if isinstance(p, Amount))
            return cs.Width(total_sq ** 0.5, basis="planted: zero is a width",
                            floor_bps=total_sq ** 0.5)
        cs._width_for = naive
    if a.plant_floor_as_worst:
        planted.append("floor-as-worst")
        cs.CostBand.worst_case_bps = property(
            lambda self: self.point_bps + float(self.width.floor_bps))
    if a.plant_partial_band:
        planted.append("partial-band")

        def partial(estimate, unmeasured_declared):
            declared = set(unmeasured_declared)
            sq = sum((estimate.components[c].spread_bps ** 2) for c in BANDED
                     if c not in declared
                     and isinstance(estimate.components.get(c), Amount))
            return cs.Width(sq ** 0.5, basis="planted: partial band, called whole",
                            floor_bps=sq ** 0.5)
        cs._width_for = partial

    r = run(a.worlds, a.seed)
    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC cost surface — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  {c['resolved']} resolved bands, {c['unresolved']} unresolved, "
          f"{c['contains_true']} contains() answers")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")
    if c["resolved"] == 0 or c["unresolved"] == 0:
        print("  WARNING: only one branch was drawn — the pass covers half the module")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
