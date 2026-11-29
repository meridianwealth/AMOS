r"""MC gate for `G15 CP-BAND`: a registered band is used, and it moves no point.

    python scripts/mc_cost_band.py [--worlds 3000] [--seed 20260926]
    python scripts/mc_cost_band.py --plant-band-ignored
    python scripts/mc_cost_band.py --plant-band-into-point
    python scripts/mc_cost_band.py --plant-band-on-closed

WHY A GATE
============
`impact_spread_bps` defaults to zero and must then preserve the old
`impact * 0.5` arithmetic **byte-identically** on ten of twelve schedules, while
overriding it on two. A one-line conditional with two live branches over a
size-dependent term is exactly the shape where a plausible edit changes a number
nobody was watching.

And the bitemporal property is the row's whole discipline: BTC-USD v1 CLOSED on
2026-07-31, before this was measured, so a June lookup must stay UNRESOLVED. A
plant that grants it the band must go RED.

INVARIANTS
============
  I1  a schedule WITH a registered band reports exactly that band, at every size
  I2  a schedule WITHOUT one reports `impact * 0.5`, byte-identically
  I3  registering a band changes NO point, on any component, at any size
  I4  a resolved band's worst case is `point + quadrature(component bands)`
  I5  a lookup dated inside a CLOSED schedule's range stays UNRESOLVED when that
      schedule declares no band — today's knowledge is not applied backwards

PLANTS — each must go RED
==========================
  --plant-band-ignored     the registered band is dropped for `impact * 0.5`
  --plant-band-into-point  the band is added to the POINT, so a statement about
                           uncertainty silently becomes a charge
  --plant-band-on-closed   the closed v1 schedule is given the band, so a June
                           decision is re-priced with September's knowledge
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import cost_registry as cr                # noqa: E402
from adaptive_apex.execution import cost_surface as cs                 # noqa: E402

BANDED = cs.BANDED_COMPONENTS
AS_OF = dt.date(2026, 9, 26)
ROOT = "absent-for-the-gate"


def _expected_impact_point(sch, size_usd):
    """The point `price()` should return, under the CURRENT form.

    `G28 CP-IMPACT-FORM` (2026-10-02) retired
    `impact_coefficient * sqrt(size_usd/1000)`. **I3's invariant is unchanged**
    — *the point is untouched by a band registration* — and only this model of
    the expected point moves with the ruling. Re-pointed, never weakened.
    """
    return sch.impact_point_bps(size_usd)


def _legacy_impact_band(sch, size_usd):
    """What `price()` returned before `G15`: half the point, always."""
    return _expected_impact_point(sch, size_usd) * 0.5


def world(rng: random.Random) -> dict:
    base = rng.choice(list(cr.build_default_registry().schedules))
    s = cr.CostSchedule(**dict(base.__dict__))
    s.schedule_id = f"MC_{rng.randrange(10**6)}"
    s.instrument_id = f"MCB{rng.randrange(10**6)}-USD"
    s.effective_from = dt.date(2026, 1, 1)
    s.effective_to = None
    s.recorded_at = dt.date(2026, 1, 1)
    # `G28` (2026-10-02): a non-zero coefficient with NO measured profile is
    # now refused outright, so this gate — which is about the BAND, not the
    # form — registers the profile alongside whenever it sets a point. The
    # refused state is planted deliberately in `scripts/mc_impact_form.py`.
    s.impact_coefficient = rng.choice([0.0, 0.0, 0.25, 4.0])
    if s.impact_coefficient:
        s.impact_threshold_usd = rng.choice([0.0, 171.0, 15_213.0])
        top = s.impact_threshold_usd
        s.impact_profile = tuple(
            (top + n, s.impact_coefficient * f)
            for n, f in ((1_000.0, 0.1), (25_000.0, 0.5), (1e7, 1.0)))
    registered = rng.random() < 0.5
    s.impact_spread_bps = rng.choice([0.8952, 0.05, 12.0]) if registered else 0.0
    if registered:
        s.unmeasured_uncertainty = ()
        s.spread_spread_bps = rng.choice([0.0782, 0.0, 3.0])
        s.slippage_spread_bps = 0.0
    reg = cr.CostRegistry()
    reg.register(s)
    return {"schedule": s, "registry": reg, "registered": registered,
            "size_usd": 10 ** rng.uniform(1.0, 7.0),
            "share_price_usd": (50.0 if s.needs_share_price else None)}


def run(worlds: int, seed: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"registered": 0, "default": 0, "resolved": 0}

    for _ in range(worlds):
        w = world(rng)
        s, size = w["schedule"], w["size_usd"]
        parts = s.price("BUY", size, share_price_usd=w["share_price_usd"])
        got = parts["market_impact"].spread_bps
        point = parts["market_impact"].bps
        want_point = _expected_impact_point(s, size)

        # ---- I3: the point is untouched, always
        if point != want_point:
            fails["I3"].append((s.schedule_id, "impact point moved", point,
                                want_point))

        if w["registered"]:
            counted["registered"] += 1
            # ---- I1
            if got != s.impact_spread_bps:
                fails["I1"].append((s.schedule_id, got, s.impact_spread_bps))
        else:
            counted["default"] += 1
            # ---- I2: byte-identical to the old arithmetic
            if got != _legacy_impact_band(s, size):
                fails["I2"].append((s.schedule_id, got,
                                    _legacy_impact_band(s, size)))

        # ---- I4: the surface's worst case
        b = cs.surface(instrument_id=s.instrument_id, venue_id=s.venue,
                       account_class=s.account_class, side="BUY",
                       size_usd=size, as_of=AS_OF,
                       share_price_usd=w["share_price_usd"],
                       registry=w["registry"], fee_state_root=ROOT)
        if b.resolved:
            counted["resolved"] += 1
            sq = sum(parts[c].spread_bps ** 2 for c in BANDED if c in parts)
            if abs(b.worst_case_bps - (b.point_bps + math.sqrt(sq))) > 1e-9:
                fails["I4"].append((s.schedule_id, b.worst_case_bps))

    # ---- I5, once, against the REAL registry: June must stay unresolved
    june = cs.surface(instrument_id="BTC-USD", venue_id="kraken",
                      account_class="retail_spot", side="BUY", size_usd=10_000.0,
                      as_of=dt.date(2026, 6, 15), fee_state_root=ROOT)
    if june.estimate.schedule_version != "1":
        fails["I5"].append(("June did not resolve to v1",
                            june.estimate.schedule_version))
    elif june.resolved:
        fails["I5"].append(("a CLOSED period was given today's band",
                            june.width.bps))
    today = cs.surface(instrument_id="BTC-USD", venue_id="kraken",
                       account_class="retail_spot", side="BUY",
                       size_usd=10_000.0, as_of=AS_OF, fee_state_root=ROOT)
    if not today.resolved:
        fails["I5"].append(("today did NOT resolve — the band is not registered",))

    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-band-ignored", action="store_true")
    ap.add_argument("--plant-band-into-point", action="store_true")
    ap.add_argument("--plant-band-on-closed", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_band_ignored:
        planted.append("band-ignored")
        real = cr.CostSchedule.price

        def ignored(self, side, size_usd, share_price_usd=None):
            out = real(self, side, size_usd, share_price_usd=share_price_usd)
            imp = out["market_impact"]
            return {**out, "market_impact": cr.Amount(imp.bps, imp.bps * 0.5)}
        cr.CostSchedule.price = ignored
    if a.plant_band_into_point:
        planted.append("band-into-point")
        real = cr.CostSchedule.price

        def into_point(self, side, size_usd, share_price_usd=None):
            out = real(self, side, size_usd, share_price_usd=share_price_usd)
            imp = out["market_impact"]
            return {**out,
                    "market_impact": cr.Amount(imp.bps + imp.spread_bps, 0.0)}
        cr.CostSchedule.price = into_point
    if a.plant_band_on_closed:
        planted.append("band-on-closed")
        real_builder = cr.build_default_registry

        def with_closed_banded():
            reg = real_builder()
            for s in reg.schedules:
                if s.instrument_id == "BTC-USD" and s.version == "1":
                    s.impact_spread_bps = 0.8952
                    s.spread_spread_bps = 0.0782
                    s.unmeasured_uncertainty = ()
            return reg
        cr.build_default_registry = with_closed_banded
        cs.build_default_registry = with_closed_banded

    r = run(a.worlds, a.seed)
    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC cost band — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  {c['registered']} with a registered band, {c['default']} on the "
          f"default arithmetic, {c['resolved']} resolved surfaces")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")
    if c["registered"] == 0 or c["default"] == 0:
        print("  WARNING: only one branch drawn — the pass covers half the change")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
