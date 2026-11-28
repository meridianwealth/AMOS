r"""MC gate for F147 / CL-584: a family whose pre-registered grid has ONE point builds a station, and nothing a
pick could use gets through.

    py -3.14 scripts/mc_cl584_one_point_station.py [--worlds 240] [--seed 584] [--artifact PATH]

PRE-REGISTERED (fixed before the first run; research/R-CL584-one-point-station.md section 4):
  I1  S0 on every one-point world: the station over [point] with the vouch is net-equal (1e-12) to
      `run_specifications.single_returns` of that point, at the world's cost, and records exactly
      `station_doors.ONE_POINT_OMISSION`.
  I2  a pick is refused on EVERY world: one point of a larger registered grid raises `EnsembleMisuse`, with or
      without the vouch.
  I3  nothing else moves: on every multi-point world the station built with the vouch equals the one built without it.
  I4  forward round trip: on every one-point world the record passes `averaged_position.station_spec` and
      `station_positions` reproduces the judged p-bar path date for date.
  I5  the forward stage refuses the one-point statement on a grid with more than one point, on every world.
  I6  the real `nr7_close` grid builds with the vouch on every world.
  PLANTS (each must turn a clause RED):
    P1 vouch by length alone (`grid_omission` ignores `registered`) -> I2
    P2 no vouch reaches the ensemble (`grid_omission` returns {}) -> I1 and I6
    P3 the statement is silently dropped from the record (`Station.record` blanks `omitted`) -> I1

WORLDS: a seeded log-normal daily series per world (length 700 to 1,400 bars, drift -0.0004 to +0.0008, vol 0.6% to
3%), a cost drawn from {0, 2, 11, 40, 160} bps round trip, and a family drawn from every `GRIDS` family whose rule
runs on (date, close) rows; a family that raises on a plain series is skipped and counted. AMENDED after trial 1
(2026-11-10, stated): trial 1 crashed before any verdict on `low_vol`, a `GRIDS` family with no single-instrument
rule (`rs.SINGLE`); the draw is now over families in `rs.SINGLE`, which is where `station_doors.build` is called.
No clause or plant changed. No fill plan: the plan's
own pricing is pinned by tests/test_fill_convention.py and is identical on a one-member station by `priced`'s
construction. No clock, no live store. Exit 0 when every clause holds and every plant reads RED, 1 otherwise.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.run_specifications as rs                      # noqa: E402
from adaptive_apex.research import spec_ensemble as se       # noqa: E402
from adaptive_apex.research import station_doors as sd       # noqa: E402
from adaptive_apex.testing import averaged_position as ap    # noqa: E402
from adaptive_apex.testing import t0_parity as t0            # noqa: E402

COSTS = (0.0, 0.0002, 0.0011, 0.004, 0.016)


def _world(seed: int, k: int):
    rng = random.Random(seed * 1_000_003 + k)
    n = rng.randint(700, 1400)
    drift, vol = rng.uniform(-0.0004, 0.0008), rng.uniform(0.006, 0.03)
    px, s, day0 = 100.0, [], datetime.date(2012, 1, 2)
    for i in range(n):
        px *= math.exp(drift + rng.gauss(0.0, vol))
        s.append(((day0 + datetime.timedelta(days=i)).isoformat(), px))
    return s, rng.choice(COSTS), rng


def _runs(family, series, params):
    try:
        rs.single_returns({"X": series}, family, params, 0.0)
        return True
    except Exception:
        return False


def evaluate(worlds: int, seed: int, only=None) -> dict:
    """Every clause over worlds 0..worlds-1 of `seed` (or only the indices in
    `only`, a test seam). F22 / CL-699: run under `t0_parity.hermetic_aux`, so
    I4's forward reads the aux inputs the judged station read (none) and not
    the live panel of whatever tree the gate sits in; `families` records each
    world's drawn family, so a reader can see which worlds were aux-fed."""
    with t0.hermetic_aux():
        return _evaluate(worlds, seed, only)


