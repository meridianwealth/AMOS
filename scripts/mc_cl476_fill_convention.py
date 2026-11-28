"""GATE + DECISION RUN for CL-476: which fill a creation verdict stands on.

Pre-registered in `artifacts/mc_cl476_fill_convention/preregistration.md`
(sha1 declared beside it, before any run). The gate REFUSES to run on any
other text of the pre-registration.

THE MECHANISM UNDER TEST is `adaptive_apex/research/fill_convention.py`:
the replay primitive `convention_returns` (twin of the judge's
`single_returns`), the open-column clock `open_clock`, and the recorded word
`sensitivity`. THE DECISION it informs is CL-476's ruling: which fill the
judge and the paper twin share. It decides nothing itself.

WORLDS: an hourly latent log price, 24 steps a day, a 1% daily vol, plus one
component per world (pre-registration §2). Two venue classes read it:
CONTINUOUS (every hour trades; the executable fill is the close plus one hour)
and SESSION (the last seven hours of each day trade; the executable fill is
the next session's open, CL-479's live path). The judge's daily series is the
OBSERVED close; in W-CLOSE-NOISE the observed close carries an iid deviation
that has reverted by the next executable price (Bogousslavsky & Muravyev,
JFM 2023: auction deviations *"revert by half shortly after the close and
fully overnight"*).

Every random draw comes from `numpy.random.default_rng` keyed on the seed and
the cell; no wall clock is read.

Usage:
    py -3.14 scripts/mc_cl476_fill_convention.py [--seeds ...] [--worlds N]
        [--no-live] [--out DIR]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import run_specifications as rs  # noqa: E402
from adaptive_apex.research import fill_convention as fc  # noqa: E402

FOLDER = REPO / "artifacts" / "mc_cl476_fill_convention"
PREREG = FOLDER / "preregistration.md"

R24 = {
    "red": ["P-noturncost: convention_returns without the turn's cost breaks I1 (twin)",
            "P-same-as-exec: the executable judge priced at the same close breaks I2 "
            "(size) on W-CLOSE-NOISE",
            "P-blind: an infinite materiality line breaks I3 (detection)",
            "P-noclock: open_clock reading ALIGNED everywhere breaks I5",
            "P-shrink: sensitivity intersecting dates with a held-bar-voided convention "
            "breaks I7 (pre-registration amendment 2)",
            "P-peek: every plan's fill taken from the close AFTER the bar it must lie "
            "in breaks I10 (causality on the shipped path, amendment 3)"],
    "green": ["the twin: fill_convention.convention_returns under SAME_CLOSE equals "
              "rs.single_returns float for float",
              "I1-I7 under the shipped module on every seed",
              "amendment 3: J-PLAN through rs.single_returns(fills=plan_fills(...)) "
              "agrees with J-EXEC (I8), a seam creates no edge (I9), the shipped "
              "path is causal (I10)"],
    "same_path": "fill_convention.convention_returns, open_clock and sensitivity over the "
                 "same simulated worlds; each plant swaps one module attribute inside "
                 "_with_plant and restores it",
    "seeds": {"fixed": [20261102, 476, 7],
              "fresh": "1102476, declared in the pre-registration before any run"},
}

SEEDS = (20261102, 476, 7, 1102476)
#: Worlds per (world, venue) cell. CHOSEN A PRIORI: 100 gives a binomial 95%
#: upper bound of 0.10 at an observed rate of about 0.05, the resolution I2
#: needs.
WORLDS = 100
WARM = rs.WARMUP
DAYS = WARM + 1500
REF_DAYS = 200000                      # pre-registration amendment 1
SIG_H = 0.01 / math.sqrt(24)          # 1% daily vol, a priori
COST = 0.0005                          # 5 bps a round trip, a priori
LATENCY_H = 1                          # continuous executable fill: close + 1h
SESSION_HOURS = 7                      # a session venue trades the last 7 hours
T_PASS = 1.96
ANN = math.sqrt(252)
#: World magnitudes, CHOSEN A PRIORI as multiples of the daily vol so that the
#: edge worlds are clearly edged; TRUTH is then MEASURED by the reference run,
#: never assumed (pre-registration §2).
#: Amendment 1 set each so its truth reads EDGE or NONE, never AMBIGUOUS, from
#: the reference Sharpe alone (the amendment carries the before/after).
TREND_HL_D, TREND_SD = 60, 0.003       # daily drift AR(1): half-life, stationary sd
SLOW_HL_H, SLOW_SD = 72, 0.03          # hourly OU
FAST_HL_H, FAST_SD = 3, 0.016
NOISE_SD = 0.015                       # observed-close deviation: a POWER level for I3
EDGE_LINE, NONE_LINE = 0.30, 0.10      # reference Sharpe lines, pre-registered

WORLD_NAMES = ("W-NULL", "W-TREND", "W-REV-SLOW", "W-REV-FAST", "W-CLOSE-NOISE")
VENUES = ("continuous", "session")
RULE = {w: ("stretch_reversion", {"N": 20, "k": 2.0}) for w in WORLD_NAMES}
RULE["W-TREND"] = ("breakout", {"N": 20, "M": 10})


# ── the world ───────────────────────────────────────────────────────────────

def _latent(rng, world: str, days: int):
    """Hourly latent log price (days*24 steps) and the per-day close noise."""
    h = days * 24
    p = np.cumsum(rng.normal(0.0, SIG_H, h))
    if world == "W-TREND":
        phi = 0.5 ** (1.0 / TREND_HL_D)
        eta = rng.normal(0.0, TREND_SD * math.sqrt(1 - phi * phi), days)
        d = np.zeros(days)
        for k in range(1, days):
            d[k] = phi * d[k - 1] + eta[k]
        p = p + np.cumsum(np.repeat(d / 24.0, 24))
    elif world in ("W-REV-SLOW", "W-REV-FAST"):
        hl, sd = (SLOW_HL_H, SLOW_SD) if world == "W-REV-SLOW" else (FAST_HL_H, FAST_SD)
        phi = 0.5 ** (1.0 / hl)
        eta = rng.normal(0.0, sd * math.sqrt(1 - phi * phi), h)
        x = np.zeros(h)
        for k in range(1, h):
            x[k] = phi * x[k - 1] + eta[k]
        p = p + x
    noise = (rng.normal(0.0, NOISE_SD, days) if world == "W-CLOSE-NOISE"
             else np.zeros(days))
    return p, noise


def _observe(p, noise, venue: str, days: int):
    """The judge's daily series and the three fills, all from one world."""
    close_idx = np.arange(days) * 24 + 23
    closes = np.exp(p[close_idx] + noise)
    series = [(f"d{k:06d}", float(c)) for k, c in enumerate(closes)]
    if venue == "continuous":
        ex_idx = close_idx + LATENCY_H
    else:
        ex_idx = close_idx + (24 - SESSION_HOURS) + 1   # the next session's first hour
    ex = [float(math.exp(p[j])) if j < len(p) else None for j in ex_idx]
    closes_l = [c for _, c in series]
    return series, {
        fc.SAME_CLOSE: closes_l,
        fc.NEXT_CLOSE: fc.fills_for(fc.NEXT_CLOSE, closes_l),
        "exec": ex,
    }


