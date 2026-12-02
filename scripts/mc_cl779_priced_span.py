"""CL-779 / G39 gate: the priced-span rule of R-CL779-1, recommendation 3, against brute force and five plants.

Pre-registered in research/R-CL779-priceable-span.md section 4 (committed before this file). This file
carries its OWN copy of the rule (it may not import the build). No clock inside the rule; the fresh seed is
the run's own hour, printed. Run: py -3.14 scripts/mc_cl779_priced_span.py [--worlds N] [--json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import inspect
import json
import random
import sys

R24 = {
    "row": "CL-779",
    "prereg": "research/R-CL779-priceable-span.md section 4",
    "seeds": {"fixed": 779, "fixed2": 20261202, "fresh": "YYYYMMDDHH of the run, printed"},
    "worlds_per_seed": 2000,
    "green_tolerance": 0,
    "plant_catch_min": 0.99,
    "plants": ["P1_calendar_share", "P2_strict_after", "P3_hindsight_recorded_at",
               "P4_absent_read_as_priced", "P5_alias_not_followed"],
}

SUFFIX = ".CC"   # testing.cost_dial.CRYPTO_VENDOR_SUFFIX, read 2026-12-02


class S:
    __slots__ = ("instrument_id", "effective_from", "recorded_at")

    def __init__(self, i, e, r):
        self.instrument_id, self.effective_from, self.recorded_at = i, e, r


def _cands(schedules, instrument, alias=True):
    exact = [s for s in schedules if s.instrument_id == instrument]
    if exact or not alias:
        return exact
    if instrument.upper().endswith(SUFFIX):
        bare = instrument[: -len(SUFFIX)]
        return [s for s in schedules if s.instrument_id == bare]
    return []


def rule(dates, schedules, instrument, as_of):
    """The pre-registered rule. Takes no cost and returns no cost."""
    c = [s for s in _cands(schedules, instrument) if s.recorded_at <= as_of]
    reg_from = min((s.effective_from for s in c), default=None)
    avail = len(dates)
    priced = 0 if reg_from is None else sum(1 for d in dates if d >= reg_from)
    return {"registered_from": reg_from, "available_bars": avail, "priced_bars": priced,
            "priced_share": (priced / avail) if avail else None}


def brute(dates, schedules, instrument, as_of):
    """Bar by bar: is any matching schedule, known by as_of, effective on or before this bar's date?"""
    priced = 0
    for d in dates:
        hit = False
        for s in schedules:
            name_ok = s.instrument_id == instrument or (
                not any(x.instrument_id == instrument for x in schedules)
                and instrument.upper().endswith(SUFFIX) and s.instrument_id == instrument[:-len(SUFFIX)])
            if name_ok and s.recorded_at <= as_of and s.effective_from <= d:
                hit = True
                break
        priced += hit
    return priced


def plant(name, dates, schedules, instrument, as_of):
    if name == "P1_calendar_share":
        r = rule(dates, schedules, instrument, as_of)
        if r["registered_from"] is None or not dates:
            return r["priced_bars"]
        f, l = dates[0], dates[-1]
        span = max((l - f).days, 1)
        share = max((l - max(f, r["registered_from"])).days, 0) / span if l >= r["registered_from"] else 0
        return round(share * len(dates))
    if name == "P2_strict_after":
        c = [s for s in _cands(schedules, instrument) if s.recorded_at <= as_of]
        rf = min((s.effective_from for s in c), default=None)
        return 0 if rf is None else sum(1 for d in dates if d > rf)
    if name == "P3_hindsight_recorded_at":
        c = _cands(schedules, instrument)
        rf = min((s.effective_from for s in c), default=None)
        return 0 if rf is None else sum(1 for d in dates if d >= rf)
    if name == "P4_absent_read_as_priced":
        r = rule(dates, schedules, instrument, as_of)
        return len(dates) if r["registered_from"] is None else r["priced_bars"]
    if name == "P5_alias_not_followed":
        c = [s for s in _cands(schedules, instrument, alias=False) if s.recorded_at <= as_of]
        rf = min((s.effective_from for s in c), default=None)
        return 0 if rf is None else sum(1 for d in dates if d >= rf)
    raise ValueError(name)


def _day(rng, lo, hi):
    return lo + dt.timedelta(days=rng.randrange((hi - lo).days + 1))


