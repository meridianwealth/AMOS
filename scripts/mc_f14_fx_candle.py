r"""MC: F14 FX ALIGNED CANDLE (CL-327) — the cutoff, the builder, the vendor
comparison, the drift alert and the call budget, each against a plant.

    python scripts/mc_f14_fx_candle.py                  # GREEN expected
    python scripts/mc_f14_fx_candle.py --plant NAME     # each must go RED
    python scripts/mc_f14_fx_candle.py --out artifacts/f14_fx_candle/mc_f14_fx_candle_<date>.json

PRE-REGISTERED (research/R-F14-fx-aligned-candle.md §1, committed 71d2777
before the first real reading; the invariants below were written before this
gate's first run, 2026-10-19)
=============================================================================
Every world is SEEDED and built from planted 1-minute bars over the
pre-registered W1 span (trading days 2026-01-20 to 2026-05-15, across the US
DST change of 2026-03-08), so a clock error shows in half the days.

I1  CUTOFF. Every COMPLETE canonical candle's close equals the planted
    minute close at 17:00 America/New_York that day, on both sides of the
    DST change. (`fixed_offset`: a hand-written UTC-5 cutoff.)
I2  READING. With the vendor's close planted at 16:00 NY, 17:00 NY or
    00:00 UTC (noise <= 0.3 bp) the comparison reads MATCH at that clock;
    planted at 13:00 NY it reads NONE; planted at a FIXED 21:00 UTC across
    the DST change it never reads MATCH; and no world reads MATCH at a clock
    it was not planted at. (`nearest_forced`: the verdict is the nearest
    clock whatever its distance — the forcing §1 forbids.)
I3  HOLES. Planted 4-hour gaps, a half-empty day, a late open and a stale
    close: every planted day reads HOLE with its reason, and no COMPLETE
    candle carries a run of 180 missing minutes, coverage under 0.50, or a
    first/last minute more than 60 minutes from the bounds.
    (`hole_rule`: the gap and edge rules switched off.)
I4  SPLICE. A second, one-price feed's hourly bars written into the minutes
    at stamps the 1m feed also holds: every COMPLETE candle equals the
    candle of the pure 1m world, every day the second feed touched with a
    different price reads HOLE `conflicting_minute`, and a caller declaring
    1h rows is refused. (`splice`: the conflicting minute is absorbed.)
I5  DRIFT. Vendor matched at 16:00 NY over 270 days; the newest 20 shifted
    by 4 bp reads DRIFT, the same 20 unshifted read QUIET, and the newest 20
    moved to 17:00 NY read CLOCK_MOVED. (`drift_diluted`: the recent window
    swallowed by the baseline.)
I6  BUDGET. From 2010-01-04 to 2026-10-16: every window is whole trading
    days, at most 120 days of seconds, the windows tile every trading day
    exactly once, and a store current to the newest closed day plans no
    window. (`calendar_windows`: 120-day windows from UTC midnight.)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import fx_minute_budget as FB      # noqa: E402
from adaptive_apex.governance import gate_report                   # noqa: E402
from adaptive_apex.series import fx_candle as FC                   # noqa: E402
from adaptive_apex.series import fx_day as FD                      # noqa: E402
from adaptive_apex.series import fx_drift as DR                    # noqa: E402
from adaptive_apex.series import fx_vendor_compare as VC           # noqa: E402

PLANTS = ("fixed_offset", "nearest_forced", "hole_rule", "splice",
          "drift_diluted", "calendar_windows")

R24 = {
    "red": [
        "--plant fixed_offset: the cutoff is a fixed UTC-5 offset, so every summer candle closes an hour late (I1)",
        "--plant nearest_forced: the comparison names the nearest clock whatever its distance, so a vendor on 13:00 NY reads MATCH (I2)",
        "--plant hole_rule: the gap and edge rules are off, so a day with a 4-hour hole or a stale close is published COMPLETE (I3)",
        "--plant splice: a second feed's bar at a 1m stamp is absorbed, so a COMPLETE candle carries the other feed's price (I4)",
        "--plant drift_diluted: the recent window is the whole history, so a 4 bp shift on the newest 20 days is missed (I5)",
        "--plant calendar_windows: 120-day windows from UTC midnight split trading days across requests (I6)",
    ],
    "green": [
        "the real fx_day, fx_candle, fx_vendor_compare, fx_drift and fx_minute_budget on the same planted worlds: I1-I6 hold",
    ],
    "same_path": "every plant swaps ONE function or flag of the real module on the same seeded world; the twin is the unswapped module",
    "seeds": {"fixed": [20261019, 7], "fresh": "the run day"},
}

W1 = (dt.date(2026, 1, 20), dt.date(2026, 5, 15))
OBSERVED = "2026-10-19T12:00:00+00:00"


# ------------------------------------------------------------------ worlds
def minute_world(rng: random.Random, first: dt.date, last: dt.date,
                 vol_bp: float = 1.3) -> list:
    """1m bars over every trading day first..last at the canonical bounds,
    O/H/L/C distinct inside each minute. The 16:00-18:00 NY hours are
    quieter (0.3x), as the real market's are."""
    t0 = int(FD.day_start_utc(first).timestamp())
    t1 = int(FD.day_end_utc(last).timestamp()) + 6 * 3600
    rows, p = [], 1.0
    for ts in range(t0, t1, 60):
        if FD.trading_day_of(ts) is None:
            continue
        h = dt.datetime.fromtimestamp(ts, FD.NY).hour
        v = vol_bp * (0.3 if 16 <= h < 18 else 1.0) * 1e-4
        o = p
        p *= math.exp(rng.gauss(0, v))
        hi = max(o, p) * math.exp(abs(rng.gauss(0, v / 3)))
        lo = min(o, p) * math.exp(-abs(rng.gauss(0, v / 3)))
        rows.append({"timestamp": ts, "open": o, "high": hi, "low": lo, "close": p})
    return rows