def _tstat(rows):
    xs = [r for _, r in rows if r is not None]
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m / math.sqrt(v / n) if v > 0 else 0.0


def _exec_name(venue):
    return fc.CLOSE_PLUS_LATENCY if venue == "continuous" else fc.NEXT_OPEN


def _plan(p, series, venue, days, *, mix=False, peek=False, moved_after=None):
    """Amendment 3: the judge's plan for one world, built by the SHIPPED
    `plan_fills` from the world's own opens or hourly closes. `mix` gives the
    first half of the post-warmup bars no input, so they fall back; `peek` is
    the plant (each fill the close after its bar); `moved_after` scales every
    price after that bar index by 1.3 (I10)."""
    close_idx = np.arange(days) * 24 + 23
    half = WARM + (days - WARM) // 2
    lp = p
    if moved_after is not None:
        lp = p.copy()
        lp[close_idx[moved_after] + 1:] += math.log(1.3)
    if venue == "session":
        oi = close_idx + (24 - SESSION_HOURS) + 1
        opens = {series[j][0]: float(math.exp(lp[oi[j - 1]]))
                 for j in range(1, days) if not (mix and j < half)}
        plan = fc.plan_fills(series, venue_class=fc.SESSION, opens=opens)
    else:
        utc = dt.timezone.utc
        t0 = dt.datetime(2000, 1, 3, tzinfo=utc)
        fine = [(t0 + dt.timedelta(hours=h + 1), float(math.exp(lp[h])))
                for h in range(len(lp))
                if not (mix and h < close_idx[half - 1] + 1)]
        close_utc = {series[k][0]: t0 + dt.timedelta(hours=int(close_idx[k]) + 1)
                     for k in range(days)}
        plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, close_utc=close_utc,
                             fine=fine, latency_s=LATENCY_H * 3600.0,
                             latency_basis="simulated")
    if peek:
        inner = list(plan.inner)
        for j in range(1, days - 1):
            inner[j] = series[j + 1][1]
        plan = fc.FillPlan(venue_class=plan.venue_class, target=plan.target,
                           inner=tuple(inner), executable=plan.executable,
                           reasons=plan.reasons)
    return plan


