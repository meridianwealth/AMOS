"""CL-486 (F125-FORWARD-AUX-REPLAY) — the forward replay of a scoped, aux-fed
rule, measured against the creation judge on seeded worlds.

THE QUESTION. Does the tester's forward path — `averaged_position.forward_params`,
`t0_parity._rule_signals`, `station_positions`, and the runners'
`t0_parity.forward_input_block` — reproduce the positions the creation judge
scored, on every aux-fed family, as a point and as a station; refuse a stale
input instead of replaying it flat; and read no input the judge could not have
read on the day?

Each world is planted in a temporary root: an instrument's closes and own
volume, a crypto follower and its leader, a VIX path, and a peer set of
fourteen equities, all drawn from one seeded generator. The JUDGE path is the
creation loop's (`ScopeContext`, `register_sweep_series`, the gate's per-cell
volume, `apply_grid`, `station_doors.build`).

INVARIANTS
  I1  the forward POINT equals the judge's candidate signals, bar for bar, on
      every family in every world
  I2  the forward STATION equals the judge's station positions, bar for bar
  I3  an input cut STALE_DAYS + 1 calendar days or more before the series'
      newest bar BLOCKS the leg by name, and a current one blocks nothing
  I4  causality: the forward run on a prefix of the history (the peers' and the
      inputs' history cut at the same date) decides every date of the prefix
      as the full-history run does
  I5  every planted world trades: at least one bar in for every family
      (a gate over flat worlds would read GREEN on a flat forward)

PLANTS — each must turn its invariant RED
  --plant-unscoped     forward_params returns the library candidate (pre-fold)  -> I1, I2
  --plant-no-register  the forward registers no input (pre-fold)                -> I1, I2
  --plant-silent-stale the runners' block reads nothing                         -> I3
  --plant-leak         the lvrank membership is read one bar AHEAD              -> I4

R1: STALE_DAYS is the scope's own (7, chosen a priori in `family_scope`); the
world count 40 and the 700 bars are chosen a priori: 40 worlds x 4 families x 2
objects is 320 comparisons per seed, and 700 bars clear the longest window
(`vrp_timing` look 504 + 21) with room for two years of decisions.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import math
import os
import random
import sys
import tempfile
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.run_specifications as rs                          # noqa: E402
from adaptive_apex.research import family_scope as fs            # noqa: E402
from adaptive_apex.research import station_doors as sd           # noqa: E402
from adaptive_apex.testing import averaged_position as ap        # noqa: E402
from adaptive_apex.testing import t0_parity as t0                # noqa: E402

R24 = {
    "red": ["--plant-unscoped: forward_params returns the library's unscoped "
            "candidate, the pre-fold forward (I1, I2)",
            "--plant-no-register: the forward registers no aux input, the "
            "pre-fold forward (I1, I2)",
            "--plant-silent-stale: forward_input_block reads nothing, so a stale "
            "input replays flat (I3)",
            "--plant-leak: the low-volatility membership read one bar ahead (I4)"],
    "green": ["I1-I5 as built: 3 fixed seeds x 40 worlds x 4 families, point and "
              "station, 700 daily bars"],
    "same_path": "the shipped judge path (ScopeContext, register_sweep_series, "
                 "apply_grid, station_doors.build) and the shipped forward path "
                 "(forward_params, _rule_signals, station_positions, "
                 "forward_input_block) over the same planted root",
    "seeds": {"fixed": [486, 125, 1111], "fresh": "--seed, the run day"},
}

N_WORLDS = 40
N_BARS = 700
FAMILIES = ("volume_spike", "vrp_timing", "low_vol_rank", "lead_lag")
SYM, COIN = "SPUS.US", "PLANTCOIN-USD.CC"   # SYM: a VRP index by name, in a planted root


def _dates(n):
    out, d = [], date(2020, 1, 1)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _walk(rng, dates, vol, p0):
    out, p = [], p0
    for d in dates:
        p *= math.exp(rng.gauss(0.0003, vol))
        out.append((d, p))
    return out


def _csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def _cache(root, sym, kind):
    return os.path.join(root, "data", "cache", f"{fs._stem(sym)}_{kind}.csv")


def plant_world(rng, root):
    dates = _dates(N_BARS)
    w = {"root": root, "dates": dates}
    # in the bottom quintile of its peers (PEER00 is 0.002): a ranked
    # instrument that never ranks low makes I5 read the GENERATOR, not the code
    # (the first run drew 0.002-0.004 and 13 of 160 worlds never traded)
    w["px"] = _walk(rng, dates, rng.uniform(0.0010, 0.0019), 100.0)
    _csv(_cache(root, SYM, "daily"), ["date", "close"],
         [(d, f"{v:.6f}") for d, v in w["px"]])
    spike = rng.uniform(0.03, 0.08)
    w["vol"] = {d: 1e6 * (4.0 if rng.random() < spike else 1.0)
                * (0.8 + 0.4 * rng.random()) for d in dates}
    _csv(_cache(root, SYM, "ohlcv"), ["date", "volume"],
         [(d, f"{v:.1f}") for d, v in w["vol"].items()])
    w["lead"] = _walk(rng, dates, 0.03, 30000.0)
    _csv(_cache(root, fs.LEADER, "daily"), ["date", "close"],
         [(d, f"{v:.6f}") for d, v in w["lead"]])
    w["coin"] = _walk(rng, dates, 0.04, 1.0)
    _csv(_cache(root, COIN, "daily"), ["date", "close"],
         [(d, f"{v:.6f}") for d, v in w["coin"]])
    peers = []
    for k in range(13):
        p = f"PEER{k:02d}.US"
        _csv(_cache(root, p, "daily"), ["date", "close"],
             [(d, f"{v:.6f}") for d, v in
              _walk(rng, dates, 0.002 + 0.0015 * k, 50.0 + k)])
        peers.append(p)
    w["peers"] = tuple(sorted(peers + [SYM]))
    phase = rng.uniform(0, 6.28)
    w["vix"] = {d: 15.0 + 12.0 * abs(math.sin(phase + i / rng.uniform(25, 60)))
                for i, d in enumerate(dates)}
    w["store"] = {"_planted": {}, "vol.SPY": {d: 1e8 for d in dates},
                  "px.BTC-USD": dict(w["lead"])}
    return w


@contextlib.contextmanager
def installed(w, vix=None):
    """The world's sources, installed where the shipped code reads them."""
    saved = (rs._AUX, rs._AUX_STAMP, t0.AUX_ROOT, fs.live_vix, fs.forward_peers)
    rs._AUX = {k: dict(v) for k, v in w["store"].items()}
    rs._AUX_STAMP = ()
    rs._VRP_CACHE.clear()
    t0.AUX_ROOT = w["root"]
    v = w["vix"] if vix is None else vix
    fs.live_vix = lambda r=None: dict(v)
    fs.forward_peers = lambda r: w["peers"]
    try:
        yield
    finally:
        (rs._AUX, rs._AUX_STAMP, t0.AUX_ROOT, fs.live_vix, fs.forward_peers) = saved
        rs._VRP_CACHE.clear()
        for fam in list(fs._PRISTINE):
            fs.apply_grid(rs, fam, None)