def _true_close(rows, day: dt.date, cutoff: FD.Cutoff) -> float:
    return FC.closes_by_clock(rows, [day], (cutoff,))[cutoff.label][day.isoformat()]


# ------------------------------------------------------------- invariants
def i1_cutoff(rng) -> dict:
    rows = minute_world(rng, *W1)
    w = (int(FD.day_start_utc(W1[0]).timestamp()), int(FD.day_end_utc(W1[1]).timestamp()))
    cs = FC.build_candles(rows, observed_at=OBSERVED, window=w)
    real = {r["timestamp"]: r["close"] for r in rows}
    bad = []
    for c in cs:
        if not c.complete:
            continue
        d = dt.date.fromisoformat(c.date)
        end = int(dt.datetime.combine(d, dt.time(17, 0), tzinfo=FD.NY).timestamp())
        if c.close != real[end - 60]:
            bad.append(c.date)
    summer = sum(1 for c in cs if c.date >= "2026-03-09")
    return {"holds": not bad and summer > 0 and len(cs) > 60,
            "candles": len(cs), "summer": summer, "wrong": len(bad), "first_wrong": bad[:3]}


def i2_reading(rng) -> dict:
    other = FD.Cutoff("NY1300", FD.NY, dt.time(13, 0), 0)
    fixed21 = FD.Cutoff("UTC2100", FD.UTC, dt.time(21, 0), 0)
    cases = [(c, n) for c in (FD.NY1600, FD.CANONICAL, FD.UTC0000, other, fixed21)
             for n in (0.0, 0.3)]
    rows = minute_world(rng, *W1)
    days = list(FD.trading_days(*W1))
    built = FC.closes_by_clock(rows, days)
    out, ok = [], True
    for clock, noise in cases:
        truth = FC.closes_by_clock(rows, days, (clock,))[clock.label]
        vendor = {d: v * math.exp(rng.gauss(0, noise * 1e-4)) for d, v in truth.items()}
        r = VC.read_pair("PLANT", built, vendor)
        cand = clock.label in {c.label for c in FD.CANDIDATES}
        if cand:
            good = r.verdict == VC.MATCH and r.clock == clock.label
        elif clock is other:
            good = r.verdict == VC.NONE
        else:
            good = r.verdict != VC.MATCH
        wrong_match = r.verdict == VC.MATCH and r.clock != clock.label
        ok &= good and not wrong_match
        out.append({"planted": clock.label, "noise_bp": noise, "verdict": r.verdict,
                    "clock": r.clock, "good": good})
    return {"holds": ok, "cases": out}


