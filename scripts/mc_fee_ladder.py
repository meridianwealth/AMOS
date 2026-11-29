r"""MC gate for `G25 CP-TIER-LADDER` — the rung resolution, over worlds it was
never written with in mind.

    python scripts/mc_fee_ladder.py [--worlds 4000] [--seed 20260928]
    python scripts/mc_fee_ladder.py --plant-return-newest-ladder
    python scripts/mc_fee_ladder.py --plant-ignore-staleness
    python scripts/mc_fee_ladder.py --plant-point-above-last-rung
    python scripts/mc_fee_ladder.py --plant-symmetric-band

WHY A GATE AND NOT ONLY TESTS
===============================
The live ledger holds **two** measurement dates and **one** 30-day volume, and the
committed ladder has **two** rungs. That sweeps almost none of the space the
resolution actually runs over: volumes either side of every threshold, staleness
from zero to well past the window, ladders of one to six rungs, and registered
rates anywhere on the span. A pass over the real data alone would be an
uncounted-trials pass, which is the thing the build method names.

So each world SYNTHESISES a ladder, a measurement ledger and a lookup date, writes
the ledger to a temporary directory in the shape `account_fee_state` reads, and
checks the invariants. **No world touches `data/health/`.**

THE INVARIANTS
================
  I1  **NEVER THE NEWEST.** A resolution at `known_by = D` uses no measurement
      dated after D — the defect `G07` closes and the one a consumer could undo.
  I2  **THE BOUND ALWAYS CONTAINS THE POINT**, and both ends are on the ladder:
      `floor <= low <= point <= high <= ceiling`. A band that excludes its own
      point is unreadable, and one that leaves the ladder is a fabrication.
  I3  **A POINT IS ONLY EVER A RUNG THE LADDER OR THE VENUE NAMED.** Every
      resolved point equals a committed rung's rate, the measured rate, or the
      declared rate. Never an interpolation, never an average.
  I4  **PAST THE WINDOW, NOTHING IS MEASURED.** Where the newest usable
      measurement is more than `max_staleness_days` before the lookup, the basis
      is `declared` — a volume from a window sharing no days with the priced one
      must not pick a rung.
  I5  **BITEMPORAL MONOTONICITY.** Adding a LATER measurement to the ledger never
      changes what an EARLIER date resolves to. This is the property that makes a
      past decision reproducible forever, and it is the one a caching or
      newest-wins edit silently breaks.

THE PLANTS, AND WHAT EACH PROVES
==================================
  --plant-return-newest-ladder   resolve on the newest row regardless of date.
                                 Must break I1 and I5.
  --plant-ignore-staleness       use the volume however old it is. Must break I4.
  --plant-point-above-last-rung  name the next cheaper rate above the last known
                                 rung instead of returning an interval. Must break
                                 I3 — it invents a rung the venue never stated.
  --plant-symmetric-band         make the band symmetric about the point by
                                 mirroring the wider side. Must break I2 by
                                 pushing an end off the ladder.

**A GATE WHOSE PLANTS ARE NEVER RUN IS A GATE NOBODY CHECKS**, so
`tests/test_fee_ladder.py::test_the_mc_gate_plants_fire` runs all four in-process
at a small world count on every suite run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import tempfile
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.execution import fee_ladder as fl              # noqa: E402
from adaptive_apex.execution.venue_fee_measure import (           # noqa: E402
    LEDGER_BASENAME,
)

#: **CAPTURED BEFORE ANY PLANT INSTALLS, and this is load-bearing.**
#: `--plant-point-above-last-rung` patches `FeeLadder.rung_for_volume`, which the
#: world builder ALSO used to compute each measured fee — so the planted rate
#: landed in the ledger too, entered I3's set of named rates, and the plant went
#: GREEN. **A plant that contaminates its own world cannot fire.** Found by running
#: it, not by reading it; the world must be built by the real function whatever the
#: plant does to the one under test.
_REAL_RUNG_FOR_VOLUME = fl.FeeLadder.rung_for_volume

VENUE = "synthvenue"
INSTRUMENT = "SYNTH-USD"
EPOCH = dt.date(2026, 1, 1)


# ─────────────────────────────────────────────────────────── world construction

def a_ladder(rng: random.Random) -> fl.FeeLadder:
    """A ladder of one to six rungs, descending in rate as volume rises."""
    n = rng.randint(1, 6)
    ceiling = round(rng.uniform(20.0, 120.0), 4)
    floor = round(ceiling * rng.uniform(0.01, 0.6), 4)
    # rates strictly descending from the ceiling toward (but not past) the floor
    rates = [ceiling]
    for i in range(1, n):
        span = ceiling - floor
        rates.append(round(ceiling - span * (i / n), 4))
    vols = [0.0] + sorted(round(rng.uniform(1.0, 5_000_000.0), 5)
                          for _ in range(n - 1))
    # a duplicated volume is a mis-registration the ladder refuses, so nudge
    for i in range(1, len(vols)):
        if vols[i] <= vols[i - 1]:
            vols[i] = vols[i - 1] + 1.0
    rungs = tuple(
        fl.LadderRung(from_volume=v, taker_bps=r,
                      maker_bps=round(r / 2, 4), basis="synthetic world")
        for v, r in zip(vols, rates))
    return fl.FeeLadder(
        venue=VENUE, account_class="synth", volume_currency="SYNTH",
        rungs=rungs, floor_taker_bps=floor, ceiling_taker_bps=ceiling,
        complete=rng.random() < 0.5,
        recorded_at=EPOCH, basis="synthetic world",
        max_staleness_days=rng.choice([7, 30, 90]))


def a_ledger(rng: random.Random, ladder: fl.FeeLadder, root: str) -> list:
    """Measurement rows in the shape `account_fee_state.rungs` reads.

    The measured rate is taken FROM the ladder for the drawn volume, so the
    contradiction check is not what these worlds exercise — the resolution is.
    """
    rows, dates = [], []
    for _ in range(rng.randint(0, 6)):
        day = EPOCH + dt.timedelta(days=rng.randint(0, 200))
        if day in dates:
            continue
        dates.append(day)
        vol = rng.choice([
            0.0,
            round(rng.uniform(0.0, 5_000_000.0), 5),
            ladder.rungs[rng.randrange(len(ladder.rungs))].from_volume,
        ])
        picked = _REAL_RUNG_FOR_VOLUME(ladder, vol)      # never the planted one
        rows.append({
            "source": "TradeVolume", "measured": True, "venue": VENUE,
            "instrument": INSTRUMENT, "run_on": day.isoformat(),
            "fee_bps": picked.taker_bps, "maker_fee_bps": picked.maker_bps,
            "volume_30d": vol, "volume_currency": "SYNTH",
            "tier_volume": picked.from_volume, "next_fee_bps": None,
            "next_volume": None, "venue_pair": "SYNTHUSD",
            "basis": "synthetic world",
        })
    rows.sort(key=lambda r: r["run_on"])
    with open(os.path.join(root, LEDGER_BASENAME), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return rows


# ───────────────────────────────────────────────────────────────── the plants

def install_plants(flags) -> None:
    real_resolve = fl.resolve_rung
    real_rung_for = fl.FeeLadder.rung_for_volume

    if flags.plant_return_newest_ladder:
        def newest(ladder, *, venue, instrument, known_by, declared_taker_bps,
                   root=None):
            from adaptive_apex.execution import account_fee_state as afs
            kw = {} if root is None else {"root": root}
            series = afs.rungs(venue, instrument, **kw)
            if not series:
                return real_resolve(ladder, venue=venue, instrument=instrument,
                                    known_by=known_by,
                                    declared_taker_bps=declared_taker_bps,
                                    root=root)
            r = series[-1]                       # THE DEFECT: newest, not dated
            picked = ladder.rung_for_volume(r.volume_30d)
            return fl.RungResolution(
                taker_bps=picked.taker_bps, point_bps=picked.taker_bps,
                low_bps=picked.taker_bps, high_bps=picked.taker_bps,
                basis=fl.BASIS_MEASURED, measured_on=r.measured_on,
                staleness_days=(known_by - r.measured_on).days,
                volume_30d=r.volume_30d, ladder_span_bps=ladder.span_bps,
                note="planted: newest row wins")
        fl.resolve_rung = newest

    if flags.plant_ignore_staleness:
        def forever(ladder, *, venue, instrument, known_by, declared_taker_bps,
                    root=None):
            wide = fl.FeeLadder(
                venue=ladder.venue, account_class=ladder.account_class,
                volume_currency=ladder.volume_currency, rungs=ladder.rungs,
                floor_taker_bps=ladder.floor_taker_bps,
                ceiling_taker_bps=ladder.ceiling_taker_bps,
                complete=ladder.complete, recorded_at=ladder.recorded_at,
                basis=ladder.basis, max_staleness_days=10**6)  # THE DEFECT
            return real_resolve(wide, venue=venue, instrument=instrument,
                                known_by=known_by,
                                declared_taker_bps=declared_taker_bps, root=root)
        fl.resolve_rung = forever

    if flags.plant_point_above_last_rung:
        def invent(self, volume):
            picked = real_rung_for(self, volume)
            if (not self.complete) and volume >= self.rungs[-1].from_volume:
                # THE DEFECT: name a cheaper rate the venue never stated
                return fl.LadderRung(
                    from_volume=self.rungs[-1].from_volume,
                    taker_bps=round((picked.taker_bps
                                     + self.floor_taker_bps) / 2, 6),
                    maker_bps=picked.maker_bps, basis="planted")
            return picked
        fl.FeeLadder.rung_for_volume = invent

    if flags.plant_symmetric_band:
        def symmetric(ladder, *, venue, instrument, known_by, declared_taker_bps,
                      root=None):
            r = real_resolve(ladder, venue=venue, instrument=instrument,
                             known_by=known_by,
                             declared_taker_bps=declared_taker_bps, root=root)
            half = max(r.point_bps - r.low_bps, r.high_bps - r.point_bps)
            return fl.RungResolution(                        # THE DEFECT
                taker_bps=r.taker_bps, point_bps=r.point_bps,
                low_bps=r.point_bps - half, high_bps=r.point_bps + half,
                basis=r.basis, measured_on=r.measured_on,
                staleness_days=r.staleness_days, volume_30d=r.volume_30d,
                ladder_span_bps=r.ladder_span_bps, note="planted: symmetric")
        fl.resolve_rung = symmetric


# ──────────────────────────────────────────────────────────────────── the sweep

def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20260928)
    ap.add_argument("--plant-return-newest-ladder", action="store_true")
    ap.add_argument("--plant-ignore-staleness", action="store_true")
    ap.add_argument("--plant-point-above-last-rung", action="store_true")
    ap.add_argument("--plant-symmetric-band", action="store_true")
    flags = ap.parse_args()
    install_plants(flags)

    rng = random.Random(flags.seed)
    fails = defaultdict(list)
    counted = defaultdict(int)

    with tempfile.TemporaryDirectory() as root:
        for w in range(flags.worlds):
            wid = f"MC_{rng.randrange(10**6)}"
            ladder = a_ladder(rng)
            rows = a_ledger(rng, ladder, root)
            known_by = EPOCH + dt.timedelta(days=rng.randint(0, 260))
            declared = round(rng.uniform(ladder.floor_taker_bps,
                                         ladder.ceiling_taker_bps), 4)

            try:
                r = fl.resolve_rung(ladder, venue=VENUE, instrument=INSTRUMENT,
                                    known_by=known_by,
                                    declared_taker_bps=declared, root=root)
            except fl.LadderContradiction:
                counted["contradiction"] += 1
                continue

            counted[r.basis] += 1
            if r.basis == fl.BASIS_MEASURED and r.volume_30d is not None                     and ladder.beyond_last_known(r.volume_30d):
                counted["above_last_rung"] += 1

            usable = [x for x in rows
                      if dt.date.fromisoformat(x["run_on"]) <= known_by]

            # ---- I1: never a measurement dated after the lookup
            if r.measured_on is not None and r.measured_on > known_by:
                fails["I1"].append((wid, str(r.measured_on), str(known_by)))

            # ---- I2: the bound contains the point and stays on the ladder
            if not (r.low_bps <= r.point_bps <= r.high_bps):
                fails["I2"].append((wid, r.low_bps, r.point_bps, r.high_bps))
            elif not (ladder.floor_taker_bps - 1e-9 <= r.low_bps
                      and r.high_bps <= ladder.ceiling_taker_bps + 1e-9):
                fails["I2"].append((wid, "off the ladder",
                                    r.low_bps, r.high_bps))

            # ---- I3: a point is a named rate, never an interpolation
            named = {rg.taker_bps for rg in ladder.rungs} | {declared}
            named |= {x["fee_bps"] for x in usable}
            if not any(abs(r.point_bps - n) <= 1e-9 for n in named):
                fails["I3"].append((wid, r.point_bps, sorted(named)[:4]))

            # ---- I4: past the window nothing is measured
            if usable:
                newest = max(dt.date.fromisoformat(x["run_on"]) for x in usable)
                if (known_by - newest).days > ladder.max_staleness_days \
                        and r.basis != fl.BASIS_DECLARED:
                    fails["I4"].append((wid, (known_by - newest).days,
                                        ladder.max_staleness_days, r.basis))
                    counted["past_window"] += 1

            # ---- I5: a later row never changes an earlier date's answer
            if usable and len(usable) < len(rows):
                earlier = max(dt.date.fromisoformat(x["run_on"]) for x in usable)
                trimmed = os.path.join(root, "trimmed")
                os.makedirs(trimmed, exist_ok=True)
                with open(os.path.join(trimmed, LEDGER_BASENAME), "w",
                          encoding="utf-8") as fh:
                    for x in usable:
                        fh.write(json.dumps(x) + "\n")
                try:
                    again = fl.resolve_rung(
                        ladder, venue=VENUE, instrument=INSTRUMENT,
                        known_by=earlier, declared_taker_bps=declared,
                        root=trimmed)
                    first = fl.resolve_rung(
                        ladder, venue=VENUE, instrument=INSTRUMENT,
                        known_by=earlier, declared_taker_bps=declared, root=root)
                    if (again.point_bps, again.low_bps, again.high_bps,
                            again.basis) != (first.point_bps, first.low_bps,
                                             first.high_bps, first.basis):
                        fails["I5"].append((wid, str(earlier),
                                            first.point_bps, again.point_bps))
                    counted["monotone_checked"] += 1
                except fl.LadderContradiction:
                    pass

    print(f"MC fee ladder — {flags.worlds} worlds, seed {flags.seed}")
    print(f"  {counted['measured']} measured, {counted['declared']} declared, "
          f"{counted['contradiction']} contradictions, "
          f"{counted['monotone_checked']} monotonicity pairs, "
          f"{counted['past_window']} past-window, "
          f"{counted['above_last_rung']} above the last known rung")
    if counted["above_last_rung"] == 0:
        # A branch no world reaches is a branch no invariant guards, and
        # `--plant-point-above-last-rung` lives entirely inside it. Reporting
        # PASS here would be the silent-zero this gate exists to refuse.
        print("  RED: no world reached the above-last-known-rung branch, so "
              "I3 cannot have tested it. Raise --worlds or widen the draw.")
        print()
        print("RED")
        return 1
    red = False
    for inv in ("I1", "I2", "I3", "I4", "I5"):
        bad = fails[inv]
        if bad:
            red = True
            print(f"  {inv}: FAIL ({len(bad)})")
            for row in bad[:3]:
                print(f"        {row}")
        else:
            print(f"  {inv}: PASS")
    print()
    print("RED" if red else "GREEN")
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