def _evaluate(worlds: int, seed: int, only) -> dict:
    fams = sorted(rs.GRIDS)
    multi = [f for f in fams if len(rs.GRIDS[f][0]) > 1 and f in rs.SINGLE]
    bad = {c: 0 for c in ("I1", "I2", "I3", "I4", "I5", "I6")}
    seen = {c: 0 for c in bad}
    skipped = 0
    families = {}
    for k in range(worlds):
        s, cost, rng = _world(seed, k)
        labels = {d: "x" for d, _ in s}
        fam = rng.choice(multi)
        if only is not None and k not in only:
            continue
        families[k] = fam
        grid = [dict(p) for p in rs.GRIDS[fam][0]]
        point = dict(rs.GRIDS[fam][1])
        fn = rs.SINGLE[fam]
        if not _runs(fam, s, point):
            skipped += 1
            continue
        # I1 + I4: the family as if its registered grid were its one point
        seen["I1"] += 1
        seen["I4"] += 1
        try:
            b = sd.build(s, fn, [point], cost=cost, labels=labels, warmup=rs.WARMUP, registered=[point])
            ref = rs.single_returns({"X": s}, fam, point, cost)
            ok = (len(ref) == len(b.station.net)
                  and max((abs(x - y) for x, y in zip(ref, b.station.net)), default=0.0) <= 1e-12
                  and [list(o) for o in b.station.record()["omitted"]]
                  == [list(kv) for kv in sd.ONE_POINT_OMISSION.items()])
            if not ok:
                bad["I1"] += 1
            saved = rs.GRIDS[fam]
            rs.GRIDS[fam] = ([point], point)
            try:
                spec = ap.station_spec(fam, b.station.record())
                path = ap.station_positions(fam, spec, s)
                if [path.get(d) for d in b.station.dates] != list(b.station.positions):
                    bad["I4"] += 1
            except Exception:
                bad["I4"] += 1
            finally:
                rs.GRIDS[fam] = saved
            # I5: the same record against the real, larger grid
            seen["I5"] += 1
            keys = [sd.member_key(p) for p in grid]
            full = dict(b.station.record(), members=keys, bets=[[x] for x in keys])
            try:
                ap.station_spec(fam, full)
                bad["I5"] += 1
            except ap.StationUnreproducible:
                pass
        except Exception:
            bad["I1"] += 1
            bad["I4"] += 1
        # I2: a pick, with and without the vouch
        seen["I2"] += 1
        for reg in (grid, None):
            try:
                sd.build(s, fn, [point], cost=cost, labels=labels, warmup=rs.WARMUP, registered=reg)
                bad["I2"] += 1
                break
            except se.EnsembleMisuse:
                pass
        # I3: the whole grid, vouched or not
        seen["I3"] += 1
        a = sd.build(s, fn, grid, cost=cost, labels=labels, warmup=rs.WARMUP)
        c = sd.build(s, fn, grid, cost=cost, labels=labels, warmup=rs.WARMUP, registered=grid)
        if a.station != c.station:
            bad["I3"] += 1
        # I6: the real one-point family
        seen["I6"] += 1
        try:
            sd.build(s, rs.SINGLE["nr7_close"], list(rs.GRIDS["nr7_close"][0]), cost=cost, labels=labels,
                     warmup=rs.WARMUP, registered=rs.GRIDS["nr7_close"][0])
        except Exception:
            bad["I6"] += 1
    return {"bad": bad, "seen": seen, "skipped": skipped, "families": families,
            "green": all(v == 0 for v in bad.values()) and all(seen[c] > 0 for c in seen)}


def _plant(name):
    real_go, real_rec = sd.grid_omission, se.Station.record
    if name == "P1":
        sd.grid_omission = lambda grid, registered: (dict(sd.ONE_POINT_OMISSION) if len(grid) == 1 else {})
        expect = ("I2",)
    elif name == "P2":
        sd.grid_omission = lambda grid, registered: {}
        expect = ("I1", "I6")
    else:
        def rec(self):
            r = real_rec(self)
            r["omitted"] = []
            return r
        se.Station.record = rec
        expect = ("I1",)

    def undo():
        sd.grid_omission, se.Station.record = real_go, real_rec
    return expect, undo


def main() -> int:
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--worlds", type=int, default=240)
    ap_.add_argument("--seed", type=int, default=584)
    ap_.add_argument("--artifact", default=None)
    a = ap_.parse_args()
    if a.worlds < 20:
        print("misuse: fewer than 20 worlds")
        return 2
    out = {"shipped": evaluate(a.worlds, a.seed), "plants": {}}
    plants_ok = True
    for name in ("P1", "P2", "P3"):
        expect, undo = _plant(name)
        try:
            r = evaluate(max(a.worlds // 4, 20), a.seed + 1)
        finally:
            undo()
        red = all(r["bad"][c] > 0 for c in expect)
        out["plants"][name] = {"expect_red": expect, "bad": r["bad"], "read_red": red}
        plants_ok &= red
    green = out["shipped"]["green"] and plants_ok
    out["verdict"] = "GREEN" if green else "RED"
    print(json.dumps(out, indent=1))
    if a.artifact:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(out, indent=1), a.artifact)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
