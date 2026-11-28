"""F216 / CL-777 wave 4 gate: the two long-side FX candidates are causal, the rise is the fall's exact mirror in DAY
units, the day-momentum rule never holds over a day's end and fires at the rate its k states, neither reads the refused
FX range, each cell fits the bench's tail, both are on the register, and the note's cost frontier IS the shipped cost door.

    py -3.14 scripts/mc_cl777_wave4.py [--seed N] [--plant leak|bars|overnight|nok|fxrange|fifteen|noentry|frontier]

Seeded random walks only: the gate reads no store and no return of a rule on a real series, so it cannot select on
edge. Research: `research/R-CL777-rule-programme-wave4.md`. Pre-registration:
`artifacts/rule_programme_wave4_2026-11-20/preregistration.md`.

DETERMINISM: every world is seeded by argument; no clock is read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_bench as rb  # noqa: E402
from adaptive_apex.research import rule_library as rl  # noqa: E402
from adaptive_apex.research import rule_programme as rp  # noqa: E402

R24 = {
    "red": ["--plant leak: a wave-4 rule that reads the next bar breaks I1",
            "--plant bars: the rise's window and hold read as BARS, not days, breaks I2",
            "--plant overnight: the day-momentum rule holding past the day's last bar breaks I3",
            "--plant nok: k ignored (any up move fires) breaks I4",
            "--plant fxrange: a wave-4 FX rule reading the bar range (refused, addenda 1083/1085) breaks I5",
            "--plant fifteen: FX 15m named, whose 63-day window outruns the 6,000-bar tail, breaks I5",
            "--plant noentry: a wave-4 candidate with no register entry breaks I6",
            "--plant frontier: the frontier constant without its square breaks I7"],
    "green": ["I1-I7 on the shipped wave-4 rules, register, bench tail and cost door, on the same seeded worlds"],
    "same_path": "each plant swaps exactly one shipped function, flag, entry or formula; worlds, seeds and checks are shared",
    "seeds": {"fixed": [20261120, 216], "fresh": "the run day's ordinal"},
}
WAVE4 = ("abnormal_rise_fx", "abnormal_day_momentum")
TAIL = 6000                     # scripts/run_rule_bench.py TAIL, the bench's newest bars
WARMUP = 252                    # the bench's warmup, rule_bench.positions' default
_STEP = {"1d": 1440, "8h": 480, "4h": 240, "1h": 60, "15m": 15}


def world(n: int, seed: int, interval: str, sd: float = 0.01):
    """A seeded Gaussian random walk with 24-hour stamps at `interval`."""
    import datetime as dt
    rng, px, t0, out = random.Random(seed), 100.0, dt.datetime(2020, 1, 1), []
    for k in range(n):
        px *= math.exp(rng.gauss(0.0, sd))
        out.append(((t0 + dt.timedelta(minutes=_STEP[interval] * k)).strftime("%Y-%m-%d %H:%M"), px))
    return out


def mirrored(s):
    """The same walk upside down: every log return's sign flipped, stamps kept."""
    base = s[0][1]
    return [(d, base * base / v) for d, v in s]


def _leaky(s, i, p, pos):
    return 1 if i + 1 < len(s) and s[i + 1][1] > s[i][1] else 0


def rise_fn(plant):
    if plant == "leak":
        return _leaky
    if plant == "bars":
        return lambda s, i, p, pos: rl.r_abnormal_rise_days(s, i, {**p, "interval": "1d"}, pos)
    return rl.r_abnormal_rise_days


def day_fn(plant):
    if plant == "leak":
        return _leaky
    if plant == "overnight":
        real = rl._next_bar_same_day

        def held_over(s, i, p, pos):
            rl._next_bar_same_day = lambda stamp, per: True
            try:
                return rl.r_abnormal_day_momentum(s, i, p, pos)
            finally:
                rl._next_bar_same_day = real
        return held_over
    if plant == "nok":
        return lambda s, i, p, pos: rl.r_abnormal_day_momentum(s, i, {**p, "k": -50.0}, pos)
    return rl.r_abnormal_day_momentum


def i1_causal(seed, plant):
    got = {}
    for fam, fn, ivs in (("abnormal_rise_fx", rise_fn(plant), ("1d", "4h")),
                         ("abnormal_day_momentum", day_fn(plant), ("4h", "1h"))):
        for iv in ivs:
            s = world(1400 if iv == "1d" else 3600, seed, iv)
            p = {**rl.CANDIDATES[fam].candidate, "interval": iv}
            got[f"{fam}|{iv}"] = rb.causal(fn, s, p, warmup=WARMUP, max_cuts=40)
    return all(g["moved"] == 0 and g["checked"] > 0 for g in got.values()), got


def i2_rise_mirrors_fall(seed, plant):
    """On the walk turned upside down the fall rule must hold exactly where the rise rule holds on the walk."""
    fn, out = rise_fn(plant), {}
    for iv, per in (("1d", 1), ("4h", 6), ("8h", 3)):
        s = world(1200 if iv == "1d" else 2400, seed + per, iv)
        p = {"n_days": 63, "k": 2.0, "hold_days": 1, "interval": iv}
        want = rb.positions(rl.r_abnormal_fall_days, mirrored(s), p, warmup=WARMUP + 63 * per)
        have = rb.positions(fn, s, p, warmup=WARMUP + 63 * per)
        out[iv] = {"differ": sum(a != b for a, b in zip(want, have)), "held": sum(have)}
    return all(v["differ"] == 0 and v["held"] > 0 for v in out.values()), out