def _plan_returns(series, fam, params, plan):
    rets = rs.single_returns({"X": series}, fam, params, COST, fills={"X": plan})
    return [(series[i][0], rets[i - WARM]) for i in range(WARM, len(series))]


def _cell(args):
    """One simulated world: each judge's verdict and the recorded word."""
    seed, world, venue, k, plant = args
    rng = np.random.default_rng([seed, WORLD_NAMES.index(world), VENUES.index(venue), k])
    p, noise = _latent(rng, world, DAYS)
    series, fills = _observe(p, noise, venue, DAYS)
    fam, params = RULE[world]
    with _with_plant(plant):
        pos = fc.positions_for(rs.SINGLE[fam], series, params, WARM)
        exec_fill = fills[fc.SAME_CLOSE] if plant == "P-same-as-exec" else fills["exec"]
        dated = {fc.SAME_CLOSE: fc.convention_returns(series, pos, fills[fc.SAME_CLOSE], COST, WARM),
                 fc.NEXT_CLOSE: fc.convention_returns(series, pos, fills[fc.NEXT_CLOSE], COST, WARM),
                 _exec_name(venue): fc.convention_returns(series, pos, exec_fill, COST, WARM)}
        hold_from = series[WARM + int((DAYS - WARM) * 0.75)][0]
        sens = fc.sensitivity(dated, hold_from)
        twin = None
        if k < 3:
            ref = rs.single_returns({"X": series}, fam, params, COST)
            twin = all(a == b for a, (_, b) in zip(ref, dated[fc.SAME_CLOSE])) and \
                len(ref) == len(dated[fc.SAME_CLOSE])
        # amendment 3: the shipped path
        peek = plant == "P-peek"
        plan = _plan(p, series, venue, DAYS, peek=peek)
        j_plan = _plan_returns(series, fam, params, plan)
        j_mix = _plan_returns(series, fam, params,
                              _plan(p, series, venue, DAYS, mix=True, peek=peek))
        causal = None
        if k < 3:
            cut = WARM + int((DAYS - WARM) * 0.75)
            p2 = p.copy()
            close_idx = np.arange(DAYS) * 24 + 23
            p2[close_idx[cut] + 1:] += math.log(1.3)
            series2, _ = _observe(p2, noise, venue, DAYS)
            moved = _plan_returns(series2, fam, params,
                                  _plan(p2, series2, venue, DAYS, peek=peek))
            causal = ([r for d, r in j_plan[:cut - WARM + 1]]
                      == [r for d, r in moved[:cut - WARM + 1]])
    return {"world": world, "venue": venue, "k": k,
            "pass": {"J-SAME": _tstat(dated[fc.SAME_CLOSE]) > T_PASS,
                     "J-NEXT-CLOSE": _tstat(dated[fc.NEXT_CLOSE]) > T_PASS,
                     "J-EXEC": _tstat(dated[_exec_name(venue)]) > T_PASS,
                     "J-PLAN": _tstat(j_plan) > T_PASS,
                     "J-PLAN-MIX": _tstat(j_mix) > T_PASS},
            "plan_bars": [plan.n_executable, plan.n_fallback],
            "word": sens.word, "twin": twin, "causal": causal}


