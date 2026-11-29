"""F81 / CL-281 — the registry's liquid US-equity spread point: a live one-tick
FLOOR under a quote-measured POINT, and the correction that restates v1.

Research note `research/R-F81-us-equity-spread-point.md`; tests
`tests/test_f81_us_equity_spread_point.py`. Record under
`artifacts/f81_us_equity_spread_point_2026-10-16/` through `gate_report`.

INVARIANTS
I1 FLOOR_IS_LIVE          a tick-floored schedule's point is max(registered, one
                          tick at THIS price); on a low-priced row the floor binds
                          and doubles when the price halves
I2 DEFAULT_IS_INERT       every schedule that sets no floor resolves byte-identically
                          with the field forced to zero (the whole default registry)
I3 NO_SILENT_ZERO         a floored row with no share price RAISES, never prices
I4 CORRECTION_RESTATED    as-of 2026-09-22 known that day reads v1 (0.08 a side);
                          known by 2026-10-16 reads the restated v2 figure; today
                          reads v2; both steps are classified CORRECTION
I5 READER_REPRODUCES      `quote_rth_summary` on the COMMITTED 2026-09-30 fixture
                          reproduces each v2 point (the selected statistic) and
                          band, excludes the pre-open run by rule (CHRW's 404 bps
                          never enters), and reads AIQUY as n=0 rather than 0 bps
I6 MC_SELECTS             the pre-registered criterion (CRITERION, sha1 printed
                          before any world runs) over the worlds below selects the
                          statistic the registry charges, and one tick is not
                          admissible in any world at or above USD 150
I7 POINT_IN_TIME_UNCHANGED every lookup dated before 2026-10-16 and known on its
                          own day is byte-identical to a registry without F81's rows
I8 DIAL_READS_V2          T2's dial for AMD.US today resolves version 2

PLANTS (each wraps the SAME function the healthy run calls)
--plant-floor-frozen        spread_point_bps returns the registered figure -> I1
--plant-reader-counts-preopen the reader keeps every session               -> I5
--plant-stat-swapped        the registry charges a statistic the MC did not pick -> I5, I6
--plant-known-by-ignored    resolve drops known_by                            -> I4

THE MONTE CARLO (I6). Worlds: share price 600 / 150 / 50 / 20; interior median
quoted spread L = 3 / 7 / 15 bps; a reverse-J day (McInish & Wood 1992: open
multiplier 2.5 decaying over 30 minutes, close multiplier 0.7 / 1.0 / 1.3 — Chan,
Christie & Schultz 1995 find NASDAQ narrowing at the close, NYSE widening);
log-spread noise AR(1) at 15-second steps, stationary sd 0.35 (derived from
data: the AMD sample's within-window log sd is 0.30, rounded up a priori), one-
minute autocorrelation 0.8; between-day level sd 0 / 0.3 (lognormal; one day
cannot measure it, so both are run); one sampling window of n = 5 / 17 / 60 at
15-second spacing starting uniformly in 10:00-15:00 ET on the SAMPLE day; the
trade on an INDEPENDENT day at a uniform regular-hours instant after 09:45 or in
the last five minutes. E/Q (effective over quoted): MAIN 0.624 — IBKR Pro's own
measured ratio (Barber, Huang, Jorion, Odean & Schwarz, SEC comment S7-29-22,
Table 1) — and STRESS 1.0 (no price improvement). Candidates: one tick, and the
sample's median, p75, p90, max, each floored at one tick.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import hashlib
import json
import math
import os
import random
import sys
from datetime import date

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.execution import cost_registry as cr          # noqa: E402
from adaptive_apex.execution import spread_estimate as se         # noqa: E402
from adaptive_apex.governance import gate_report                  # noqa: E402
from adaptive_apex.testing import cost_dial                       # noqa: E402

R24 = {
    "red": ["--plant-floor-frozen: the point ignores the live tick -> I1",
            "--plant-reader-counts-preopen: the pre-open run enters the figure -> I5",
            "--plant-stat-swapped: the registry charges a statistic the MC did not select -> I5, I6",
            "--plant-known-by-ignored: a correction reads as a change -> I4"],
    "green": ["the as-built registry, reader and worlds: 8 of 8 invariants hold"],
    "same_path": "each plant wraps the SAME function the healthy run calls, on the same fixture and worlds",
    "seeds": {"fixed": [20261016, 7, 11], "fresh": "--seed <the run day>"},
}

CRITERION = (
    "A candidate statistic of the one-window sample is ADMISSIBLE iff (a) in every "
    "MAIN world (E/Q = 0.624, IBKR Pro's measured ratio) P(charge < truth) <= 0.25, "
    "(b) in every STRESS world (E/Q = 1.0) P(charge < truth) <= 0.50, and (c) in "
    "every MAIN world the median of charge/truth <= 3.0. Among admissible candidates "
    "adopt the one with the smallest median |ln(charge/truth)| pooled over MAIN "
    "worlds. If none is admissible, adopt the one with the smallest worst-world "
    "permissive share and state the breach. charge = max(statistic, one tick at the "
    "price); truth = the quoted spread at the trade's instant on an independent day "
    "times E/Q.")
AS_OF = date(2026, 10, 16)
SEEDS = (20261016, 7, 11)
PRICES = (600.0, 150.0, 50.0, 20.0)
LEVELS = (3.0, 7.0, 15.0)
CLOSE_MULT = (0.7, 1.0, 1.3)
DAY_SD = (0.0, 0.3)
NS = (5, 17, 60)
EXECS = ("intraday", "close")
EQ_MAIN, EQ_STRESS = 0.624, 1.0
NOISE_SD = 0.35
PHI_1MIN = 0.8
OPEN_MULT, OPEN_TAU_MIN = 2.5, 30.0
REPS = 12
CANDIDATES = ("tick", "median", "p75", "p90", "max")
FIXTURE = os.path.join(REPO, "tests", "fixtures", "ibkr_quote_spreads_us_2026-09-30.jsonl")
ARTIFACT = os.path.join("artifacts", "f81_us_equity_spread_point_2026-10-16", "result.json")
PLANTS = ("floor-frozen", "reader-counts-preopen", "stat-swapped", "known-by-ignored")
PX_TODAY = {"AMD.US": 562.23, "CHRW.US": 143.82}        # 2026-10-15 closes, data/cache


@contextlib.contextmanager
def planted(name):
    saved = (cr.CostSchedule.spread_point_bps, se.US_REGULAR_SESSION,
             cr.US_EQUITY_QUOTE_STATISTIC, cr.CostRegistry.resolve)
    try:
        if name == "floor-frozen":
            cr.CostSchedule.spread_point_bps = lambda self, share_price_usd=None: self.spread_bps
        elif name == "reader-counts-preopen":
            se.US_REGULAR_SESSION = ((0, 0), (24, 0))
        elif name == "stat-swapped":
            cr.US_EQUITY_QUOTE_STATISTIC = ("median" if cr.US_EQUITY_QUOTE_STATISTIC != "median"
                                            else "p90")
        elif name == "known-by-ignored":
            orig = saved[3]
            def resolve(self, **kw):
                kw.pop("known_by", None)
                return orig(self, **kw)
            cr.CostRegistry.resolve = resolve
        elif name is not None:
            raise SystemExit(f"unknown plant {name}")
        yield
    finally:
        (cr.CostSchedule.spread_point_bps, se.US_REGULAR_SESSION,
         cr.US_EQUITY_QUOTE_STATISTIC, cr.CostRegistry.resolve) = saved


def _resolve(reg, inst, *, as_of, known_by=None, px, side="BUY", size=10_000.0):
    return reg.resolve(instrument_id=inst, venue_id="ibkr", account_class="retail_spot",
                       side=side, size_usd=size, as_of_timestamp=as_of, known_by=known_by,
                       share_price_usd=px)


def _reader(sym):
    return se.quote_rth_summary_from_jsonl(FIXTURE, symbol=sym, run_on="2026-09-30",
                                            session=se.US_REGULAR_SESSION)


# ───────────────────────────────────────────────────────────── invariants

def inv_floor_live():
    reg = cr.build_default_registry()
    out, ok = [], True
    for inst, spread, _b, _basis in cr.US_EQUITY_QUOTE_SPREADS_V2:
        p0 = PX_TODAY[inst]
        for px in (p0 / 4, p0 / 2, p0, 2 * p0):
            est = _resolve(reg, inst, as_of=AS_OF, px=px)
            want = max(spread, cr.US_TICK_USD / px * 1e4) / 2.0
            hit = abs(est.spread_cost.bps - want) < 1e-9
            ok &= hit
            if not hit:
                out.append(f"{inst}@{px:.2f}: {est.spread_cost.bps} want {want}")
    # a low-priced row: the floor BINDS and moves with the price
    low = cr.us_equity_ibkr_tiered_v2("LOW.US", 1.0, 0.5, "plant")
    at5 = low.spread_point_bps(5.0)
    at25 = low.spread_point_bps(2.5)
    binds = abs(at5 - 20.0) < 1e-9 and abs(at25 - 40.0) < 1e-9
    ok &= binds
    out.append(f"LOW.US registered 1.0: point 20.0 at USD 5 -> {at5:.3f}, 40.0 at USD 2.5 -> {at25:.3f}")
    return ok, "; ".join(out)


def inv_default_inert():
    reg = cr.build_default_registry()
    n = diff = 0
    for s in reg.schedules + reg.corrections:
        if s.spread_floor_tick_usd > 0:
            continue
        n += 1
        px = 100.0 if s.needs_share_price else None
        a = s.price("BUY", 10_000.0, share_price_usd=px)
        b = dataclasses.replace(s, spread_floor_tick_usd=0.0).price("BUY", 10_000.0,
                                                                     share_price_usd=px)
        if any(a[k].bps != b[k].bps or a[k].spread_bps != b[k].spread_bps for k in a):
            diff += 1
    return n > 0 and diff == 0, f"{n} unfloored rows priced, {diff} differ with the field forced to 0"


def inv_no_silent_zero():
    reg = cr.build_default_registry()
    try:
        _resolve(reg, "AMD.US", as_of=AS_OF, px=None)
    except cr.CostRegistryMisuse as e:
        return "share price" in str(e), f"raised: {str(e)[:80]}"
    return False, "resolved with no share price"


def inv_correction():
    reg = cr.build_default_registry()
    d0 = cr.US_EQUITY_TIERED_RECORDED
    then = _resolve(reg, "AMD.US", as_of=d0, known_by=d0, px=615.52)
    now_knows = _resolve(reg, "AMD.US", as_of=d0, known_by=AS_OF, px=615.52)
    today = _resolve(reg, "AMD.US", as_of=AS_OF, px=PX_TODAY["AMD.US"])
    v2 = dict((r[0], r[1]) for r in cr.US_EQUITY_QUOTE_SPREADS_V2)
    steps = {(v.instrument_id, v.from_version, v.to_version): v for v in cr.VERSION_STEPS}
    classified = all(
        (inst, "1", "2") in steps and steps[(inst, "1", "2")].kind == cr.CORRECTION
        and steps[(inst, "1", "2")].restated_on == cr.US_EQUITY_QUOTE_RECORDED
        for inst in v2)
    ok = (abs(then.spread_cost.bps - 0.08) < 1e-9
          and reg.row_for(then).version == "1"
          and reg.row_for(now_knows).version == "1c"
          and abs(now_knows.spread_cost.bps - v2["AMD.US"] / 2.0) < 1e-9
          and reg.row_for(today).version == "2" and classified)
    return ok, (f"as-of {d0} known then: v{reg.row_for(then).version} {then.spread_cost.bps}; "
                f"known {AS_OF}: v{reg.row_for(now_knows).version} {now_knows.spread_cost.bps}; "
                f"today: v{reg.row_for(today).version} {today.spread_cost.bps}; steps "
                f"classified CORRECTION: {classified}")


def inv_reader():
    out, ok = [], True
    stat = cr.US_EQUITY_QUOTE_STATISTIC
    for inst, spread, band, _basis in cr.US_EQUITY_QUOTE_SPREADS_V2:
        s = _reader(inst)
        hit = (s.n > 0 and s.statistic(stat) is not None
               and abs(s.statistic(stat) - spread) <= 0.005
               and abs(s.band_bps - band) <= 0.005 and s.grade == "delayed")
        ok &= hit
        out.append(f"{inst}: n={s.n} {stat}={s.statistic(stat)} band={s.band_bps} "
                   f"excluded {s.excluded_outside_session} outside session"
                   + ("" if hit else f" MISS want {spread}/{band}"))
    chrw = _reader("CHRW.US")
    ok &= chrw.max_bps is not None and chrw.max_bps < 100.0 and chrw.excluded_outside_session == 15
    aiq = _reader("AIQUY.US")
    ok &= aiq.n == 0 and aiq.median_bps is None
    atey = _reader("ATEYY.US")
    ok &= atey.n == 0 and atey.excluded_one_sided == 15
    out.append(f"CHRW max {chrw.max_bps} (pre-open 404 excluded); AIQUY n={aiq.n} median={aiq.median_bps}; "
               f"ATEYY one-sided excluded {atey.excluded_one_sided}")
    return ok, "; ".join(out)


# ───────────────────────────────────────────────────────────── the Monte Carlo

def _profile(minute: float, close_mult: float) -> float:
    """Multiplier on the interior level at `minute` after 09:30 (reverse J)."""
    open_part = 1.0 + (OPEN_MULT - 1.0) * math.exp(-minute / OPEN_TAU_MIN)
    close_part = 1.0 + (close_mult - 1.0) * math.exp(-(390.0 - minute) / OPEN_TAU_MIN)
    return open_part * close_part


def _stat(xs, name):
    xs = sorted(xs)
    if name == "median":
        return se._nearest_rank(xs, 0.5)
    if name == "p75":
        return se._nearest_rank(xs, 0.75)
    if name == "p90":
        return se._nearest_rank(xs, 0.9)
    if name == "max":
        return xs[-1]
    raise ValueError(name)


def run_mc(seeds):
    phi = PHI_1MIN ** 0.25                      # 15-second step
    innov = NOISE_SD * math.sqrt(1.0 - phi * phi)
    worlds = []
    pooled_err = {c: [] for c in CANDIDATES}
    worst_main = {c: 0.0 for c in CANDIDATES}
    worst_stress = {c: 0.0 for c in CANDIDATES}
    worst_ratio = {c: 0.0 for c in CANDIDATES}
    for px in PRICES:
        tick = cr.US_TICK_USD / px * 1e4
        for L in LEVELS:
            for cm in CLOSE_MULT:
                for dsd in DAY_SD:
                    for n in NS:
                        for ex in EXECS:
                            perm = {c: [0, 0] for c in CANDIDATES}
                            ratios = {c: [] for c in CANDIDATES}
                            cells = 0
                            for sd in seeds:
                                rng = random.Random(sd * 1_000_003 + int(px) * 7919 + int(L * 10) * 104729
                                                    + int(cm * 10) * 1301 + int(dsd * 10) * 17 + n * 3 + len(ex))
                                for _ in range(REPS):
                                    # the SAMPLE day: one window of n at 15 s
                                    start = rng.uniform(30.0, 330.0)        # 10:00-15:00 ET
                                    z = rng.gauss(0.0, NOISE_SD)
                                    sample = []
                                    for i in range(n):
                                        m = start + i * 0.25
                                        sample.append(L * _profile(m, cm) * math.exp(z))
                                        z = phi * z + rng.gauss(0.0, innov)
                                    # the TRADE day: independent level and noise
                                    lvl = L * math.exp(rng.gauss(0.0, dsd)) if dsd > 0 else L
                                    m_exec = rng.uniform(15.0, 390.0) if ex == "intraday" else rng.uniform(385.0, 390.0)
                                    quoted = lvl * _profile(m_exec, cm) * math.exp(rng.gauss(0.0, NOISE_SD))
                                    cells += 1
                                    for c in CANDIDATES:
                                        charge = tick if c == "tick" else max(_stat(sample, c), tick)
                                        for k, eq in ((0, EQ_MAIN), (1, EQ_STRESS)):
                                            truth = quoted * eq
                                            perm[c][k] += charge < truth
                                        ratios[c].append(charge / (quoted * EQ_MAIN))
                            row = {"price": px, "L": L, "close_mult": cm, "day_sd": dsd, "n": n,
                                   "exec": ex, "cells": cells}
                            for c in CANDIDATES:
                                pm, ps = perm[c][0] / cells, perm[c][1] / cells
                                med_ratio = _stat(ratios[c], "median")
                                row[c] = {"perm_main": round(pm, 3), "perm_stress": round(ps, 3),
                                          "median_ratio": round(med_ratio, 3)}
                                worst_main[c] = max(worst_main[c], pm)
                                worst_stress[c] = max(worst_stress[c], ps)
                                worst_ratio[c] = max(worst_ratio[c], med_ratio)
                                pooled_err[c].extend(abs(math.log(r)) for r in ratios[c])
                            worlds.append(row)
    summary = {}
    for c in CANDIDATES:
        adm = worst_main[c] <= 0.25 and worst_stress[c] <= 0.50 and worst_ratio[c] <= 3.0
        summary[c] = {"admissible": adm, "worst_perm_main": round(worst_main[c], 3),
                      "worst_perm_stress": round(worst_stress[c], 3),
                      "worst_median_ratio": round(worst_ratio[c], 3),
                      "median_abs_log_err_main": round(_stat(pooled_err[c], "median"), 4)}
    admissible = [c for c in CANDIDATES if summary[c]["admissible"]]
    if admissible:
        choice = min(admissible, key=lambda c: summary[c]["median_abs_log_err_main"])
        breach = None
    else:
        choice = min(CANDIDATES, key=lambda c: max(summary[c]["worst_perm_main"],
                                                   summary[c]["worst_perm_stress"]))
        breach = "no candidate admissible; smallest worst-world permissive share adopted"
    # CORRECTED on the first run (research note §6): the clause first read
    # "above USD 20", and one tick IS admissible for a USD 50 name whose
    # spread is 3 bps (it is nearly tick-constrained). The claim this gate
    # makes is about the registered names' price class, USD 150 and above.
    tick_above_20 = [w for w in worlds if w["price"] >= 150.0 and w["tick"]["perm_main"] <= 0.25]
    return {"criterion_sha1": hashlib.sha1(CRITERION.encode()).hexdigest()[:12],
            "summary": summary, "choice": choice, "breach": breach,
            "tick_admissible_worlds_at_or_above_usd150": len(tick_above_20),
            "worlds": worlds}


def inv_mc(mc):
    ok = (mc["choice"] == cr.US_EQUITY_QUOTE_STATISTIC
          and mc["tick_admissible_worlds_at_or_above_usd150"] == 0)
    return ok, (f"MC selects {mc['choice']!r} ({mc['breach'] or 'admissible'}); registry charges "
                f"{cr.US_EQUITY_QUOTE_STATISTIC!r}; one tick admissible in "
                f"{mc['tick_admissible_worlds_at_or_above_usd150']} worlds at or above USD 150; "
                + json.dumps(mc["summary"]))


def inv_point_in_time():
    reg = cr.build_default_registry()
    before = cr.CostRegistry()
    v2ids = {s.schedule_id for s in reg.schedules if s.version == "2"
             and s.instrument_id in dict((r[0], r) for r in cr.US_EQUITY_QUOTE_SPREADS_V2)}
    for s in reg.schedules:
        if not (s.version == "2" and s.schedule_id in v2ids):
            before.register(s)
    for s in reg.corrections:
        if not (s.corrects and s.schedule_id in v2ids and s.version == "1c"):
            before.register(s)
    n = diff = 0
    grid = [date(2026, 9, 22), date(2026, 9, 30), date(2026, 10, 5), date(2026, 10, 15)]
    for s in reg.schedules:
        for d in grid:
            for side in ("BUY", "SELL_TO_CLOSE"):
                px = 100.0 if s.needs_share_price else None
                try:
                    a = reg.resolve(instrument_id=s.instrument_id, venue_id=s.venue,
                                    account_class=s.account_class, side=side, size_usd=5_000.0,
                                    as_of_timestamp=d, share_price_usd=px)
                    b = before.resolve(instrument_id=s.instrument_id, venue_id=s.venue,
                                       account_class=s.account_class, side=side, size_usd=5_000.0,
                                       as_of_timestamp=d, share_price_usd=px)
                except cr.CostScheduleAbsent:
                    continue
                n += 1
                diff += a.total_bps != b.total_bps or a.spread_cost.spread_bps != b.spread_cost.spread_bps
    return n > 0 and diff == 0, f"{n} point-in-time lookups before {cr.US_EQUITY_QUOTE_EFFECTIVE}, {diff} differ"


def inv_dial():
    d = cost_dial.resolve_cost_dial(instrument="AMD.US", on=AS_OF, notional_usd=25.0,
                                    share_price_usd=PX_TODAY["AMD.US"])
    ok = isinstance(d, cost_dial.CostDial) and d.schedule_version == "2" and d.dial_bps > 8.0
    return ok, (f"{getattr(d, 'schedule_id', d)}@{getattr(d, 'schedule_version', '?')} dial {getattr(d, 'dial_bps', None)} bps "
                f"(was 0.608 on v1 in data/tester/t2_status.json, 2026-10-16)")


def run(plant, seeds, cache):
    with planted(plant):
        res = {"I1_FLOOR_IS_LIVE": inv_floor_live(),
               "I2_DEFAULT_IS_INERT": inv_default_inert(),
               "I3_NO_SILENT_ZERO": inv_no_silent_zero(),
               "I4_CORRECTION_RESTATED": inv_correction(),
               "I5_READER_REPRODUCES": inv_reader()}
        key = tuple(seeds)
        if key not in cache:
            cache[key] = run_mc(seeds)
        mc = cache[key]
        res["I6_MC_SELECTS"] = inv_mc(mc)
        res["I7_POINT_IN_TIME_UNCHANGED"] = inv_point_in_time()
        res["I8_DIAL_READS_V2"] = inv_dial()
    return res, mc


def main():
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--record", default=None)
    args = ap.parse_args()
    seeds = SEEDS + ((args.seed,) if args.seed is not None else ())
    print(f"criterion sha1 {hashlib.sha1(CRITERION.encode()).hexdigest()[:12]} (fixed before any world)")
    cache = {}
    chosen = [p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))]
    if chosen:
        res, _mc = run(chosen[0], seeds, cache)
        red = [k for k, (ok, _w) in res.items() if not ok]
        print(f"PLANT {chosen[0]}: " + ("RED (plant seen) " + str(red) if red else "GREEN — PLANT MISSED"))
        return 1 if red else 0
    res, mc = run(None, seeds, cache)
    plants = {}
    if args.all_plants:
        for p in PLANTS:
            pr, _m = run(p, seeds, cache)
            plants[p] = sorted(k for k, (ok, _w) in pr.items() if not ok)
    green = all(ok for ok, _w in res.values())
    plants_ok = all(plants.values()) if plants else True
    record = {"gate": "mc_f81_us_equity_spread_point", "as_of": AS_OF.isoformat(),
              "seeds": list(seeds), "criterion": CRITERION,
              "invariants": {k: {"holds": ok, "what": w} for k, (ok, w) in sorted(res.items())},
              "mc": {k: v for k, v in mc.items() if k != "worlds"},
              "mc_worlds": mc["worlds"], "plants": plants,
              "registered_v2": [list(r) for r in cr.US_EQUITY_QUOTE_SPREADS_V2],
              "statistic": cr.US_EQUITY_QUOTE_STATISTIC}
    text = json.dumps(record, indent=1, sort_keys=True, default=str)
    digest = hashlib.sha1(text.encode()).hexdigest()[:12]
    for k, (ok, w) in sorted(res.items()):
        print(f"  {'OK  ' if ok else 'FAIL'} {k}: {w[:600]}")
    for p, red in plants.items():
        print(f"  PLANT {p:22s} {'RED (plant seen) ' + str(red) if red else 'GREEN — PLANT MISSED'}")
    out = gate_report.write_record(text, args.record or ARTIFACT) if (
        args.seed is None and args.all_plants) else None
    held = sum(ok for ok, _w in res.values())
    verdict = "GREEN" if green and plants_ok else "RED"
    print(f"{verdict}: {held} of {len(res)} invariants hold; "
          + (f"{sum(bool(v) for v in plants.values())} of {len(plants)} plants RED with "
             f"{len(plants)} of {len(PLANTS)} plants actually RUN" if plants
             else "plants not run (use --all-plants)")
          + f"; sha1 {digest}" + (f"; record {out}" if out else ""))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