def judge(w, family):
    sym, series = (COIN, w["coin"]) if family == "lead_lag" else (SYM, w["px"])
    with installed(w):
        ctx = fs.ScopeContext(root=w["root"], pass_equities=w["peers"],
                              aux=rs.load_aux(), vix=fs.live_vix(w["root"]))
        fs.register_sweep_series(rs, ctx)
        if family == "volume_spike":
            rs.register_aux(f"vol.{sym}", ctx.volume(sym))
        scope = ctx.decide(family, sym, "1d", series[-1][0])
        if not scope.applies:
            raise AssertionError(f"{family}: planted cell out of scope: {scope.reason}")
        fs.apply_grid(rs, family, scope.params)
        point = t0._rule_signals(family, dict(rs.GRIDS[family][1]), series)
        built = sd.build(series, rs.SINGLE[family], list(rs.GRIDS[family][0]),
                         cost=0.0, labels={d: "x" for d, _ in series},
                         warmup=rs.WARMUP)
        station = dict(zip([series[i][0] for i in range(rs.WARMUP, len(series))],
                           built.station.positions))
    return sym, series, point, built.station.record(), station


def forward(w, family, sym, series, obj, plant):
    with installed(w), _plants(plant):
        strat = {"family": family, "instrument": sym, "interval": "1d"}
        params = ap.forward_params(strat)
        point = t0._rule_signals(family, params, series)
        try:
            spec = ap.forward_params(dict(strat, judged_object=obj))
            station = ap.station_positions(family, spec, series)
        except ap.StationUnreproducible:
            station = None
    return point, station