def _reference(args):
    """TRUTH for a (world, venue): the executable fill's Sharpe on a long run."""
    seed, world, venue = args
    rng = np.random.default_rng([seed, 99, WORLD_NAMES.index(world), VENUES.index(venue)])
    p, noise = _latent(rng, world, REF_DAYS)
    series, fills = _observe(p, noise, venue, REF_DAYS)
    fam, params = RULE[world]
    pos = fc.positions_for(rs.SINGLE[fam], series, params, WARM)
    out = {}
    for name, f in (("exec", fills["exec"]), ("same", fills[fc.SAME_CLOSE]),
                    ("next_close", fills[fc.NEXT_CLOSE])):
        xs = [r for _, r in fc.convention_returns(series, pos, f, COST, WARM) if r is not None]
        out[name] = round(fc.bar_sharpe(xs) * ANN, 4)
    s = out["exec"]
    truth = "EDGE" if s > EDGE_LINE else ("NONE" if abs(s) < NONE_LINE else "AMBIGUOUS")
    return {"world": world, "venue": venue, "sharpe": out, "truth": truth}


class _with_plant:
    """Swap ONE module attribute for the plant's duration, then restore it."""

    def __init__(self, plant):
        self.plant, self.saved = plant, {}

    def __enter__(self):
        if self.plant == "P-noturncost":
            orig = fc.convention_returns
            self.saved["convention_returns"] = orig
            fc.convention_returns = lambda s, p, f, c, w: orig(s, p, f, 0.0, w)
        elif self.plant == "P-blind":
            self.saved["MATERIAL_SE"] = fc.MATERIAL_SE
            fc.MATERIAL_SE = float("inf")
        elif self.plant == "P-shrink":
            orig = fc.sensitivity
            self.saved["sensitivity"] = orig

            def shrink(dated, holdout_from, **kw):
                # the run-1 intersection: every convention present, gaps and all
                kept = {c: [(d, r) for d, r in rows if r is not None]
                        for c, rows in dated.items()}
                common = None
                for rows in kept.values():
                    ds = {d for d, _ in rows if d >= holdout_from}
                    common = ds if common is None else common & ds
                return orig({c: [(d, r) for d, r in rows if d in common]
                             for c, rows in kept.items()}, holdout_from, **kw)
            fc.sensitivity = shrink
        elif self.plant == "P-noclock":
            orig = fc.open_clock
            self.saved["open_clock"] = orig

            def blind(rows, *, continuous):
                return {y: fc.OpenClockYear(y, v.bars, v.ratio, fc.ALIGNED)
                        for y, v in orig(rows, continuous=continuous).items()}
            fc.open_clock = blind
        return self

    def __exit__(self, *exc):
        for k, v in self.saved.items():
            setattr(fc, k, v)
        return False


# ── invariants ──────────────────────────────────────────────────────────────

def _upper95(k: int, n: int) -> float:
    """Wilson one-sided 95% upper bound of a binomial rate."""
    if n == 0:
        return 1.0
    z = 1.6449
    ph = k / n
    centre = ph + z * z / (2 * n)
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n))
    return min(1.0, (centre + half) / (1 + z * z / n))


