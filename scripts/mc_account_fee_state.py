r"""MC gate for `G07 CP-FEE-STATE`: the rung we KNEW then, never the newest.

    python scripts/mc_account_fee_state.py [--worlds 2000] [--seed 20260926]
    python scripts/mc_account_fee_state.py --plant-return-newest
    python scripts/mc_account_fee_state.py --plant-include-unmeasured
    python scripts/mc_account_fee_state.py --plant-point-change-date

WHY THIS GATE IS NOT OPTIONAL HERE
====================================
**The live ledger cannot exercise the pin at all.** Measured 2026-09-26: every
measured rung in `data/health/venue_fee_measurements.jsonl` carries the SAME
`run_on`, because the fee arm only started producing rows that day (`G11`,
addendum 433). So `rung_as_of` returns the same row for every date that resolves,
`changes()` is empty, and a test over real data would pass **without ever
distinguishing "the rung we knew then" from "the newest rung"** — which is the
single property this row exists to provide.

That is the uncounted-trials pitfall in its purest form: the check would be
green, and green would mean nothing. This gate generates ledgers with many dates
and real rung moves.

INVARIANTS
============
  I1  `rung_as_of(known_by=D)` NEVER returns a rung measured after D
  I2  it returns the NEWEST eligible rung — not the oldest, and not the global
      newest, which is the live defect in `latest_measurements`
  I3  a date before the first measurement RAISES, and names the earliest date
      that does exist
  I4  an unmeasured row, a spread row and a row with no `fee_bps` are never
      rungs
  I5  every detected change's window CONTAINS the date the rate really moved,
      and both bounds are real measurement dates — never an interpolation

PLANTS — each must go RED
==========================
  --plant-return-newest        return the last rung regardless of `known_by`.
                               This is exactly what `latest_measurements` does
                               today, so the plant is the live behaviour.
  --plant-include-unmeasured   count refused rows as rungs, inventing a rate out
                               of a failure.
  --plant-point-change-date    collapse the uncertainty window to a single date,
                               which claims knowledge the ledger does not hold.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import account_fee_state as afs      # noqa: E402
from adaptive_apex.execution.venue_fee_measure import LEDGER_BASENAME  # noqa: E402

VENUE = "kraken"
INSTRUMENT = "BTC-USD"
#: Kraken's published standard-pair ladder, so the synthetic rungs are the shapes
#: the venue actually charges rather than arbitrary numbers.
LADDER = [(80.0, 40.0), (60.0, 30.0), (40.0, 20.0), (24.0, 14.0), (5.0, 0.0)]


def world(rng: random.Random, root: Path) -> dict:
    """A ledger with several measurement dates and, usually, a rung move."""
    n_dates = rng.randrange(2, 9)
    start = dt.date(2026, 1, 1) + dt.timedelta(days=rng.randrange(200))
    dates, d = [], start
    for _ in range(n_dates):
        d = d + dt.timedelta(days=rng.randrange(1, 40))
        dates.append(d)

    # a rung index per date, non-decreasing most of the time (volume accrues),
    # and occasionally stepping back (a volume window rolling off)
    idx, rung_at = 0, []
    for _ in dates:
        if rng.random() < 0.30:
            idx = max(0, min(len(LADDER) - 1,
                             idx + rng.choice([1, 1, 1, -1])))
        rung_at.append(idx)

    rows, truth = [], []
    for when, i in zip(dates, rung_at):
        taker, maker = LADDER[i]
        # spread rows and refusals interleaved — they must never become rungs
        if rng.random() < 0.4:
            rows.append({"run_on": when.isoformat(), "venue": VENUE,
                         "instrument": INSTRUMENT, "source": "public Ticker",
                         "measured": True, "median_spread_bps": 0.01})
        if rng.random() < 0.25:
            rows.append({"run_on": when.isoformat(), "venue": VENUE,
                         "instrument": INSTRUMENT, "source": "TradeVolume",
                         "measured": False,
                         "note": "pair not in the account's fee response"})
        rows.append({"run_on": when.isoformat(), "venue": VENUE,
                     "instrument": INSTRUMENT, "source": "TradeVolume",
                     "measured": True, "liquidity_role": "taker",
                     "fee_bps": taker, "maker_fee_bps": maker,
                     "volume_30d": round(rng.uniform(0, 5000), 3),
                     "volume_currency": "ZUSD",
                     "tier_volume": float(i * 2500),
                     "next_fee_bps": (LADDER[i + 1][0]
                                      if i + 1 < len(LADDER) else None),
                     "next_volume": float((i + 1) * 2500),
                     "venue_pair": "XXBTZUSD", "basis": "synthetic"})
        truth.append((when, taker, maker, float(i * 2500)))

    path = root / f"w{rng.randrange(10**9)}"
    path.mkdir()
    with open(path / LEDGER_BASENAME, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    return {"root": str(path), "dates": dates, "truth": truth}


def run(worlds: int, seed: int, tmp: Path) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"changes": 0, "refusals": 0, "queries": 0, "worlds_with_change": 0}

    for _ in range(worlds):
        w = world(rng, tmp)
        root, truth = w["root"], w["truth"]
        series = afs.rungs(VENUE, INSTRUMENT, root=root)

        # ---- I4: only measured TradeVolume rows are rungs
        if len(series) != len(truth):
            fails["I4"].append((len(series), len(truth)))
        for got, (when, taker, maker, tier) in zip(series, truth):
            if (got.measured_on, got.taker_bps, got.maker_bps,
                    got.tier_volume) != (when, taker, maker, tier):
                fails["I4"].append(("row mismatch", str(got.measured_on),
                                    got.taker_bps, taker))

        # ---- I1 / I2: probe dates across and around the series
        probes = [truth[0][0] - dt.timedelta(days=rng.randrange(1, 60))]
        for when, *_ in truth:
            probes.append(when)
            probes.append(when + dt.timedelta(days=rng.randrange(1, 30)))
        for known_by in probes:
            counted["queries"] += 1
            eligible = [t for t in truth if t[0] <= known_by]
            try:
                got = afs.rung_as_of(VENUE, INSTRUMENT, known_by=known_by,
                                     root=root)
            except afs.FeeRungAbsent as exc:
                if eligible:
                    fails["I2"].append(("refused although eligible existed",
                                        str(known_by), str(exc)[:70]))
                else:
                    counted["refusals"] += 1
                    if str(truth[0][0]) not in str(exc):
                        fails["I3"].append(("refusal did not name the earliest",
                                            str(exc)[:80]))
                continue
            if not eligible:
                fails["I3"].append(("returned a rung with none eligible",
                                    str(known_by), str(got.measured_on)))
                continue
            if got.measured_on > known_by:
                fails["I1"].append(("returned a FUTURE rung", str(known_by),
                                    str(got.measured_on)))
            want = eligible[-1]
            if (got.measured_on, got.taker_bps) != (want[0], want[1]):
                fails["I2"].append(("not the newest eligible", str(known_by),
                                    got.taker_bps, want[1]))

        # ---- I5: the change window contains the real move
        ch = afs.changes(VENUE, INSTRUMENT, root=root)
        real = [(truth[i][0], truth[i + 1][0])
                for i in range(len(truth) - 1)
                if (truth[i][1], truth[i][2], truth[i][3])
                != (truth[i + 1][1], truth[i + 1][2], truth[i + 1][3])]
        counted["changes"] += len(ch)
        counted["worlds_with_change"] += bool(real)
        if len(ch) != len(real):
            fails["I5"].append(("change count", len(ch), len(real)))
        measured_dates = {t[0] for t in truth}
        for c, (lo, hi) in zip(ch, real):
            if not (c.earliest_possible == lo and c.latest_possible == hi):
                fails["I5"].append(("window bounds", str(c.earliest_possible),
                                    str(c.latest_possible), str(lo), str(hi)))
            if (c.earliest_possible not in measured_dates
                    or c.latest_possible not in measured_dates):
                fails["I5"].append(("a bound is not a measurement date",
                                    str(c.earliest_possible)))
            if c.uncertainty_days <= 0:
                fails["I5"].append(("window collapsed to a point",
                                    c.uncertainty_days))

    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-return-newest", action="store_true")
    ap.add_argument("--plant-include-unmeasured", action="store_true")
    ap.add_argument("--plant-point-change-date", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_return_newest:
        planted.append("return-newest")

        def newest(venue, instrument, *, known_by, root=None):
            series = afs.rungs(venue, instrument, root=root)
            if not series:
                raise afs.FeeRungAbsent("none")
            return series[-1]                      # what latest_measurements does
        afs.rung_as_of = newest
    if a.plant_include_unmeasured:
        planted.append("include-unmeasured")
        real_rungs = afs.rungs

        def lax(venue, instrument, *, root=None):
            out = list(real_rungs(venue, instrument, root=root))
            for r in afs._ledger_rows(root):
                if r.get("source") == afs.FEE_SOURCE and not r.get("measured"):
                    out.append(afs.FeeRung(
                        venue=r["venue"], instrument=r["instrument"],
                        measured_on=afs._as_date(r["run_on"]), taker_bps=0.0,
                        maker_bps=0.0, volume_30d=None, volume_currency=None,
                        tier_volume=0.0, next_taker_bps=None, next_volume=None,
                        venue_pair=r.get("venue_pair"), basis="planted"))
            return sorted(out, key=lambda x: x.measured_on)
        afs.rungs = lax
    if a.plant_point_change_date:
        planted.append("point-change-date")
        real_changes = afs.changes

        def pointy(venue, instrument, *, root=None):
            import dataclasses
            return [dataclasses.replace(c, earliest_possible=c.latest_possible)
                    for c in real_changes(venue, instrument, root=root)]
        afs.changes = pointy

    with tempfile.TemporaryDirectory() as td:
        r = run(a.worlds, a.seed, Path(td))

    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC account fee state — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  {c['queries']} dated lookups, {c['refusals']} refusals, "
          f"{c['changes']} rung moves across {c['worlds_with_change']} worlds")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")
    if c["changes"] == 0:
        print("  WARNING: no rung ever moved — the pass says nothing about I5")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