def i3_holes(rng) -> dict:
    first, last = dt.date(2026, 2, 2), dt.date(2026, 2, 27)
    rows = minute_world(rng, first, last)
    planted = {}
    days = list(FD.trading_days(first, last))
    for d, kind in zip(rng.sample(days, 8), ("gap", "gap", "coverage", "coverage",
                                             "late_open", "late_open",
                                             "stale_close", "stale_close")):
        s0 = int(FD.day_start_utc(d).timestamp())
        s1 = int(FD.day_end_utc(d).timestamp())
        if kind == "gap":
            a = s0 + rng.randrange(120, 1000) * 60
            cut = (a, a + 240 * 60)
            rows = [r for r in rows if not cut[0] <= r["timestamp"] < cut[1]]
        elif kind == "coverage":
            rows = [r for r in rows if not (s0 <= r["timestamp"] < s1
                                            and (r["timestamp"] // 60) % 3)]
        elif kind == "late_open":
            rows = [r for r in rows if not s0 <= r["timestamp"] < s0 + 90 * 60]
        else:
            rows = [r for r in rows if not s1 - 90 * 60 <= r["timestamp"] < s1]
        planted[d.isoformat()] = kind
    w = (int(FD.day_start_utc(first).timestamp()), int(FD.day_end_utc(last).timestamp()))
    cs = {c.date: c for c in FC.build_candles(rows, observed_at=OBSERVED, window=w)}
    reason_of = {"gap": FC.R_GAP, "coverage": FC.R_COVERAGE,
                 "late_open": FC.R_HEAD, "stale_close": FC.R_TAIL}
    missed = [d for d, k in planted.items()
              if cs[d].complete or reason_of[k] not in cs[d].reasons]
    leaked = [c.date for c in cs.values() if c.complete and (
        c.max_gap_min >= FC.MAX_GAP_MIN or c.coverage < FC.MIN_COVERAGE
        or c.max_gap_min > FC.EDGE_GAP_MIN and c.max_gap_min >= FC.MAX_GAP_MIN)]
    edge = [c.date for c in cs.values() if c.complete and _edge_minutes(c) > FC.EDGE_GAP_MIN]
    clean = sum(1 for d in cs if d not in planted and cs[d].complete)
    return {"holds": not missed and not leaked and not edge and clean == len(cs) - len(planted),
            "planted": planted, "missed": missed, "leaked": leaked, "edge_leaked": edge,
            "clean_complete": clean}


def _edge_minutes(c) -> int:
    d = dt.date.fromisoformat(c.date)
    s0, s1 = FD.bounds_utc(d)
    f = dt.datetime.strptime(c.first, "%Y-%m-%dT%H:%MZ").replace(tzinfo=FD.UTC)
    l = dt.datetime.strptime(c.last, "%Y-%m-%dT%H:%MZ").replace(tzinfo=FD.UTC)
    return int(max((f - s0).total_seconds(), (s1 - l).total_seconds() - 60) // 60)


def i4_splice(rng) -> dict:
    first, last = dt.date(2026, 3, 2), dt.date(2026, 3, 20)
    pure = minute_world(rng, first, last)
    w = (int(FD.day_start_utc(first).timestamp()), int(FD.day_end_utc(last).timestamp()))
    ref = {c.date: c for c in FC.build_candles(pure, observed_at=OBSERVED, window=w)}
    by_ts = {r["timestamp"]: r for r in pure}
    touched = set()
    spliced = list(pure)
    days = list(FD.trading_days(first, last))
    for d in rng.sample(days, 5):
        s0 = int(FD.day_start_utc(d).timestamp())
        for h in range(24):
            ts = s0 + h * 3600
            if ts in by_ts:
                px = by_ts[ts]["close"] * math.exp(rng.gauss(0, 3e-4))
                spliced.append({"timestamp": ts, "open": px, "high": px, "low": px, "close": px})
                touched.add(d.isoformat())
    got = {c.date: c for c in FC.build_candles(spliced, observed_at=OBSERVED, window=w)}
    wrong = [d for d, c in got.items() if c.complete and (
        c.close, c.open, c.high, c.low) != (ref[d].close, ref[d].open, ref[d].high, ref[d].low)]
    unlabelled = [d for d in touched if FC.R_SPLICE not in got[d].reasons]
    refused = False
    try:
        FC.build_candles(pure, observed_at=OBSERVED, window=w, interval="1h")
    except FC.FeedRefused:
        refused = True
    return {"holds": not wrong and not unlabelled and refused,
            "touched": sorted(touched), "wrong_complete": wrong,
            "unlabelled": unlabelled, "1h_refused": refused}


def i5_drift(rng) -> dict:
    days = [d.isoformat() for d in FD.trading_days(dt.date(2025, 6, 2), dt.date(2026, 6, 30))][:270]
    store, vendor_true, vendor_moved = {}, {}, {}
    p = 1.0
    for d in days:
        p16 = p * math.exp(rng.gauss(0, 30e-4))
        p17 = p16 * math.exp(rng.gauss(0, 4e-4))
        p00 = p17 * math.exp(rng.gauss(0, 8e-4))
        store[d] = {"NY1600": p16, FD.CONVENTION: p17, "UTC0000": p00}
        vendor_true[d] = p16 * math.exp(rng.gauss(0, 0.1e-4))
        vendor_moved[d] = p17 * math.exp(rng.gauss(0, 0.1e-4))
        p = p00
    recent = days[-DR.RECENT:]
    shifted = {d: v * (math.exp(4e-4) if d in recent else 1.0) for d, v in vendor_true.items()}
    moved = {d: (vendor_moved[d] if d in recent else v) for d, v in vendor_true.items()}
    a = DR.read("PLANT", "NY1600", store, shifted)
    b = DR.read("PLANT", "NY1600", store, vendor_true)
    c = DR.read("PLANT", "NY1600", store, moved)
    return {"holds": a.state == DR.DRIFT and b.state == DR.QUIET and c.state == DR.CLOCK_MOVED,
            "shifted": a.state, "twin": b.state, "clock_moved": c.state,
            "shifted_recent_bp": a.recent_median_bp, "twin_recent_bp": b.recent_median_bp}


def i6_budget(rng) -> dict:
    first, last = FB.EARLIEST, dt.date(2026, 10, 16)
    ws = FB.windows("PLANT.FOREX", first, last)
    days = list(FD.trading_days(first, last))
    seen, split, long_ = {}, [], []
    for w in ws:
        if w.end - w.start > 120 * 86400:
            long_.append(w.first.isoformat())
        for d in days:
            s, e = FD.bounds_utc(d)
            s, e = int(s.timestamp()), int(e.timestamp())
            if w.start <= s and e <= w.end:
                seen[d] = seen.get(d, 0) + 1
            elif s < w.end and e > w.start:
                split.append(d.isoformat())
    tiled = all(seen.get(d) == 1 for d in days)
    # a store current to the newest closed day plans nothing
    c = FC.Candle(last.isoformat(), 1, 1, 1, 1, 1440, 1440, 1.0, 0, None, None, FC.COMPLETE)
    nothing = FB.plan("PLANT.FOREX", [c], observed_at="2026-10-17T12:00:00+00:00") == []
    probe = rng.choice(days)
    return {"holds": tiled and not split and not long_ and nothing,
            "windows": len(ws), "days": len(days), "tiled": tiled,
            "split_days": split[:3], "over_120d": long_[:3], "current_plans_nothing": nothing,
            "probe_day_windows": seen.get(probe)}


# ----------------------------------------------------------------- plants
def _naive_windows(symbol, first, last, cutoff=FD.CANONICAL, max_seconds=None):
    out = []
    t = dt.datetime.combine(first, dt.time(0), FD.UTC)
    end = dt.datetime.combine(last, dt.time(0), FD.UTC) + dt.timedelta(days=1)
    while t < end:
        u = min(t + dt.timedelta(days=120), end)
        out.append(FB.Window(symbol, t.date(), (u - dt.timedelta(days=1)).date(),
                             int(t.timestamp()), int(u.timestamp())))
        t = u
    return out


def _forced(symbol, built, vendor, **kw):
    r = _REAL_READ(symbol, built, vendor, **kw)
    if r.verdict in (VC.NONE, VC.AMBIGUOUS) and r.median_bp:
        best = min(r.median_bp, key=lambda k: r.median_bp[k])
        r.verdict, r.clock = VC.MATCH, best
    return r


_REAL_READ = VC.read_pair


def apply_plant(name):
    """Swap ONE function or flag; returns the undo."""
    if name == "fixed_offset":
        FD.FIXED_OFFSET_PLANT = -5.0
        return lambda: setattr(FD, "FIXED_OFFSET_PLANT", None)
    if name == "nearest_forced":
        VC.read_pair = _forced
        return lambda: setattr(VC, "read_pair", _REAL_READ)
    if name == "hole_rule":
        FC.HOLE_RULE_PLANT = True
        return lambda: setattr(FC, "HOLE_RULE_PLANT", False)
    if name == "splice":
        FC.SPLICE_PLANT = True
        return lambda: setattr(FC, "SPLICE_PLANT", False)
    if name == "drift_diluted":
        old = DR.RECENT
        DR.RECENT = DR.BASELINE + 400
        return lambda: setattr(DR, "RECENT", old)
    if name == "calendar_windows":
        real = FB.windows
        FB.windows = _naive_windows
        return lambda: setattr(FB, "windows", real)
    return lambda: None


INVARIANTS = (("I1", i1_cutoff), ("I2", i2_reading), ("I3", i3_holes),
              ("I4", i4_splice), ("I5", i5_drift), ("I6", i6_budget))


def run(seed: int, plant=None) -> dict:
    undo = apply_plant(plant)
    try:
        return {k: f(random.Random(f"{seed}:{k}")) for k, f in INVARIANTS}
    finally:
        undo()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plant", default=None, choices=PLANTS)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fresh = int(dt.date.today().strftime("%Y%m%d")) * 10 + 3   # the run day, never a fixed seed
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [fresh]
    runs = {str(s): run(s, a.plant) for s in seeds}
    keys = [k for k, _ in INVARIANTS]
    holds = {k: all(r[k]["holds"] for r in runs.values()) for k in keys}
    verdict = "GREEN" if all(holds.values()) else "RED"
    report = {"gate": "mc_f14_fx_candle", "plant": a.plant, "seeds": seeds,
              "verdict": verdict, "holds": holds, "runs": runs,
              "note": f"{len(seeds)} seed(s); plant {a.plant or 'none'}; "
                      f"{sum(holds.values())} of {len(keys)} invariants hold"}
    text = json.dumps(report, indent=1, default=str)
    if a.out:
        path = gate_report.write_record(text, os.path.abspath(a.out))
        print(f"record: {path}")
    print(json.dumps({"verdict": verdict, "holds": holds, "plant": a.plant}, indent=1))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