def _clock_check(seed: int) -> dict:
    """I5 on a simulated continuous series: open = same-row close (the vendor
    crosses' shape) must read MISALIGNED; open = previous close ALIGNED."""
    rng = np.random.default_rng([seed, 55])
    c = np.exp(np.cumsum(rng.normal(0, 0.006, 2600)))
    dates = [(dt.date(2010, 1, 1) + dt.timedelta(days=k)).isoformat() for k in range(2600)]
    mis = [(d, float(c[k]), float(c[k])) for k, d in enumerate(dates)]
    ali = [(d, float(c[k - 1] if k else c[0]), float(c[k])) for k, d in enumerate(dates)]
    vm = fc.open_clock(mis, continuous=True)
    va = fc.open_clock(ali, continuous=True)
    full = [y for y, v in vm.items() if v.bars >= fc.OPEN_CLOCK_MIN_BARS]
    return {"misaligned_all": all(vm[y].verdict == fc.MISALIGNED for y in full),
            "aligned_all": all(va[y].verdict == fc.ALIGNED for y in full),
            "years": len(full)}


def _shrink_check(seed: int) -> bool:
    """I7: a convention unpriced on every HELD bar reads absent; the judged
    convention keeps every holdout bar (amendment 2)."""
    rng = np.random.default_rng([seed, 77])
    held = [k % 3 != 0 for k in range(600)]
    a = [(f"d{k:05d}", float(0.003 + rng.normal(0, 0.01)) if h else -0.0001)
         for k, h in enumerate(held)]
    b = [(d, None if held[k] else r) for k, (d, r) in enumerate(a)]
    s = fc.sensitivity({fc.SAME_CLOSE: a, fc.NEXT_OPEN: b}, "d00000")
    rd = {r.convention: r for r in s.readings}
    return (fc.NEXT_OPEN in rd and rd[fc.NEXT_OPEN].sharpe_bar is None
            and rd.get(fc.SAME_CLOSE) is not None and rd[fc.SAME_CLOSE].bars == 600)