@contextlib.contextmanager
def _plants(plant):
    saved = (ap.forward_params, t0._register_inputs, t0.forward_input_block,
             fs.low_vol_membership)
    if plant == "unscoped":
        def unscoped(s):
            if s.get("judged_object"):
                return ap.station_spec(s["family"], s["judged_object"])
            return rs.GRIDS[s["family"]][1]
        ap.forward_params = unscoped
    elif plant == "no-register":
        t0._register_inputs = lambda family, params: {}
    elif plant == "silent-stale":
        t0.forward_input_block = lambda family, params, series: None
    elif plant == "leak":
        real = saved[3]

        def ahead(series, *, n, q):
            m = real(series, n=n, q=q)
            out = {}
            for sym, dm in m.items():
                ks = sorted(dm)
                out[sym] = {ks[i]: dm[ks[i + 1]] for i in range(len(ks) - 1)}
            return out
        fs.low_vol_membership = ahead
    try:
        yield
    finally:
        (ap.forward_params, t0._register_inputs, t0.forward_input_block,
         fs.low_vol_membership) = saved


def check_world(w, plant):
    out = {"I1": [], "I2": [], "I3": [], "I4": [], "I5": []}
    for fam in FAMILIES:
        sym, series, point, obj, station = judge(w, fam)
        if sum(point.values()) == 0 or not any(v > 0 for v in station.values()):
            out["I5"].append(f"{fam}: the planted world never trades")
        fp, fstn = forward(w, fam, sym, series, obj, plant)
        nd = sum(1 for d in point if fp.get(d) != point[d])
        if nd:
            out["I1"].append(f"{fam} point: {nd} of {len(point)} bars differ")
        if fstn is None:
            out["I2"].append(f"{fam} station: refused (StationUnreproducible)")
        else:
            nd = sum(1 for d in station if abs(fstn.get(d, -1.0) - station[d]) > 1e-12)
            if nd:
                out["I2"].append(f"{fam} station: {nd} of {len(station)} bars differ")
    # I3 — freshness: a VIX cut STALE_DAYS+1 calendar days before the last bar
    last = date.fromisoformat(w["px"][-1][0])
    edge = (last - timedelta(days=fs.STALE_DAYS + 1)).isoformat()
    cut = {d: v for d, v in w["vix"].items() if d <= edge}
    with installed(w, vix=cut), _plants(plant):
        p = ap.forward_params({"family": "vrp_timing", "instrument": SYM})
        why = t0.forward_input_block("vrp_timing", p, w["px"])
    if not (why and "stale" in why):
        out["I3"].append(f"stale vix (last {max(cut)}, series to {last}) not blocked")
    with installed(w), _plants(plant):
        p = ap.forward_params({"family": "vrp_timing", "instrument": SYM})
        if t0.forward_input_block("vrp_timing", p, w["px"]):
            out["I3"].append("a current vix was blocked")
    # I4 — causality on the ranking, read at the DECISIONS: for each of the
    # last eight month turns c, the ranked instrument's own history after c is
    # given a jump (the future), and no decision at or before c may move. A
    # rank read even one bar ahead sees the jump on c's own decision.
    with installed(w), _plants(plant):
        p = ap.forward_params({"family": "low_vol_rank", "instrument": SYM})
        base = t0._rule_signals("low_vol_rank", p, w["px"])
    turns = [w["px"][i][0] for i in range(len(w["px"]) - 180, len(w["px"]) - 1)
             if w["px"][i][0][:7] != w["px"][i - 1][0][:7]][-8:]
    moved = []
    for c in turns:
        with tempfile.TemporaryDirectory() as td:
            for name in os.listdir(os.path.join(w["root"], "data", "cache")):
                src = os.path.join(w["root"], "data", "cache", name)
                with open(src, encoding="utf-8") as fh:
                    rows = [r.split(",") for r in fh.read().splitlines()]
                if name == f"{fs._stem(SYM)}_daily.csv":
                    rows = [rows[0]] + [[d, f"{float(v) * (1.6 if d > c else 1.0):.6f}"]
                                        for d, v in rows[1:]]
                _csv(os.path.join(td, "data", "cache", name), rows[0], rows[1:])
            with installed(dict(w, root=td)), _plants(plant):
                pert = t0._rule_signals("low_vol_rank", p, w["px"])
        moved += [d for d in base if d <= c and pert.get(d) != base[d]]
    if moved:
        out["I4"].append(f"low_vol_rank: {len(moved)} decision(s) at or before a "
                         f"cut moved when only the future moved (first {moved[0]})")
    return out