def i3_flat_over_the_day_end(seed, plant):
    fn, out = day_fn(plant), {}
    for iv in ("8h", "4h", "1h"):
        s = world(4000, seed + _STEP[iv], iv)
        p = {"n_days": 63, "k": 2.0, "interval": iv}
        path = rb.positions(fn, s, p, warmup=WARMUP)
        over = sum(1 for k, held in enumerate(path[:-1])
                   if held and s[WARMUP + k][0][:10] != s[WARMUP + k + 1][0][:10])
        out[iv] = {"held_over_a_day_end": over, "held": sum(path)}
    return all(v["held_over_a_day_end"] == 0 and v["held"] > 0 for v in out.values()), out


def i4_event_rate(seed, plant):
    """At k 2.0 on a Gaussian walk a day's move SO FAR passes mean + 2 sd before its last bar on between 1.4% of days
    (the first five of six 4h bars alone: P(Z > 2 / sqrt(5/6))) and 4.6% (the reflection bound, twice 2.28%). The
    band [1.0%, 4.8%] is those two figures widened a priori for about 580 days' sampling noise."""
    s = world(6 * 650, seed, "4h", sd=0.004)
    p = {"n_days": 63, "k": 2.0, "interval": "4h"}
    path = rb.positions(day_fn(plant), s, p, warmup=6 * 70)
    entries = sum(1 for a, b in zip([0] + path, path) if b and not a)
    days = len(path) / 6
    rate = entries / days
    return 0.010 <= rate <= 0.048, {"entry_days_share": round(rate, 4), "days": round(days)}


def i5_no_range_and_tail_fits(plant):
    rules = {f: rl.CANDIDATES[f] for f in WAVE4}
    if plant == "fxrange":
        rules["abnormal_rise_fx"] = rules["abnormal_rise_fx"]._replace(needs_range=True)
    bad = [f for f, r in rules.items() if r.needs_range and "fx" in r.markets]
    need = {}
    for f, r in rules.items():
        ivs = r.intervals + (("15m",) if plant == "fifteen" and f == "abnormal_day_momentum" else ())
        for iv in ivs:
            days = max(g["n_days"] + g.get("hold_days", 1) for g in r.grid)
            need[f"{f}|{iv}"] = days * rl._BARS_PER_DAY[iv] + WARMUP + 1
    return not bad and all(v < TAIL for v in need.values()), {"fx_range_readers": bad, "bars_needed": need}


def i6_on_register(plant):
    prog = rp.load(REPO)
    entries = {c.family: c for c in prog.candidates if c.family}
    if plant == "noentry":
        entries.pop("abnormal_day_momentum", None)
    missing = [f for f in WAVE4 if f not in entries]
    wrong = [f for f in WAVE4 if f in entries and set(entries[f].intervals) - set(rl.CANDIDATES[f].intervals)]
    return not missing and not wrong, {"missing": missing, "register_cells_outside_library": wrong}


def i7_frontier_is_the_door(seed, plant):
    """The note closes cells on `trades a year <= c * mean hold in bars`, c = (vol / round trip)^2 / bars a year. That
    must be the shipped door, `rule_bench.cost_sharpe <= COST_SHARPE_LIMIT`, on every drawn rule."""
    rng, disagree, n = random.Random(seed), 0, 4000
    for _ in range(n):
        vol, rt_bps = rng.uniform(0.03, 1.2), rng.uniform(5.0, 250.0)
        bars_year, hold, f = rng.choice((264, 781, 1638, 6024, 24132)), rng.uniform(0.5, 400.0), rng.uniform(0.5, 300.0)
        exposure = f * hold / bars_year
        if exposure >= 1.0:
            continue
        ratio = vol / (rt_bps / 1e4)
        c = (ratio if plant == "frontier" else ratio ** 2) / bars_year
        cs = rb.cost_sharpe(f, rt_bps, vol, exposure)
        if abs(cs - rb.COST_SHARPE_LIMIT) < 1e-9:
            continue
        disagree += (cs <= rb.COST_SHARPE_LIMIT) != (f <= c * hold)
    return disagree == 0, {"draws": n, "disagree": disagree}


def run(seed, plant):
    checks = {"I1": i1_causal(seed, plant), "I2": i2_rise_mirrors_fall(seed, plant),
              "I3": i3_flat_over_the_day_end(seed, plant), "I4": i4_event_rate(seed, plant),
              "I5": i5_no_range_and_tail_fits(plant), "I6": i6_on_register(plant),
              "I7": i7_frontier_is_the_door(seed, plant)}
    return {k: v[0] for k, v in checks.items()}, {k: v[1] for k, v in checks.items()}


PLANTS = ["leak", "bars", "overnight", "nok", "fxrange", "fifteen", "noentry", "frontier"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ok, res = run(a.seed, a.plant)
    digest = hashlib.sha1(json.dumps(res, sort_keys=True, default=str).encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}  {json.dumps(res[k], default=str)[:240]}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)}; plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write and a.plant is None:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest, "result": res},
                                            indent=1, sort_keys=True, default=str),
                                 os.path.join(REPO, "artifacts", "rule_programme_wave4_2026-11-20",
                                              f"gate_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