def run_seed(seed: int, worlds: int, plant=None, workers=8) -> dict:
    args = [(seed, w, v, k, plant) for w in WORLD_NAMES for v in VENUES for k in range(worlds)]
    with ProcessPoolExecutor(workers) as ex:
        cells = list(ex.map(_cell, args, chunksize=8))
        refs = list(ex.map(_reference, [(seed, w, v) for w in WORLD_NAMES for v in VENUES]))
    truth = {(r["world"], r["venue"]): r["truth"] for r in refs}
    with _with_plant(plant):
        clock = _clock_check(seed)
        i7 = _shrink_check(seed)
    # rates per venue and judge
    rates = {}
    for v in VENUES:
        rates[v] = {}
        for j in ("J-SAME", "J-NEXT-CLOSE", "J-EXEC", "J-PLAN", "J-PLAN-MIX"):
            fp = [c["pass"][j] for c in cells if c["venue"] == v
                  and truth[(c["world"], v)] == "NONE"]
            ed = [c["pass"][j] for c in cells if c["venue"] == v
                  and truth[(c["world"], v)] == "EDGE"]
            rates[v][j] = {"false_pass": (sum(fp), len(fp)),
                           "miss": (len(ed) - sum(ed), len(ed))}
    # I2 on the executable judge, every venue
    i2 = all(_upper95(*rates[v]["J-EXEC"]["false_pass"]) <= 0.10 for v in VENUES)
    # I3: detection among J-SAME false passes on W-CLOSE-NOISE
    fps = [c for c in cells if c["world"] == "W-CLOSE-NOISE" and c["pass"]["J-SAME"]
           and truth[("W-CLOSE-NOISE", c["venue"])] == "NONE"]
    det = sum(1 for c in fps if c["word"] == fc.SENSITIVE)
    i3 = len(fps) >= 10 and det / len(fps) >= 0.80
    tr = [c for c in cells if c["world"] == "W-TREND"]
    quiet = sum(1 for c in tr if c["word"] == fc.ROBUST)
    i4 = bool(tr) and quiet / len(tr) >= 0.90
    twins = [c["twin"] for c in cells if c["twin"] is not None]
    i1 = bool(twins) and all(twins)
    i5 = clock["misaligned_all"] and clock["aligned_all"] and clock["years"] > 0
    # amendment 3
    disagree = {}
    for v in VENUES:
        cs = [c for c in cells if c["venue"] == v]
        disagree[v] = [sum(1 for c in cs if c["pass"]["J-PLAN"] != c["pass"]["J-EXEC"]),
                       len(cs)]
    i8 = all(n and k / n <= 0.05 for k, n in disagree.values())
    i9 = all(_upper95(*rates[v]["J-PLAN-MIX"]["false_pass"]) <= 0.10 for v in VENUES)
    caus = [c["causal"] for c in cells if c["causal"] is not None]
    i10 = bool(caus) and all(caus)
    # decision mode (§6), per venue: the fallback proxy
    decision = {}
    for v in VENUES:
        tot = {}
        for j in ("J-SAME", "J-NEXT-CLOSE"):
            a, n_a = rates[v][j]["false_pass"]
            b, n_b = rates[v][j]["miss"]
            pa, pb = (a / n_a if n_a else 0.0), (b / n_b if n_b else 0.0)
            var = ((pa * (1 - pa) / n_a) if n_a else 0.0) + ((pb * (1 - pb) / n_b) if n_b else 0.0)
            tot[j] = (pa + pb, var)
        diff = tot["J-SAME"][0] - tot["J-NEXT-CLOSE"][0]
        se = math.sqrt(tot["J-SAME"][1] + tot["J-NEXT-CLOSE"][1])
        if abs(diff) > 2 * se and diff < 0:
            pick, why = fc.SAME_CLOSE, "lower total error beyond 2 MC se"
        elif abs(diff) > 2 * se:
            pick, why = fc.NEXT_CLOSE, "lower total error beyond 2 MC se"
        else:
            pick, why = fc.NEXT_CLOSE, "within 2 MC se: the pre-registered tie rule (conservative)"
        decision[v] = {"total_error": {k: round(t[0], 4) for k, t in tot.items()},
                       "diff_same_minus_next": round(diff, 4), "se": round(se, 4),
                       "fallback": pick, "why": why}
    by_world = {}
    for w in WORLD_NAMES:
        for v in VENUES:
            cs = [c for c in cells if c["world"] == w and c["venue"] == v]
            by_world[f"{w}|{v}"] = {
                "truth": truth[(w, v)], "n": len(cs),
                **{j: round(sum(c["pass"][j] for c in cs) / len(cs), 3) if cs else None
                   for j in ("J-SAME", "J-NEXT-CLOSE", "J-EXEC", "J-PLAN",
                             "J-PLAN-MIX")}}
    return {"invariants": {"I1": i1, "I2": i2, "I3": i3, "I4": i4, "I5": i5, "I7": i7,
                           "I8": i8, "I9": i9, "I10": i10},
            "detail": {"rates": rates, "truth": {f"{w}|{v}": t for (w, v), t in truth.items()},
                       "I8_disagree": disagree,
                       "I10_causal_cells": [sum(caus), len(caus)],
                       "reference": refs, "I3_false_passes": len(fps), "I3_detected": det,
                       "I4_trend_quiet": [quiet, len(tr)], "clock": clock,
                       "pass_rate_by_world": by_world},
            "decision": decision}


PLANT_BREAKS = {"P-noturncost": "I1", "P-same-as-exec": "I2",
                "P-blind": "I3", "P-noclock": "I5", "P-shrink": "I7",
                "P-peek": "I10"}


# ── the live leg: the passes the estate holds ───────────────────────────────

def _read_csv(path: Path):
    from adaptive_apex.runtime.durable_replace import read_shared_text
    return list(csv.DictReader(io.StringIO(read_shared_text(path))))