def world(rng, kind):
    """A world shaped so the plant under test CAN differ (a GREEN world is unconstrained)."""
    as_of = _day(rng, dt.date(2026, 6, 1), dt.date(2026, 12, 1))
    alias = kind == "P5_alias_not_followed" or (kind == "green" and rng.random() < 0.3)
    base = "BTC-USD" if alias else rng.choice(["COST.US", "CHFZAR.FOREX", "BTC-USD"])
    instrument = base + SUFFIX if alias else base
    schedules = []
    absent = kind == "P4_absent_read_as_priced" or (kind == "green" and rng.random() < 0.2)
    if not absent:
        for _ in range(rng.randint(1, 5)):
            e = _day(rng, dt.date(2016, 1, 1), as_of)
            r = _day(rng, e, dt.date(2026, 12, 31))
            schedules.append(S(base, e, r))
        if kind == "P3_hindsight_recorded_at":
            # one early schedule learned only after as_of, one known schedule later than it
            schedules = [S(base, _day(rng, dt.date(2016, 1, 1), dt.date(2019, 12, 31)),
                           as_of + dt.timedelta(days=rng.randint(1, 30))),
                         S(base, _day(rng, dt.date(2020, 1, 1), as_of), as_of)]
        else:
            # at least one schedule known by as_of, so the rule has a registered_from
            schedules.append(S(base, _day(rng, dt.date(2016, 1, 1), as_of), as_of))
    schedules.append(S("OTHER", dt.date(2010, 1, 1), dt.date(2010, 1, 1)))   # never matches
    start = _day(rng, dt.date(1990, 1, 1), dt.date(2016, 12, 31))
    dates, d = [], start
    while d <= as_of:
        dates.append(d)
        d += dt.timedelta(days=rng.choice((1, 1, 1, 1, 3) if rng.random() < 0.9 else (1, 30, 200)))
    if kind == "P1_calendar_share" and schedules[:-1]:
        # the shape a real series has where bar density changes (a vendor gap, a 5-day to 7-day
        # calendar): registered_from inside the series, density after it one fifth of before
        rf = min(s.effective_from for s in schedules[:-1] if s.recorded_at <= as_of)
        if not (dates[0] < rf < dates[-1]):
            rf = dates[len(dates) // 2]
            schedules = [S(base, rf, as_of), schedules[-1]]
        dates = [d for d in dates if d < rf] + [d for d in dates if d >= rf][::5]
    if kind == "P2_strict_after" and schedules[:-1]:
        rf = min(s.effective_from for s in schedules[:-1] if s.recorded_at <= as_of)
        if rf not in dates and rf <= as_of:
            dates = sorted(set(dates) | {rf})
    return dates, schedules, instrument, as_of


def run(seed, n):
    rng = random.Random(seed)
    green_bad = 0
    for _ in range(n):
        w = world(rng, "green")
        r = rule(*w)
        if r["priced_bars"] != brute(*w) or r["available_bars"] != len(w[0]):
            green_bad += 1
    caught = {}
    for p in R24["plants"]:
        k = 0
        for _ in range(n):
            w = world(rng, p)
            if plant(p, *w) != brute(*w):
                k += 1
        caught[p] = k / n
    return {"seed": seed, "green_mismatch": green_bad, "caught": caught}


def structural():
    params = set(inspect.signature(rule).parameters)
    out = rule([], [], "X", dt.date(2026, 1, 1))
    return not any("cost" in p for p in params) and not any("cost" in k or "bps" in k for k in out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=R24["worlds_per_seed"])
    ap.add_argument("--fresh", type=int, default=None, help="YYYYMMDDHH; printed")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    fresh = a.fresh if a.fresh is not None else int(dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H"))
    res = [run(s, a.worlds) for s in (R24["seeds"]["fixed"], R24["seeds"]["fixed2"], fresh)]
    ok_struct = structural()
    adopt = ok_struct and all(r["green_mismatch"] <= R24["green_tolerance"] for r in res) and all(
        v >= R24["plant_catch_min"] for r in res for v in r["caught"].values())
    out = {"R24": R24, "fresh_seed": fresh, "results": res, "structural": ok_struct,
           "verdict": "ADOPT" if adopt else "DO NOT ADOPT"}
    if a.json:
        print(json.dumps(out, indent=1, default=str))
    else:
        for r in res:
            print(f"seed {r['seed']}: GREEN mismatches {r['green_mismatch']} of {a.worlds}; caught "
                  + ", ".join(f"{k} {v:.1%}" for k, v in r["caught"].items()))
        print(f"structural (no cost in, no cost out): {ok_struct}")
        print("VERDICT:", out["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