def run(seed, plant, worlds=N_WORLDS):
    rng = random.Random(seed)
    tally = {k: 0 for k in ("I1", "I2", "I3", "I4", "I5")}
    first = {}
    for _ in range(worlds):
        with tempfile.TemporaryDirectory() as td:
            res = check_world(plant_world(rng, td), plant)
        for k, v in res.items():
            if v:
                tally[k] += 1
                first.setdefault(k, v[0])
    return tally, first


EXPECT = {"unscoped": ("I1", "I2"), "no-register": ("I1", "I2"),
          "silent-stale": ("I3",), "leak": ("I4",)}


def main(argv=None):
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--seed", type=int, default=None)
    ap_.add_argument("--worlds", type=int, default=N_WORLDS)
    for pl in EXPECT:
        ap_.add_argument(f"--plant-{pl}", action="store_true")
    ap_.add_argument("--out", default=None)
    a = ap_.parse_args(argv)
    chosen = [pl for pl in EXPECT if getattr(a, "plant_" + pl.replace("-", "_"))]
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    report = {"healthy": {}, "plants": {}}
    green = True
    for s in seeds:
        tally, first = run(s, None, a.worlds)
        report["healthy"][s] = {"failing_worlds": tally, "first": first}
        if any(tally.values()):
            green = False
    plants_run, plants_red = 0, 0
    for pl in (chosen or list(EXPECT)):
        tally, first = run(seeds[0], pl, max(4, a.worlds // 10))
        plants_run += 1
        red = all(tally[k] > 0 for k in EXPECT[pl])
        plants_red += red
        report["plants"][pl] = {"failing_worlds": tally, "first": first,
                                "red_as_expected": red}
    ok = green and plants_red == plants_run
    report["verdict"] = (("GREEN" if ok else "RED") +
                         f": healthy {'clean' if green else 'FAILING'} on seeds {seeds}"
                         f" x {a.worlds} worlds; {plants_red} of {plants_run} plants RED"
                         " on their invariants")
    print(json.dumps(report, indent=2, default=str))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(report, indent=2, default=str), a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