def live_leg() -> dict:
    """Every non-hold strategy frozen at T0, replayed under each convention
    its own series can price; costs a priori as CL-476's own footing (30 bps
    a round trip equities, 5 bps fx and crypto)."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    frozen = [json.loads(l) for l in read_shared_text(
        REPO / "data" / "tester" / "t0_frozen.jsonl").splitlines() if l.strip()]
    cache = REPO / "data" / "cache"
    out, errors = [], []
    for r in frozen:
        if r.get("family") in (None, "buy_and_hold") or r["family"] not in rs.SINGLE:
            continue
        inst = r["instrument"]
        stem = inst.replace(".", "_")
        continuous = inst.endswith((".FOREX", ".CC"))
        cost = 0.0005 if continuous else 0.0030
        try:
            ohlcv = cache / f"{stem}_ohlcv.csv"
            rows = None
            if ohlcv.exists():
                rows = []
                for x in _read_csv(ohlcv):
                    try:
                        o, c, a = float(x["open"]), float(x["close"]), float(x["adjusted_close"])
                    except (KeyError, ValueError):
                        continue
                    if o > 0 and c > 0 and a > 0:
                        rows.append((x["date"], o * a / c, a))
                series = [(d, c) for d, _, c in rows]
            else:
                daily = cache / f"{stem}_daily.csv"
                series = [(x["date"], float(x["value"])) for x in _read_csv(daily)
                          if x.get("value") not in (None, "") and float(x["value"]) > 0]
            if len(series) <= WARM + 100:
                continue
            pos = fc.positions_for(rs.SINGLE[r["family"]], series, r["params"], WARM)
            closes = [c for _, c in series]
            dated = {fc.SAME_CLOSE: fc.convention_returns(series, pos, closes, cost, WARM),
                     fc.NEXT_CLOSE: fc.convention_returns(
                         series, pos, fc.fills_for(fc.NEXT_CLOSE, closes), cost, WARM)}
            why = {}
            clock_words = None
            if rows is not None:
                clock = fc.open_clock(rows, continuous=continuous)
                clock_words = {w: sum(1 for v in clock.values() if v.verdict == w)
                               for w in (fc.ALIGNED, fc.MISALIGNED, fc.SESSION_OPEN, fc.UNREAD)}
                opens = fc.usable_opens(rows, continuous=continuous)
                dated[fc.NEXT_OPEN] = fc.convention_returns(
                    series, pos, fc.fills_for(fc.NEXT_OPEN, closes, opens), cost, WARM)
            else:
                why[fc.NEXT_OPEN] = "no ohlcv file: the series carries no open column"
            why[fc.CLOSE_PLUS_LATENCY] = ("priced only in the hourly leg below, on "
                                         "the 1h cache's own window")
            hold_from = series[WARM + int((len(series) - WARM) * 0.75)][0]
            s = fc.sensitivity(dated, hold_from, why_absent=why)
            out.append({"strategy_id": r["strategy_id"], "family": r["family"],
                        "instrument": inst, "continuous": continuous,
                        "holdout_from": hold_from, "open_clock_years": clock_words,
                        "sensitivity": s.as_record()})
        except Exception as e:                       # recorded, never silent
            errors.append({"strategy_id": r.get("strategy_id"), "error": repr(e)})
    return {"state": "RAN", "passes": out, "errors": errors,
            "holds": not errors and bool(out)}


def hourly_leg() -> dict:
    """The continuous-venue live passes on decisions built from the 1h cache
    at the ruled FX close (17:00 New York, `series/fx_day`), filled 0, 1, 4
    and 24 hours later. Full window (the 1h cache starts 2020-10), not a
    holdout: the number of trades is printed beside every figure."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    from adaptive_apex.series import fx_day
    utc = dt.timezone.utc
    frozen = [json.loads(l) for l in read_shared_text(
        REPO / "data" / "tester" / "t0_frozen.jsonl").splitlines() if l.strip()]
    out = []
    for r in frozen:
        inst = r.get("instrument", "")
        if not inst.endswith(".FOREX") or r.get("family") not in rs.SINGLE:
            continue
        path = REPO / "data" / "cache" / f"{inst.replace('.', '_')}_1h.csv"
        if not path.exists():
            continue
        fine = []
        for x in _read_csv(path):
            t = dt.datetime.strptime(x["date"], "%Y-%m-%d %H:%M").replace(tzinfo=utc)
            v = float(x["value"])
            if v > 0:
                fine.append((t + dt.timedelta(hours=1), v))   # keyed by its CLOSE
        d0, d1 = fine[0][0].date(), fine[-1][0].date()
        days, d = [], d0
        while d <= d1:
            if d.weekday() < 5:
                days.append(d)
            d += dt.timedelta(days=1)
        cut = [fx_day.day_end_utc(d) for d in days]
        px = fc.latency_fills(cut, fine, dt.timedelta(0))
        keep = [(str(d), p, t) for d, p, t in zip(days, px, cut) if p is not None]
        series = [(d, p) for d, p, _ in keep]
        times = [t for *_, t in keep]
        pos = fc.positions_for(rs.SINGLE[r["family"]], series, r["params"], WARM)
        turns = sum(1 for i in pos if pos.get(i) != pos.get(i - 1, 0))
        sh = {}
        for lat in (0, 1, 4, 24):
            f = fc.latency_fills(times, fine, dt.timedelta(hours=lat))
            xs = [x for _, x in fc.convention_returns(series, pos, f, 0.0005, WARM)
                  if x is not None]
            sh[f"+{lat}h"] = round(fc.bar_sharpe(xs) * math.sqrt(260), 3)
        out.append({"strategy_id": r["strategy_id"], "family": r["family"],
                    "instrument": inst, "days": len(series), "turns": turns,
                    "first": series[WARM][0] if len(series) > WARM else None,
                    "sharpe_ann_by_latency": sh})
    return {"state": "RAN", "cells": out}


