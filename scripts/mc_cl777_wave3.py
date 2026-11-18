"""F142 / CL-777 wave 3 gate: the two day-unit candidates are causal, read their window and hold in DAYS at every bar
size, fire at the rate their k states, stay off the refused FX range, fit the bench's tail, and are on the register.

    py -3.14 scripts/mc_cl777_wave3.py [--seed N] [--plant leak|bars|nok|fxrange|fifteen|noentry]

Seeded random walks only: the gate reads no store and no return of a rule on a real series, so it cannot select on
edge. Research: `research/R-CL777-rule-programme-wave3.md`. Pre-registration:
`artifacts/rule_programme_wave3_2026-11-18/preregistration.md` (d1ade388).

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
    "red": ["--plant leak: a wave-3 rule that reads the next bar breaks I1",
            "--plant bars: the window and hold read as BARS, not days, breaks I2",
            "--plant nok: k ignored (any fall fires) breaks I3",
            "--plant fxrange: a wave-3 FX rule reading the bar range (refused, addenda 1083/1085) breaks I4",
            "--plant fifteen: FX 15m named, whose 63-day window outruns the 6,000-bar tail, breaks I5",
            "--plant noentry: a wave-3 candidate with no register entry breaks I6"],
    "green": ["I1-I6 on the shipped wave-3 rules, register and bench tail, on the same seeded worlds"],
    "same_path": "each plant swaps exactly one shipped function, flag or entry; worlds, seeds and checks are shared",
    "seeds": {"fixed": [20261118, 777], "fresh": "the run day's ordinal"},
}
WAVE3 = ("abnormal_fall_fx", "abnormal_fall_subday")
TAIL = 6000                     # scripts/run_rule_bench.py TAIL, the bench's newest bars
WARMUP = 252                    # the bench's warmup, rule_bench.positions' default


def world(n: int, seed: int, interval: str):
    """A seeded Gaussian random walk with 24-hour stamps at `interval`."""
    import datetime as dt
    step = {"1d": 1440, "8h": 480, "4h": 240}[interval]
    rng, px, t0, out = random.Random(seed), 100.0, dt.datetime(2020, 1, 1), []
    for k in range(n):
        px *= math.exp(rng.gauss(0.0, 0.01))
        out.append(((t0 + dt.timedelta(minutes=step * k)).strftime("%Y-%m-%d %H:%M"), px))
    return out


def rule_fn(plant):
    if plant == "leak":
        def leaky(s, i, p, pos):
            return 1 if i + 1 < len(s) and s[i + 1][1] < s[i][1] else 0
        return leaky
    if plant == "bars":
        return lambda s, i, p, pos: rl.r_abnormal_drop(s, i, {"n": p["n_days"], "k": p["k"], "hold": p["hold_days"]}, pos)
    if plant == "nok":
        return lambda s, i, p, pos: rl.r_abnormal_fall_days(s, i, {**p, "k": -50.0}, pos)
    return rl.r_abnormal_fall_days


def i1_causal(seed, fn):
    got = {}
    for iv in ("1d", "4h"):
        s = world(1400, seed, iv)
        p = {**rl.CANDIDATES["abnormal_fall_fx"].candidate, "interval": iv}
        got[iv] = rb.causal(fn, s, p, warmup=WARMUP, max_cuts=40)
    return all(g["moved"] == 0 and g["checked"] > 0 for g in got.values()), got


def i2_day_units(seed, fn):
    out = {}
    for iv, per in (("1d", 1), ("4h", 6), ("8h", 3)):
        s = world(1200 if iv == "1d" else 2400, seed + per, iv)
        p = {"n_days": 63, "k": 2.0, "hold_days": 1, "interval": iv}
        want = rb.positions(rl.r_abnormal_drop, s, {"n": 63 * per, "k": 2.0, "hold": per}, warmup=WARMUP + 63 * per)
        have = rb.positions(fn, s, p, warmup=WARMUP + 63 * per)
        out[iv] = sum(a != b for a, b in zip(want, have))
    return all(v == 0 for v in out.values()), out


def i3_event_rate(seed, fn):
    """At k 2.0 a Gaussian bar falls below mean - 2 sd on 2.28% of bars; the share of bars that START a hold must sit
    in [1.5%, 3.2%] at 1d (hold one bar), a band chosen a priori around that figure for 2,800 bars' sampling noise."""
    s = world(3000, seed, "1d")
    p = {"n_days": 63, "k": 2.0, "hold_days": 1, "interval": "1d"}
    path = rb.positions(fn, s, p, warmup=WARMUP)
    entries = sum(1 for a, b in zip(path, path[1:]) if b and not a)
    rate = entries / max(1, len(path))
    return 0.015 <= rate <= 0.032, {"entry_rate": round(rate, 4), "bars": len(path)}


def i4_no_fx_range(plant):
    rules = {f: rl.CANDIDATES[f] for f in WAVE3}
    if plant == "fxrange":
        rules["abnormal_fall_fx"] = rules["abnormal_fall_fx"]._replace(needs_range=True)
    bad = [f for f, r in rules.items() if r.needs_range and "fx" in r.markets]
    return not bad, {"fx_range_readers": bad}


def i5_tail_fits(plant):
    per_day = rl._BARS_PER_DAY
    out = {}
    for f in WAVE3:
        r = rl.CANDIDATES[f]
        ivs = r.intervals + (("15m",) if plant == "fifteen" and f == "abnormal_fall_fx" else ())
        for iv in ivs:
            need = max(g["n_days"] + g["hold_days"] for g in r.grid) * per_day[iv] + WARMUP + 1
            out[f"{f}|{iv}"] = need
    return all(v < TAIL for v in out.values()), out


def i6_on_register(plant):
    prog = rp.load(REPO)
    entries = {c.family: c for c in prog.candidates if c.family}
    if plant == "noentry":
        entries.pop("abnormal_fall_subday", None)
    missing = [f for f in WAVE3 if f not in entries]
    wrong = [f for f in WAVE3 if f in entries and set(entries[f].intervals) - set(rl.CANDIDATES[f].intervals)]
    return not missing and not wrong, {"missing": missing, "register_cells_outside_library": wrong}


def run(seed, plant):
    fn = rule_fn(plant)
    checks = {"I1": i1_causal(seed, fn), "I2": i2_day_units(seed, fn), "I3": i3_event_rate(seed, fn),
              "I4": i4_no_fx_range(plant), "I5": i5_tail_fits(plant), "I6": i6_on_register(plant)}
    return {k: v[0] for k, v in checks.items()}, {k: v[1] for k, v in checks.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", choices=["leak", "bars", "nok", "fxrange", "fifteen", "noentry"])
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
                                 os.path.join(REPO, "artifacts", "rule_programme_wave3_2026-11-18",
                                              f"gate_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
