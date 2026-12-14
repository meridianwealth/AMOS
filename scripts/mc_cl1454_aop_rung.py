r"""F269 / CL-1454 gate: the fee ladder prices the ruled Assets-on-Platform rung,
moves no other number, and still refuses every rate on neither route.

THE GAP (R3). `fee_ladder.FeeLadder` keyed every rung on 30-day volume alone, so
the act ruled in addenda 379 (USD 20,000 of plain fiat on Kraken, tier 3, taker
0.38%) and 1596 (currency USD) would have made every Kraken cost lookup raise
`LadderContradiction` (A15's arm C, `scripts/measure_f212_kraken_tier_route.py`).
The build adds `AopRung`, `FeeLadder.aop_rungs`, `aop_rung_stated` and the AoP
branch of `resolve_rung`'s R4 (a) check; the registry commits the ruled rung.

WHY A GATE AND NOT ONLY TESTS. The tests pin a handful of planted rows. The
space is (30-day volume x stated rates x staleness x the rung's commit date),
and a pass over a handful of points is an uncounted-trials pass. Every world
here runs through the SHIPPED `resolve_rung` on the SHIPPED committed ladder,
against an oracle written from the rule's own words, not from the code.

INVARIANTS (every world):
  I1  NON-REGRESSION: where the venue states the volume rung, or the ladder
      carries no AoP rung, the resolution is field-for-field the one the
      volume-only ladder (aop_rungs=()) gives. The build moves a number only
      where the venue stated the AoP rung.
  I2  REFUSAL KEPT: a stated rate on neither route (a random off-rung taker, or
      the AoP taker with a maker that is not the rung's) raises
      `LadderContradiction`, unless the 30-day volume is past the last known
      volume rung (the incomplete ladder's own, pre-existing case).
  I3  THE AoP ROUTE PRICES: the AoP rung stated at a volume under 2,500, known
      on or after the rung's commit and inside the 30-day window, resolves to
      38 with route `assets_on_platform`; a POINT on the measurement day, and
      on any later day a point whose HIGH side is the ladder's ceiling (AoP is
      assessed point-in-time, so it can lapse the next day).
  I4  BITEMPORAL: the AoP rung stated in a world known BEFORE the rung's commit
      raises, as it did before the build.
  I5  NEVER DEARER: an AoP resolution's point is below the volume rung's.
  I6  (CL-1456) THE VENUE'S OWN AoP VALUE IS READ: the AoP rate stated on a row
      whose `aop_usd` is under the rung's threshold raises.
  I7  (CL-1456) AN UNSURFACED AoP TIER IS NAMED, NEVER PRICED: a row stating the
      volume rate with `aop_usd` at or above a committed, known, cheaper AoP
      rung prices the stated rate exactly as the volume-only ladder does, and
      its note says "R-CL778 D4".

PLANTS (each must turn its invariant RED):
  --plant-no-aop          the ladder carries no AoP rung (HEAD's behaviour). I3 RED.
  --plant-taker-only      the rung is matched on taker alone. I2 RED.
  --plant-ignore-recorded the rung's commit date is not read. I4 RED.
  --plant-one-sided-stale a stale AoP point keeps high == point. I3 RED.
  --plant-ignore-aop-value the rows' `aop_usd` is never read. I6 and I7 RED.

Seeds: fixed [1454, 20261214]; fresh with --seed N (figures repeat exactly).
Run: py -3.14 scripts/mc_cl1454_aop_rung.py [--worlds N] [--seed N] [--plant-...] [--out PATH]
Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import random
import sys
import tempfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.execution import cost_registry as CR  # noqa: E402
from adaptive_apex.execution import fee_ladder as FL  # noqa: E402
from adaptive_apex.execution import venue_fee_measure as VFM  # noqa: E402

R24 = {
    "red": [
        "--plant-no-aop: the committed ladder carries no AoP rung (HEAD's "
        "behaviour). I3 RED - every AoP-stated world raises, which proves the "
        "price comes from the committed rung and not from the harness.",
        "--plant-taker-only: an AoP rung is matched on its taker rate alone. I2 "
        "RED - the AoP taker with a foreign maker prices, which proves the maker "
        "leg of the identification is load-bearing.",
        "--plant-ignore-recorded: the AoP rung's commit date is not read. I4 RED "
        "- a decision known before the rung was committed prices at it, which "
        "proves the bitemporal gate is the rung's own.",
        "--plant-one-sided-stale: a stale AoP resolution keeps high == point. I3 "
        "RED - the point-in-time lapse risk disappears from the worst case, "
        "which proves the high side is read.",
        "--plant-ignore-aop-value: the rows' aop_usd is dropped before "
        "resolution. I6 and I7 RED - an AoP rate under its threshold prices and "
        "an unsurfaced tier goes unnamed, which proves the CL-1456 value is read.",
    ],
    "green": [
        "the shipped resolve_rung on the shipped committed ladder "
        "(cost_registry.KRAKEN_SPOT_RETAIL_LADDER), 3,000 worlds per seed over "
        "30-day volume, stated rates, staleness 0-40 days and the rung's commit "
        "date; five invariants against an oracle written from the rule.",
    ],
    "same_path": (
        "Every world, healthy or planted, is one planted TradeVolume row in a "
        "temporary ledger resolved by fee_ladder.resolve_rung; a plant changes "
        "the ladder or patches one method, never the world."),
    "seeds": {
        "fixed": [1454, 20261214],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

LADDER = CR.KRAKEN_SPOT_RETAIL_LADDER
DECLARED = 80.0
AOP = LADDER.aop_rungs[0] if LADDER.aop_rungs else None
#: The worlds' calendar: 60 days either side of the AoP rung's commit date.
ANCHOR = AOP.recorded_at if AOP is not None else date(2026, 12, 14)


def _write(path, *, fee, maker, volume, on, aop_usd=None):
    row = {"source": "TradeVolume", "measured": True, "venue": "kraken",
           "instrument": "BTC-USD", "run_on": on.isoformat(), "fee_bps": fee,
           "maker_fee_bps": maker, "volume_30d": volume, "volume_currency": "ZUSD",
           "tier_volume": 0.0, "next_fee_bps": None, "next_volume": None,
           "venue_pair": "XXBTZUSD", "basis": "PLANTED by mc_cl1454_aop_rung"}
    if aop_usd is not None:
        row["aop_usd"] = aop_usd
    with open(os.path.join(path, VFM.LEDGER_BASENAME), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _call(ladder, root, known_by):
    try:
        return FL.resolve_rung(ladder, venue="kraken", instrument="BTC-USD",
                               known_by=known_by, declared_taker_bps=DECLARED,
                               root=root)
    except FL.LadderContradiction:
        return "RAISE"


def _draw_world(rng):
    kind = rng.choice(["volume", "aop", "aop_bad_maker", "off"])
    volume = rng.choice([rng.uniform(0, 2499.99), rng.uniform(2500, 12000),
                         18.34087, 0.0])
    measured_on = ANCHOR + timedelta(days=rng.randint(-60, 60))
    stale = rng.choice([0, 0, rng.randint(1, 30), rng.randint(31, 40)])
    vol_rung = LADDER.rung_for_volume(volume)
    if kind == "volume":
        fee, maker = vol_rung.taker_bps, vol_rung.maker_bps
    elif kind == "aop":
        fee, maker = AOP.taker_bps, AOP.maker_bps
    elif kind == "aop_bad_maker":
        fee, maker = AOP.taker_bps, rng.choice([10.0, 30.0, 40.0])
    else:
        on_ladder = {r.taker_bps for r in LADDER.rungs} | {AOP.taker_bps}
        while True:
            fee = round(rng.uniform(LADDER.floor_taker_bps,
                                    LADDER.ceiling_taker_bps), 1)
            if fee not in on_ladder:
                break
        maker = round(fee / 2.0, 1)
    aop_usd = rng.choice([None, None, round(rng.uniform(0, AOP.from_aop_usd - 1), 2),
                          round(rng.uniform(AOP.from_aop_usd, 60_000), 2)])
    return {"kind": kind, "volume": volume, "measured_on": measured_on,
            "known_by": measured_on + timedelta(days=stale), "stale": stale,
            "fee": fee, "maker": maker, "aop_usd": aop_usd}


def _oracle(w):
    """The rule, from its own words: what a world SHOULD read. Returns one of
    'OLD' (as the volume-only ladder), 'RAISE', ('AOP', is_point)."""
    beyond = w["volume"] >= LADDER.rungs[-1].from_volume
    if w["stale"] > LADDER.max_staleness_days:
        return "OLD"
    vol_taker = LADDER.rung_for_volume(w["volume"]).taker_bps
    if w["fee"] == vol_taker or beyond:
        named = (not beyond and w["aop_usd"] is not None
                 and w["aop_usd"] >= AOP.from_aop_usd
                 and w["known_by"] >= AOP.recorded_at
                 and AOP.taker_bps < w["fee"])
        return "OLD_NAMED" if named else "OLD"
    if (w["kind"] == "aop" and w["known_by"] >= AOP.recorded_at
            and AOP.taker_bps < vol_taker
            and (w["aop_usd"] is None or w["aop_usd"] >= AOP.from_aop_usd)):
        return ("AOP", w["stale"] == 0)
    return "RAISE"


def run(*, worlds, seed, plant):
    rng = random.Random(seed)
    ladder = LADDER
    restore = []
    if plant == "no-aop":
        ladder = dataclasses.replace(LADDER, aop_rungs=())
    elif plant == "taker-only":
        real = FL.FeeLadder.aop_rung_stated
        FL.FeeLadder.aop_rung_stated = (
            lambda self, t, m, *, known_by: real(self, t, None, known_by=known_by))
        restore.append(("aop_rung_stated", real))
    elif plant == "ignore-recorded":
        real = FL.FeeLadder.aop_rung_stated
        FL.FeeLadder.aop_rung_stated = (
            lambda self, t, m, *, known_by: real(self, t, m, known_by=date.max))
        restore.append(("aop_rung_stated", real))
    elif plant == "ignore-aop-value":
        from adaptive_apex.execution import account_fee_state as AFS
        real_as_of = AFS.rung_as_of
        AFS.rung_as_of = lambda *a, **k: dataclasses.replace(
            real_as_of(*a, **k), aop_usd=None)
        restore.append(("__afs__", real_as_of))
    old_ladder = dataclasses.replace(LADDER, aop_rungs=())
    breaches = {k: 0 for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7")}
    counts = {"OLD": 0, "OLD_NAMED": 0, "RAISE": 0, "AOP_point": 0,
              "AOP_stale": 0}
    first = {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(worlds):
                w = _draw_world(rng)
                _write(tmp, fee=w["fee"], maker=w["maker"], volume=w["volume"],
                       on=w["measured_on"], aop_usd=w["aop_usd"])
                got = _call(ladder, tmp, w["known_by"])
                if plant == "one-sided-stale" and not isinstance(got, str) \
                        and got.route == FL.ROUTE_AOP and not got.is_point:
                    got = dataclasses.replace(got, high_bps=got.point_bps)
                want = _oracle(w)

                def breach(inv, why):
                    breaches[inv] += 1
                    first.setdefault(inv, {"world": {k: str(v) for k, v in
                                                     w.items()}, "why": why})

                if want in ("OLD", "OLD_NAMED"):
                    counts[want] += 1
                    ref = _call(old_ladder, tmp, w["known_by"])
                    if want == "OLD" and got != ref:
                        breach("I1", f"got {got!r:.200} want {ref!r:.200}")
                    if want == "OLD_NAMED":
                        same = (not isinstance(got, str) and not isinstance(ref, str)
                                and dataclasses.replace(got, note="")
                                == dataclasses.replace(ref, note=""))
                        if not same or "R-CL778 D4" not in got.note:
                            breach("I7", f"got {got!r:.200}")
                elif want == "RAISE":
                    counts["RAISE"] += 1
                    if got != "RAISE":
                        inv = ("I4" if w["kind"] == "aop"
                               and w["known_by"] < AOP.recorded_at else
                               "I6" if w["kind"] == "aop"
                               and w["aop_usd"] is not None else "I2")
                        breach(inv, f"priced {getattr(got, 'point_bps', got)}")
                else:
                    _, is_point = want
                    counts["AOP_point" if is_point else "AOP_stale"] += 1
                    if got == "RAISE":
                        breach("I3", "raised on the AoP route")
                        continue
                    ok = (got.point_bps == AOP.taker_bps
                          and got.route == FL.ROUTE_AOP
                          and (got.is_point if is_point else
                               (got.high_bps == LADDER.ceiling_taker_bps
                                and got.low_bps == LADDER.floor_taker_bps)))
                    if not ok:
                        breach("I3", f"got point {got.point_bps} [{got.low_bps}, "
                                     f"{got.high_bps}] route {got.route}")
                    vol_taker = LADDER.rung_for_volume(w["volume"]).taker_bps
                    if not got.point_bps < vol_taker:
                        breach("I5", f"point {got.point_bps} vs volume {vol_taker}")
    finally:
        for name, fn in restore:
            if name == "__afs__":
                from adaptive_apex.execution import account_fee_state as AFS
                AFS.rung_as_of = fn
            else:
                setattr(FL.FeeLadder, name, fn)
    return {"seed": seed, "worlds": worlds, "plant": plant or None,
            "counts": counts, "breaches": breaches, "first_breach": first,
            "verdict": "GREEN" if not any(breaches.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=None)
    for p in ("no-aop", "taker-only", "ignore-recorded", "one-sided-stale",
              "ignore-aop-value"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if AOP is None:
        print("HARNESS: the committed ladder carries no AoP rung; nothing to gate")
        return 1
    plants = [p for p in ("no-aop", "taker-only", "ignore-recorded",
                          "one-sided-stale", "ignore-aop-value")
              if getattr(a, "plant_" + p.replace("-", "_"))]
    if len(plants) > 1:
        ap.error("one plant at a time")
    plant = plants[0] if plants else None
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    results = [run(worlds=a.worlds, seed=s, plant=plant) for s in seeds]
    for r in results:
        print(f"seed {r['seed']} plant {r['plant']} worlds {r['worlds']} "
              f"counts {r['counts']} breaches {r['breaches']} -> {r['verdict']}")
        for inv, d in r["first_breach"].items():
            print(f"  first {inv}: {d['why']}  world {d['world']}")
    verdict = "GREEN" if all(r["verdict"] == "GREEN" for r in results) else "RED"
    print(f"VERDICT {verdict}")
    if a.out:
        from adaptive_apex.governance import gate_report
        held = gate_report.write_record(
            json.dumps({"gate": "mc_cl1454_aop_rung", "R24": R24,
                        "results": results, "verdict": verdict},
                       indent=1, sort_keys=True, default=str) + "\n", a.out)
        print(f"record: {held}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