# ── main ────────────────────────────────────────────────────────────────────

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args(argv)
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        print(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
        return 2
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    results, oks = {}, []
    for s in seeds:
        r1 = run_seed(s, a.worlds, workers=a.workers)
        r2 = run_seed(s, a.worlds, workers=a.workers)
        same = (json.dumps(r1, sort_keys=True, default=str)
                == json.dumps(r2, sort_keys=True, default=str))
        r1["invariants"]["I6"] = same
        results[s] = r1
        ok = all(r1["invariants"].values())
        oks.append(ok)
        print(f"seed {s}: invariants {r1['invariants']}")
        print(f"   decision {json.dumps(r1['decision'])}")
        print(f"   rates {json.dumps(r1['detail']['rates'])}")
        print(f"   truth {json.dumps(r1['detail']['truth'])}")
    # plants: on the first seed only, each must break the invariant it names
    plants = {}
    for plant, inv in PLANT_BREAKS.items():
        rp = run_seed(seeds[0], a.worlds, plant=plant, workers=a.workers)
        plants[plant] = {"breaks": inv, "red": not rp["invariants"][inv]}
        print(f"plant {plant}: {inv} -> {rp['invariants'][inv]} "
              f"({'RED' if plants[plant]['red'] else 'NOT RED'})")
    live = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else live_leg()
    hourly = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else hourly_leg()
    live_ok = live.get("holds", False) if live["state"] == "RAN" else a.no_live
    n_red = sum(1 for p in plants.values() if p["red"])
    verdict = "GREEN" if all(oks) and n_red == len(plants) and live_ok else "RED"
    print(f"live leg: {json.dumps(live, default=str)[:6000]}")
    print(f"hourly leg: {json.dumps(hourly, default=str)[:3000]}")
    print(f"VERDICT {verdict}: {len(seeds)} seed(s), {a.worlds} worlds per cell; "
          f"{len(plants)} plants RAN, {n_red} RED; live leg {live['state']}; "
          f"prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        rec = {"prereg_sha1": sha, "results": {str(k): v for k, v in results.items()},
               "plants": plants, "live_leg": live, "hourly_leg": hourly,
               "verdict": verdict, "worlds": a.worlds}
        write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n",
                     Path(a.out) / "run_a3.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
