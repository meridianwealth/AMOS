"""CL-517 gate — the first sub-day family, its session clock, its fills, its
scope and the admission decision (F131-INTRADAY-HORIZON, session prod-e0,
2026-11-03). Pre-registered in `artifacts/cl517_intraday_2026-11-03/
preregistration.md` before its first run.

THE GAP (R3). The hunt runs daily rules on sub-day bars and scopes every newer
family to 1d. Nothing said which trading day an intraday bar belongs to or when
it closed: EODHD's 15m bar is every third 5m bar by POSITION. And the judge
priced a sub-hour decision from 1h bars, which cannot lie inside the next 15m
bar. This gate checks the family built to close the gap: Gao, Han, Li and
Zhou's (2018) intraday momentum, long only. It also checks the clock that places
its decisions, the minute-priced fill and the scope.

Invariants, each on the SHIPPED code (`scripts/run_specifications.py`,
`adaptive_apex/research/intraday_session.py`, `adaptive_apex/research/
family_scope.py`, `adaptive_apex/research/fill_convention.py`,
`scripts/loop_background.py`):

  I1  CAUSAL: at EVERY bar of a 20-trading-day window on four real series, and
      of the planted positional series, the decision from the prefix equals the
      decision from the whole series, given the same prior position.
  I2  PUBLISHED: on a planted clock-aligned US session through 2026, across
      both DST changes and its two half days, every entry lies at 15:30 New York
      (12:30 on a half day) and reads the 10:00 bar and the previous close. The
      positions equal an independent reference written in local time. On a
      planted positional series, every decision lies within one bar of those
      instants.
  I3  FILL (amendment 1, A2): on a planted CONTINUOUS world whose last
      half-hour continues the first, the gross mean per TRADE is positive by
      more than 3 se under a 60 s delay priced from planted minutes, and
      within 3 se of zero on its null world. The next-close fallback's share
      is reported, as are the planted session world's two quarter-hours.
  I4  SCOPE (amendment 2, A4, from R-CL517-1): 15m on the FX pairs is
      admitted with the symbol and interval injected; a US name WAITS ON A
      MEASURED SPREAD, spot gold is declared and not admitted, crypto and LSE
      are out, coarser bars are refused, each with its reason.
  I5  PLAN: with a bounded delay every in-session decision is executable. One
      crossing into the next session falls back by name. Without a delay, the
      old reasons stand. A 4h bar closes one hour after its stamp.
  I6  ADMISSION (D-517): the family false pass at k_new = 1 has a one-sided
      95% upper bound at or below 0.05 under the counting door.
  I7  DETERMINISM: the record is a function of the seed.
  I8  CADENCE (reported, never gated): what an hourly live cycle captures of
      the hold on real calendars.
  I9  BOUND (amendment 2, A5, R-CL517-2): every declared bound is at least
      the live loop's measured poll interval; it prices a 4h decision and
      never a 15m one; one word reverts it; a verdict priced on it WAITS ON A
      MEASURED DELAY at T2 until its venue's delay is measured, and is then
      listed for a re-run.
  I10 LOOK ORDER (amendment 2, A6, R-CL517-1 (iv)): the class with the
      better measured net edge leads; unmeasured classes follow by registry
      cost; a class opens only after every class ahead of it has a look.

Plants (each must read RED):
  --plant leak        the entry reads the session's last bar (I1)
  --plant utc         New York held at UTC-5 all year (I2)
  --plant positional  the windows found by bar count, not close instant (I2)
  --plant sign        the rule enters on a FALL (I3)
  --plant wide        scope admits every interval and suffix (I4)
  --plant fourh       a 4h bar closes four hours after its stamp (I5)
  --plant nodoor      the bar is a single look's one-sided 5% (I6)
  --plant nowait      a bound-priced verdict never waits on a measured delay (I9)
  --plant small       a 900 s bound, under the poll interval (I9)
  --plant fixedorder  the look order is the file's, whatever the edge (I10)
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import os
import sys
import zlib
from typing import Dict, List, Tuple
from zoneinfo import ZoneInfo

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

R24 = {
    "red": [
        "--plant leak: an entry reading the session's last bar moves a past decision (I1)",
        "--plant utc: a fixed UTC-5 New York misplaces every summer decision (I2)",
        "--plant positional: windows by bar count miss the instants on a positional series (I2)",
        "--plant sign: entering on a fall loses the planted continuation (I3)",
        "--plant wide: a scope admitting 1h, 1d and an unowned suffix breaks I4",
        "--plant fourh: a 4h close instant at stamp plus 4 hours breaks I5",
        "--plant nodoor: a single-look 5% bar with no cross-rule count breaks the 0.05 bound (I6)",
        "--plant nowait: a bound-priced verdict that never waits breaks I9",
        "--plant small: a bound under the live loop's poll interval breaks I9",
        "--plant fixedorder: a look order blind to the measured edge breaks I10",
    ],
    "green": [
        "I1-I7 the shipped rule, clock, scope and plan on the same series and seeds",
    ],
    "same_path": ("each plant swaps exactly one shipped function for its defective "
                  "twin on the same series and world; everything else is shared"),
    "seeds": {"fixed": [20261103, 43], "fresh": "the run day's ordinal"},
}

OUT = os.path.join(REPO, "artifacts", "cl517_intraday_2026-11-03")
NEW = "intraday_momentum"
NY = ZoneInfo("America/New_York")
UTC = _dt.timezone.utc
REAL = ("SPY.US", "AMD.US", "BTC-USD.CC", "EURUSD.FOREX")

# I6's world, fixed by the pre-registration.
K_OLD, OTHERS = 8, 6
RHO_OLD, RHO_NEW_OLD, RHO_OTHER = 0.45, 0.0, 0.2
R, U, SHIFT = 6, 0.30, 2.5


#: Every read of the live cache is cut at this instant, so a later publish
#: cannot move a record (I7): the bars a run reads are a fixed set.
REAL_END = "2026-11-01 00:00"


def _real(sym):
    """The cached 15m series of `sym` before REAL_END, through the data door.
    A read that lands on a publish in flight (the cache pair journal's
    `.pending` name, CL-351) is asked again, up to twenty times, three seconds apart."""
    import time
    from adaptive_apex.data_vendors import market_data as md
    for attempt in range(20):
        try:
            s = md.get_bars({"symbol": sym}, interval="15m", fetched_on="2026-11-03")
            break
        except FileNotFoundError:
            if attempt == 19:
                raise
            time.sleep(3.0)
    return [r for r in s if r[0] < REAL_END]


def _rs():
    import scripts.run_specifications as rs
    return rs


def _params(sym, **kw):
    rs = _rs()
    return {**rs.GRIDS[NEW][1], "symbol": sym, "interval": "15m", **kw}


# ------------------------------------------------------------------ planted worlds
def _us_days(first: _dt.date, last: _dt.date):
    """Trading days with (open, close) local from the SHIPPED calendar's own
    fields, read independently of `intraday_session` (the reference's input)."""
    from adaptive_apex.runtime.session_calendar import build_default_session_calendar
    v = build_default_session_calendar().for_venue("ibkr")
    d, out = first, []
    while d <= last:
        if d.weekday() < 5 and d not in v.holidays(d.year):
            end = v.half_day_close if d in v.half_days(d.year) else v.close_time
            out.append((d, v.open_time, end))
        d += _dt.timedelta(days=1)
    return out


def _minute_world(days, rng, *, drift: float, sigma=0.0006):
    """1-minute closes over each session: iid N(0, sigma) log returns, plus,
    over the last 30 minutes, a drift of `drift` x (the first half-hour's
    return from the previous close) spread evenly. Overnight: one N(0, 4 sigma)
    gap. Returns [(close instant UTC, price)]."""
    px, out, prev_close = 100.0, [], None
    for d, o, c in days:
        t_open = _dt.datetime.combine(d, o, tzinfo=NY).astimezone(UTC)
        t_close = _dt.datetime.combine(d, c, tzinfo=NY).astimezone(UTC)
        n = int((t_close - t_open).total_seconds() // 60)
        px *= math.exp(rng.normal(0, 4 * sigma))
        day_open_ref = prev_close if prev_close is not None else px
        r1 = None
        for k in range(1, n + 1):
            t = t_open + _dt.timedelta(minutes=k)
            step = rng.normal(0, sigma)
            if k > n - 30 and r1 is not None:
                step += drift * r1 / 30.0
            px *= math.exp(step)
            out.append((t, px))
            if k == 30:
                r1 = math.log(px / day_open_ref)
        prev_close = px
    return out


def _clock_15m(minutes, sym="SPY.US"):
    """15m bars on the clock (closing :00/:15/:30/:45), stamped by EODHD's
    convention for `sym` (close = stamp + 5 minutes)."""
    out = []
    for t, p in minutes:
        if t.minute % 15 == 0:
            stamp = t - _dt.timedelta(minutes=5)
            out.append((stamp.strftime("%Y-%m-%d %H:%M"), p))
    return out


def _positional_15m(minutes, rng, drop=0.002):
    """EODHD's cut: 5m bars (stamp = start), a few dropped at random, then
    every third BY POSITION — the phase moves at each drop."""
    five = []
    for t, p in minutes:
        if t.minute % 5 == 0 and rng.random() >= drop:
            five.append(((t - _dt.timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M"), p))
    return five[2::3]


# ------------------------------------------------------------------ I1 causal
def _decisions_causal(sym, s, p, lo, rule):
    """Every bar i >= lo: rule on s[:i+1] at i equals rule on s at i, given
    the same prior position. Returns the mismatches."""
    rs = _rs()
    pos, full = 0, {}
    for i in range(rs.WARMUP, len(s)):
        pos = rule(s, i, p, pos)
        full[i] = pos
    bad = []
    for i in range(max(lo, rs.WARMUP + 1), len(s)):
        got = rule(s[:i + 1], i, p, full[i - 1])
        if got != full[i]:
            bad.append(s[i][0])
    return bad


def _leaky(s, i, p, pos):
    """The plant (amendment 1, A3): enter when the hold's own FUTURE return
    is up — the day's last bar against the entry bar."""
    from adaptive_apex.research import intraday_session as isn
    roles = isn.roles_for(p["symbol"], p["interval"], s, open_min=p["open_min"],
                          hold_min=p["hold_min"])
    r = roles.role.get(i)
    if r == isn.HOLD:
        return pos
    if r != isn.ENTRY:
        return 0
    ref = roles.entries[i]
    if ref.held:
        return 0
    day = ref.day
    last = max(j for j, d in enumerate(roles.days) if d == day)
    return 1 if s[last][1] > s[i][1] else 0


def i1_causal(plant, seed):
    from adaptive_apex.data_vendors import market_data as md
    rs = _rs()
    rule = _leaky if plant == "leak" else rs.r_intraday_momentum
    rows, bad_total = {}, 0
    rng = np.random.default_rng([seed, 1])
    days = _us_days(_dt.date(2026, 3, 2), _dt.date(2026, 4, 30))
    pos_series = _positional_15m(_minute_world(days, rng, drift=0.0), rng)
    cases = [(sym, _real(sym)) for sym in REAL]
    cases.append(("SPY.US", pos_series))
    for k, (sym, s) in enumerate(cases):
        per_day = 96 if sym.endswith(".CC") or sym.endswith(".FOREX") else 26
        s = s[-(rs.WARMUP + 21 * per_day):]
        lo = len(s) - 20 * per_day
        bad = _decisions_causal(sym, s, _params(sym), lo, rule)
        rows[f"{sym}{'' if k < len(REAL) else ' (planted positional)'}"] = {
            "bars_checked": len(s) - max(lo, rs.WARMUP + 1), "mismatches": len(bad),
            "first": bad[:3]}
        bad_total += len(bad)
    return bad_total == 0, rows


# ------------------------------------------------------------------ I2 published
def _reference_positions(s, days):
    """Gao et al.'s rule written from their definitions in LOCAL time, with no
    use of `intraday_session`: long at the bar closing 30 minutes before the
    close iff the bar closing 30 minutes after the open is above the previous
    session's last close; flat at every other bar."""
    import scripts.run_specifications as rs
    local = []
    for stamp, p in s:
        t = (_dt.datetime.strptime(stamp, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
             + _dt.timedelta(minutes=5)).astimezone(NY)
        local.append((t, p))
    info = {d: (o, c) for d, o, c in days}
    by_day: Dict[_dt.date, Dict[_dt.time, float]] = {}
    for t, p in local:
        by_day.setdefault(t.date(), {})[t.time()] = p
    out, prev_close = {}, None
    sig = {}
    for d in sorted(by_day):
        o, c = info[d]
        base = _dt.datetime.combine(d, o)
        t10 = (base + _dt.timedelta(minutes=30)).time()
        entry = (_dt.datetime.combine(d, c) - _dt.timedelta(minutes=30)).time()
        p10 = by_day[d].get(t10)
        if prev_close is not None and p10 is not None:
            sig[(d, entry)] = p10 > prev_close
        prev_close = by_day[d].get(c)
    for i in range(rs.WARMUP, len(s)):
        t = local[i][0]
        out[i] = 1 if sig.get((t.date(), t.time()), False) else 0
    return out


def i2_published(plant, seed):
    from adaptive_apex.research import intraday_session as isn
    rs = _rs()
    rng = np.random.default_rng([seed, 2])
    days = _us_days(_dt.date(2026, 1, 5), _dt.date(2026, 12, 31))
    minutes = _minute_world(days, rng, drift=0.0)
    clock = _clock_15m(minutes)
    rule = rs.r_intraday_momentum
    saved = {}
    if plant == "utc":
        saved["bounds"] = isn.SessionClock.bounds

        def _bounds_utc5(self, day):
            b = saved["bounds"](self, day)
            if b is None or self.kind != isn.SESSION:
                return b
            fixed = _dt.timezone(_dt.timedelta(hours=-5))
            o = b[0].astimezone(NY).replace(tzinfo=None)
            c = b[1].astimezone(NY).replace(tzinfo=None)
            return (o.replace(tzinfo=fixed).astimezone(UTC),
                    c.replace(tzinfo=fixed).astimezone(UTC))
        isn.SessionClock.bounds = _bounds_utc5
        isn._ROLES.clear()
    if plant == "positional":
        saved["roles"] = isn.decision_roles

        def _by_count(symbol, interval, stamps, *, open_min, hold_min,
                      confirm_min=30, clock=None):
            real = saved["roles"](symbol, interval, stamps, open_min=open_min,
                                  hold_min=hold_min, confirm_min=confirm_min,
                                  clock=clock)
            # the windows by COUNT: the 2nd bar of the day ends the first
            # window, the day's 3rd-from-last bar is the entry
            role, entries, idx_by_day = {}, {}, {}
            for i, d in enumerate(real.days):
                if d is not None:
                    idx_by_day.setdefault(d, []).append(i)
            prev = None
            for d in sorted(idx_by_day):
                idx = idx_by_day[d]
                if len(idx) >= 4 and prev is not None:
                    e = idx[-3]
                    entries[e] = isn.EntryRefs(day=d, open_end=idx[1],
                                               prev_close=prev[-1], confirm_start=None)
                    role[e] = isn.ENTRY
                prev = idx
            return isn.Roles(role, entries, real.close_at, real.days, {})
        isn.decision_roles = _by_count
        isn._ROLES.clear()
    try:
        p = _params("SPY.US")
        pos, mism = 0, 0
        ref = _reference_positions(clock, days)
        for i in range(rs.WARMUP, len(clock)):
            pos = rule(clock, i, p, pos)
            mism += pos != ref[i]
        roles = isn.roles_for("SPY.US", "15m", clock, open_min=30, hold_min=30)
        wrong_instant = 0
        half = {d for d, o, c in days if c != _dt.time(16, 0)}
        for e, ref_e in roles.entries.items():
            t = roles.close_at[e].astimezone(NY)
            want = _dt.time(12, 30) if ref_e.day in half else _dt.time(15, 30)
            ok = t.time() == want
            if ref_e.open_end is not None:
                ok &= roles.close_at[ref_e.open_end].astimezone(NY).time() == _dt.time(10, 0)
            wrong_instant += not ok
        # the positional series: within one bar of each instant
        pser = _positional_15m(minutes, rng)
        proles = isn.roles_for("SPY.US", "15m", pser, open_min=30, hold_min=30)
        off = 0
        step = _dt.timedelta(minutes=15)
        for e, ref_e in proles.entries.items():
            t = proles.close_at[e].astimezone(NY)
            c = _dt.datetime.combine(t.date(), _dt.time(12, 30) if ref_e.day in half
                                     else _dt.time(15, 30), tzinfo=NY)
            ok = c - step < t <= c
            if ref_e.open_end is not None:
                t10 = proles.close_at[ref_e.open_end].astimezone(NY)
                c10 = _dt.datetime.combine(t.date(), _dt.time(10, 0), tzinfo=NY)
                ok &= c10 - step < t10 <= c10
            off += not ok
        n_dst = sum(1 for e in roles.entries.values()
                    if e.day in (_dt.date(2026, 3, 9), _dt.date(2026, 11, 2)))
        ok = (mism == 0 and wrong_instant == 0 and off == 0
              and len(roles.entries) >= 240 and n_dst == 2)
        return ok, {"days": len(days), "entries_clock": len(roles.entries),
                    "position_mismatches_vs_reference": mism,
                    "entries_off_instant_clock": wrong_instant,
                    "entries_positional": len(proles.entries),
                    "entries_off_one_bar_positional": off,
                    "half_days": sorted(str(d) for d in half),
                    "dst_mondays_entered": n_dst}
    finally:
        if "bounds" in saved:
            isn.SessionClock.bounds = saved["bounds"]
        if "roles" in saved:
            isn.decision_roles = saved["roles"]
        isn._ROLES.clear()


# ------------------------------------------------------------------ I3 fill
def _utc_days(first: _dt.date, last: _dt.date):
    """Every UTC day, as (date, open UTC, close UTC): a 24/7 venue's day."""
    d, out = first, []
    while d <= last:
        o = _dt.datetime.combine(d, _dt.time(0), UTC)
        out.append((d, o, o + _dt.timedelta(days=1)))
        d += _dt.timedelta(days=1)
    return out


def _minute_world_utc(days, rng, *, drift: float, sigma=0.0006):
    """`_minute_world` on a continuous venue: no overnight gap, the day ends at
    00:00 UTC, the continuation planted over its last 30 minutes."""
    px, out, prev_close = 100.0, [], None
    for d, t_open, t_close in days:
        n = int((t_close - t_open).total_seconds() // 60)
        ref = prev_close if prev_close is not None else px
        r1 = None
        steps = rng.normal(0, sigma, n)
        for k in range(1, n + 1):
            step = steps[k - 1]
            if k > n - 30 and r1 is not None:
                step += drift * r1 / 30.0
            px *= math.exp(step)
            out.append((t_open + _dt.timedelta(minutes=k), px))
            if k == 30:
                r1 = math.log(px / ref)
        prev_close = px
    return out


def _binance_15m(minutes):
    """15m bars on the clock, stamped by Binance's convention (the open)."""
    return [((t - _dt.timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M"), p)
            for t, p in minutes if t.minute % 15 == 0]


def _plan_for(sym, s, minutes, latency_s):
    """The SHIPPED plan builders with the minute store swapped for planted
    minutes: `_intraday_session_plan` for a session venue, `_continuous_plan`
    for a continuous one; with no delay, `plan_fills` as the loop calls it."""
    import scripts.loop_background as lb
    from adaptive_apex.research import fill_convention as fc
    vc = fc.venue_class_for(sym)
    if latency_s is None:
        return fc.plan_fills(s, venue_class=vc, interval="15m")
    saved = lb._fine_for
    lb._fine_for = lambda *_a, **_k: (list(minutes), "planted minutes")
    try:
        inp = (("execution_delay", "planted"),)
        if vc == fc.SESSION:
            return lb._intraday_session_plan(sym, s, "15m", "2026-11-03", latency_s,
                                             "planted", inp)
        return lb._continuous_plan(sym, s, "15m", "2026-11-03", latency_s,
                                   "planted", inp)
    finally:
        lb._fine_for = saved


def _per_trade(sym, s, plan, rule_fn=None):
    """(mean, se, n) of the gross P&L per TRADE (amendment 1, A2): a trade
    runs from the bar after its entry decision to the bar holding its exit
    fill, summed; `single_returns` with the plan is the shipped arithmetic."""
    rs = _rs()
    saved = rs.SINGLE[NEW]
    if rule_fn is not None:
        rs.SINGLE[NEW] = rule_fn
    try:
        p = _params(sym)
        r = rs.single_returns({sym: s}, NEW, p, 0.0, fills={sym: plan})
        fn = rs.SINGLE[NEW]
        pos, path = 0, {}
        for i in range(rs.WARMUP, len(s)):
            pos = fn(s, i, p, pos)
            path[i] = pos
    finally:
        rs.SINGLE[NEW] = saved
    bar = {rs.WARMUP + j: x for j, x in enumerate(r)}
    trades, i = [], rs.WARMUP + 1
    while i < len(s):
        if path.get(i) and not path.get(i - 1):
            k = i + 1
            while k < len(s) and path.get(k):
                k += 1
            trades.append(sum(bar.get(j, 0.0) for j in range(i + 1, min(k + 2, len(s)))))
            i = k
        i += 1
    if len(trades) < 30:
        return 0.0, float("inf"), len(trades)
    a = np.asarray(trades)
    return float(a.mean()), float(a.std(ddof=1) / math.sqrt(len(a))), len(a)


def _on_fall(s, i, p, pos):
    """The plant: enter when the first half-hour FELL."""
    from adaptive_apex.research import intraday_session as isn
    roles = isn.roles_for(p["symbol"], p["interval"], s, open_min=p["open_min"],
                          hold_min=p["hold_min"])
    r = roles.role.get(i)
    if r == isn.HOLD:
        return pos
    if r != isn.ENTRY:
        return 0
    ref = roles.entries[i]
    if ref.held:
        return 0
    return 1 if s[ref.open_end][1] < s[ref.prev_close][1] else 0


def _rounded(x):
    return {k: (round(v, 8) if isinstance(v, float) else v) for k, v in x.items()}


def i3_fill(plant, seed):
    """Amendment 1, A2. The criterion is on the CONTINUOUS world; the session
    world's two quarter-hours are reported."""
    rng = np.random.default_rng([seed, 3])
    rule = _on_fall if plant == "sign" else None
    out = {}
    worlds = (("continuous", "BTC-USD.CC",
               _utc_days(_dt.date(2025, 1, 1), _dt.date(2025, 12, 31)),
               _minute_world_utc, _binance_15m),
              ("session", "SPY.US", _us_days(_dt.date(2024, 1, 2), _dt.date(2025, 12, 31)),
               _minute_world, _clock_15m))
    for name, sym, days, world, cut in worlds:
        for kind, drift in (("edge", 0.6), ("null", 0.0)):
            m = world(days, rng, drift=drift)
            s = cut(m)
            lat = _per_trade(sym, s, _plan_for(sym, s, m, 60.0), rule)
            nxt = _per_trade(sym, s, _plan_for(sym, s, m, None), rule)
            out[f"{name}_{kind}"] = {
                "delay_60s": _rounded({"mean": lat[0], "se": lat[1], "n": lat[2]}),
                "next_close": _rounded({"mean": nxt[0], "se": nxt[1], "n": nxt[2]})}
    for name in ("continuous", "session"):
        e = out[f"{name}_edge"]
        d, n = e["delay_60s"]["mean"], e["next_close"]["mean"]
        out[f"{name}_fallback_share_of_delay"] = round(n / d, 4) if d else None
    e, z = out["continuous_edge"]["delay_60s"], out["continuous_null"]["delay_60s"]
    ok = e["mean"] > 3 * e["se"] and abs(z["mean"]) <= 3 * z["se"]
    return ok, out


# ------------------------------------------------------------------ I4 scope
def i4_scope(plant):
    from adaptive_apex.research import family_scope as fs
    ctx = fs.ScopeContext(root=REPO, pass_equities=(), aux={}, vix={})
    decide = ctx.decide
    if plant == "wide":
        decide = lambda fam, sym, iv, dd: fs.Scope(True, "wide", {"symbol": sym, "interval": iv})
    want_in = [("EURUSD.FOREX", "15m"), ("CHFZAR.FOREX", "15m")]
    want_out = [("SPY.US", "15m", "WAITING ON A MEASURED SPREAD"),
                ("BTC-USD.CC", "15m", "no venue class"),
                ("XAUUSD.FOREX", "15m", "declared, not admitted"),
                ("ISUS.LSE", "15m", "no venue class"),
                ("EURUSD.FOREX", "1h", "cannot carry"),
                ("EURUSD.FOREX", "4h", "cannot carry"),
                ("EURUSD.FOREX", "1d", "cannot carry")]
    rows, ok = {}, True
    for sym, iv in want_in:
        sc = decide(NEW, sym, iv, "2026-11-03")
        good = sc.applies and dict(sc.params or {}) == {"symbol": sym, "interval": iv}
        rows[f"{sym} {iv}"] = ("in" if sc.applies else "out", sc.reason)
        ok &= bool(good)
    for sym, iv, why in want_out:
        sc = decide(NEW, sym, iv, "2026-11-03")
        rows[f"{sym} {iv}"] = ("in" if sc.applies else "out", sc.reason)
        ok &= (not sc.applies) and why in str(sc.reason)
    return ok, rows


# ------------------------------------------------------------------ I5 plan
def i5_plan(plant, seed):
    import scripts.loop_background as lb
    from adaptive_apex.research import fill_convention as fc
    from adaptive_apex.research import intraday_session as isn
    rng = np.random.default_rng([seed, 5])
    days = _us_days(_dt.date(2026, 10, 5), _dt.date(2026, 10, 30))
    m = _minute_world(days, rng, drift=0.0)
    s = _clock_15m(m)
    plan = _plan_for("SPY.US", s, m, 60.0)
    # ~~boundary = sum(1 for r in plan.reasons if r == fc.SESSION_BOUNDARY)~~
    # struck 2026-11-06, CL-521: R-CL521-3 (Hussain, ledger addendum 1065) retires
    # that fallback, so a decision at the session's end is marked held instead.
    # The check is re-pointed to the ruling: still one per session boundary.
    boundary = sum(plan.past_close)
    other = {r for r in plan.reasons[1:] if r}
    nolat_s = fc.plan_fills(s, venue_class=fc.SESSION, interval="15m")
    nolat_c = fc.plan_fills(s, venue_class=fc.CONTINUOUS, interval="15m")
    saved = dict(isn.CLOSE_AFTER_STAMP["eodhd"])
    if plant == "fourh":
        isn.CLOSE_AFTER_STAMP["eodhd"]["4h"] = _dt.timedelta(hours=4)
    try:
        cu, _ = lb._intraday_close_instants("EURUSD.FOREX", [("2026-10-05 07:00", 1.0)], "4h")
        four_ok = cu["2026-10-05 07:00"] == _dt.datetime(2026, 10, 5, 8, 0, tzinfo=UTC)
    finally:
        isn.CLOSE_AFTER_STAMP["eodhd"].update(saved)
    ok = (boundary == len(days) - 1 and not other and plan.n_executable == len(s) - 1
          and set(nolat_s.reasons[1:]) == {fc.INTRADAY_SESSION}
          and set(nolat_c.reasons[1:]) == {fc.NO_LATENCY} and four_ok)
    return ok, {"bars": len(s), "days": len(days), "executable": plan.n_executable,
                "session_boundary": boundary, "other_reasons": sorted(other),
                "no_delay_session": sorted(set(nolat_s.reasons[1:])),
                "no_delay_continuous": sorted(set(nolat_c.reasons[1:])),
                "fourh_close_is_stamp_plus_1h": four_ok}


# ------------------------------------------------------------------ I6 admission
def _cov(k_new):
    k = K_OLD + k_new + OTHERS
    c = np.full((k, k), RHO_OTHER)
    t = K_OLD + k_new
    c[:K_OLD, :K_OLD] = RHO_OLD
    c[:K_OLD, K_OLD:t] = c[K_OLD:t, :K_OLD] = RHO_NEW_OLD
    np.fill_diagonal(c, 1.0)
    return np.linalg.cholesky(c)


def _door_crit(L, looked, seed, draws=400_000):
    rng = np.random.default_rng([seed, L.shape[0], len(looked)])
    z = rng.standard_normal((draws, L.shape[0])) @ L.T
    return float(np.quantile(np.maximum(z[:, looked].max(1), 0.0), 0.95))


def _run(k_new, crit, edge_in, rng, L, reps):
    """CL-473's I6 arithmetic (scripts/mc_cl473_swing_families.py `_run`),
    re-bound to this world's constants: R re-asks, a judged share U, a
    variant that once fails is never judged again."""
    t = K_OLD + k_new
    fw = pw = 0
    for _ in range(reps):
        if edge_in == "old":
            e_var = int(rng.integers(K_OLD))
        elif edge_in == "new":
            e_var = K_OLD + int(rng.integers(k_new))
        else:
            e_var = -1
        failed = np.zeros(t, dtype=bool)
        any_false = hit = False
        for _r in range(R):
            stat = (L @ rng.standard_normal(L.shape[0]))[:t]
            if e_var >= 0:
                stat[e_var] += SHIFT
            judged = rng.random(t) < U
            for v in range(t):
                if failed[v] or not judged[v]:
                    continue
                if stat[v] > crit:
                    if v == e_var:
                        hit = True
                    else:
                        any_false = True
                else:
                    failed[v] = True
        fw += any_false
        pw += hit
    return fw / reps, pw / reps


def _prereg_ok():
    with open(os.path.join(OUT, "preregistration.md"), "rb") as fh:
        got = hashlib.sha1(fh.read().replace(b"\r\n", b"\n")).hexdigest()
    with open(os.path.join(OUT, "prereg_sha1.txt"), encoding="utf-8") as fh:
        return got == fh.read().strip(), got


def _upper(p, reps):
    return p + 1.645 * math.sqrt(max(p * (1 - p), 1e-12) / reps)


def i6_admission(seed, plant, reps=4000):
    ok_hash, h = _prereg_ok()
    if not ok_hash:
        return False, {"refused": f"preregistration.md hashes to {h}, not the recorded sha1"}
    rows = {}
    for k_new in (0, 1):
        L = _cov(k_new)
        t = K_OLD + k_new
        looked = list(range(t + OTHERS))
        crit = _door_crit(L, looked, seed)
        rng = np.random.default_rng([seed, zlib.crc32(f"I6|{k_new}".encode())])
        fw, _ = _run(k_new, crit, None, rng, L, reps)
        _, p_old = _run(k_new, crit, "old", rng, L, reps)
        p_new = _run(k_new, crit, "new", rng, L, reps)[1] if k_new else None
        rows[k_new] = {"door_crit_z": round(crit, 4), "fwer_null": round(fw, 4),
                       "fwer_upper95": round(_upper(fw, reps), 4),
                       "power_old_edge": round(p_old, 4),
                       "power_new_edge": None if p_new is None else round(p_new, 4)}
    L = _cov(1)
    crit_u = _door_crit(L, list(range(K_OLD)) + list(range(K_OLD + 1, K_OLD + 1 + OTHERS)), seed)
    rng = np.random.default_rng([seed, zlib.crc32(b"I6|uncounted")])
    fw_u, _ = _run(1, crit_u, None, rng, L, reps)
    se = math.sqrt(max(rows[1]["fwer_null"] * (1 - rows[1]["fwer_null"]), 1e-12) / reps)
    decision = ("ADMIT k_new=1" if rows[1]["fwer_upper95"] <= 0.05
                else "default arm: no admission")
    counted = rows[1]
    if plant == "nodoor":
        rng = np.random.default_rng([seed, zlib.crc32(b"I6|nodoor")])
        fw_p, _ = _run(1, 1.6449, None, rng, _cov(1), reps)
        counted = {**rows[1], "fwer_null": round(fw_p, 4),
                   "fwer_upper95": round(_upper(fw_p, reps), 4)}
    ok = counted["fwer_upper95"] <= 0.05
    return ok, {"world": {"k_old": K_OLD, "others": OTHERS, "reasks": R, "judged_share": U,
                          "shift": SHIFT, "rho_old": RHO_OLD, "rho_new_old": RHO_NEW_OLD,
                          "rho_other": RHO_OTHER, "reps": reps},
                "by_k_new": rows, "uncounted_twin_fwer": round(fw_u, 4),
                "uncounted_twin_crit_z": round(crit_u, 4),
                "uncounted_twin_above_counted_by_2se": fw_u > rows[1]["fwer_null"] + 2 * se,
                "read": counted if plant else None, "D-517": decision,
                "prereg_sha1": h}


# ------------------------------------------------------------------ I8 cadence
def i8_cadence():
    """Reported only. On the cached SPY and BTC 15m series (the last two
    years), each entry decision's close instant against an hourly cycle at
    each of 60 one-minute phases: the share of entries acted on before the
    hold ends, the mean share of the hold captured, and (session venue) the
    share of exits filled after the session's close."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.research import intraday_session as isn
    out = {}
    for sym in ("SPY.US", "BTC-USD.CC"):
        s = [r for r in _real(sym) if r[0] >= "2024-11-01"]
        roles = isn.roles_for(sym, "15m", s, open_min=30, hold_min=30)
        clock = isn.SessionClock(sym)
        acted = cap = late_exit = n = 0
        for e, ref in roles.entries.items():
            t_dec = roles.close_at[e]
            close = clock.bounds(ref.day)[1]
            hold_start = close - _dt.timedelta(minutes=30)
            for phase in range(60):
                base = t_dec.replace(minute=phase, second=0)
                order = base if base >= t_dec else base + _dt.timedelta(hours=1)
                n += 1
                if order < close:
                    acted += 1
                    cap += (close - max(order, hold_start)).total_seconds() / 1800.0
                exit_dec = close - _dt.timedelta(minutes=15)
                xb = exit_dec.replace(minute=phase, second=0)
                x = xb if xb >= exit_dec else xb + _dt.timedelta(hours=1)
                late_exit += x > close
        out[sym] = {"entries": len(roles.entries), "cycle_s": 3600,
                    "share_acted_before_close": round(acted / n, 4),
                    "mean_share_of_hold_captured": round(cap / n, 4),
                    "share_exits_after_close": round(late_exit / n, 4)}
    return True, out


# ------------------------------------------------------------------ I9 bound
#: The live loop's measured poll interval (amendment 2, A5): 24 tester cycles
#: a day on each of 2026-10-24 to 2026-11-02 (data/tester/loop_progress.jsonl).
POLL_S = 3600.0


def _fourh(days, rng):
    """A planted 4h continuous series (EODHD's positional cut: close = stamp
    + 1h) and its 1h finer bars, from a minute world on UTC days."""
    m = _minute_world_utc(days, rng, drift=0.0)
    hourly = [(t, p) for t, p in m if t.minute == 0]
    four = [((t - _dt.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"), p)
            for t, p in hourly if t.hour % 4 == 0]
    return four, hourly, m


def i9_bound(plant, seed):
    import scripts.loop_background as lb
    from adaptive_apex.research import fill_convention as fc
    from adaptive_apex.testing.promotion_judge import t2_promotion_gate
    rng = np.random.default_rng([seed, 9])
    saved = {"bounds": dict(fc.DELAY_BOUNDS), "policy": fc.DELAY_BOUND_POLICY,
             "wait": fc.delay_wait_reason, "fine": lb._fine_for,
             "load": lb.json.loads}
    if plant == "small":
        fc.DELAY_BOUNDS["ibkr"] = fc.DelayBound(900.0, "plant", "under the poll")
    if plant == "nowait":
        fc.delay_wait_reason = lambda row, rec: None
    out, ok = {}, True
    try:
        floor_ok = all(b.seconds >= POLL_S for b in fc.DELAY_BOUNDS.values())
        out["bounds_s"] = {k: b.seconds for k, b in fc.DELAY_BOUNDS.items()}
        days = _utc_days(_dt.date(2026, 6, 1), _dt.date(2026, 6, 20))
        four, hourly, minutes = _fourh(days, rng)
        fifteen = _binance_15m(minutes)

        def _plan(series, interval, fine):
            lb._fine_for = lambda *_a, **_k: (list(fine), "planted")
            p = lb.REPO / "data" / "live" / "execution_delay.json"
            cls = type(p)
            orig = cls.exists          # the class's own function, never p's bound method
            try:
                cls.exists = lambda self, *a, **k: False if self == p else orig(self, *a, **k)
                return lb._judge_fill_plan("EURUSD.FOREX", series, interval, "2026-11-03")
            finally:
                cls.exists = orig
        p4 = _plan(four, "4h", hourly)
        p15 = _plan(fifteen, "15m", minutes)
        fc.DELAY_BOUND_POLICY = "next_close"
        p4r = _plan(four, "4h", hourly)
        fc.DELAY_BOUND_POLICY = saved["policy"]
        # amendment 3, A7: the twin is the loop with no bound declared at all
        fc.DELAY_BOUNDS.clear()
        p4n = _plan(four, "4h", hourly)
        fc.DELAY_BOUNDS.update(saved["bounds"])
        if plant == "small":
            fc.DELAY_BOUNDS["ibkr"] = fc.DelayBound(900.0, "plant", "under the poll")
        four_ok = p4.target == fc.CLOSE_PLUS_BOUND and p4.n_executable > 0
        r15 = set(p15.reasons[1:])
        # ~~fifteen_ok = p15.n_executable == 0 and r15 <= {fc.NO_FINE, fc.SESSION_BOUNDARY}~~
        # struck 2026-11-06, CL-521: that clause pinned the fallback R-CL521-2
        # (Hussain, ledger addendum 1064) retires, and it is re-pointed to the
        # ruling, never to a build's convenience: a 15m decision under an hour's
        # bound now fills at the same series' close, carried by the late column.
        fifteen_ok = bool(p15.fill_bar) and p15.n_executable > 0 and r15 <= {"", fc.NO_FINE}
        revert_ok = (p4r.n_executable == 0 and p4r.inner == p4n.inner
                     and p4r.executable == p4n.executable
                     and p4r.reasons == p4n.reasons)
        row = {"strategy_id": "PLANT-1", "instrument": "EURUSD.FOREX", "interval": "4h",
               "fill_convention": {"plan": p4.as_record()}}
        wait = fc.delay_wait_reason(row, None)
        gate = t2_promotion_gate(parity_streak_unbroken=True, paper_trade_count=40,
                                 expected_trade_range=(1, 10 ** 6),
                                 paper_shortfall_mean_bps=1.0, cost_dial_bps=50.0,
                                 pooled_shortfalls_bps=[1.0] * 40,
                                 measured_delay_absent_reason=wait)
        measured = {"as_of": "2026-11-03", "summaries": {
            "ibkr/ENTRY": {"p90_upper_s": 40.0}, "ibkr/EXIT": {"p90_upper_s": 45.0}}}
        after = fc.delay_wait_reason(row, measured)
        due = fc.bound_rejudges_due([row], measured)
        wait_ok = (bool(wait) and wait.startswith("WAITS ON A MEASURED DELAY")
                   and not gate.passed
                   and gate.conditions.get("f_measured_delay_if_bound") is False
                   and after is None and len(due) == 1)
        ok = floor_ok and four_ok and fifteen_ok and revert_ok and wait_ok
        out.update({"floor_ok": floor_ok, "fourh_executable": p4.n_executable,
                    "fourh_target": p4.target, "fifteen_reasons": sorted(r15),
                    "revert_reasons": sorted(set(p4r.reasons[1:])),
                    "wait_reason": (wait or "")[:80], "gate_passed": gate.passed,
                    "after_measured": after, "rejudges_due": len(due)})
    finally:
        fc.DELAY_BOUNDS.clear()
        fc.DELAY_BOUNDS.update(saved["bounds"])
        fc.DELAY_BOUND_POLICY = saved["policy"]
        fc.delay_wait_reason = saved["wait"]
        lb._fine_for = saved["fine"]
    return ok, out


# ------------------------------------------------------------------ I10 look order
def i10_order(plant):
    from adaptive_apex.research import intraday_scope as isc
    scope = isc.load(REPO)
    cost = {"EURUSD.FOREX": 12.4, "CHFSGD.FOREX": 19.55, "CHFZAR.FOREX": 12.31,
            "SPY.US": 11.8, "AMD.US": 14.0}

    def _cost(sym, _on):
        return cost.get(sym)

    def _row(sym, sr):
        return {"family": NEW, "instrument": sym,
                "performance": {"holdout": {"sharpe_annualised": sr}}}
    rows = [_row("EURUSD.FOREX", -0.4), _row("CHFZAR.FOREX", -0.2),
            _row("SPY.US", 0.3)]
    order_fn = isc.look_order
    if plant == "fixedorder":
        def order_fn(sc, rows, *, as_of, cost_of=None, root="."):
            return [isc.OrderRow(c.name, k + 1, False, None, 0, None, "file order")
                    for k, c in enumerate(sc.admitted_classes())]
    measured = order_fn(scope, rows, as_of="2026-11-03", cost_of=_cost)
    empty = order_fn(scope, [], as_of="2026-11-03", cost_of=_cost)
    names = [r.name for r in measured]
    gate_closed, _w = isc.opened(names[-1], measured, {})
    gate_open, _w2 = isc.opened(names[-1], measured, {names[0]: 1})
    ok = (names[:2] == ["us_equity", "fx"]
          and all(not r.measured for r in empty)
          and [r.name for r in empty] == ["fx", "us_equity"]
          and not gate_closed and gate_open)
    return ok, {"measured_order": [r.as_record() for r in measured],
                "empty_order": [r.as_record() for r in empty],
                "last_closed_without_look": not gate_closed,
                "last_open_after_look": gate_open}


# ------------------------------------------------------------------ driver
def run(seed, plant, only=None):
    ok, res = {}, {}
    steps = (("I1", lambda: i1_causal(plant, seed)),
             ("I2", lambda: i2_published(plant, seed)),
             ("I3", lambda: i3_fill(plant, seed)),
             ("I4", lambda: i4_scope(plant)),
             ("I5", lambda: i5_plan(plant, seed)),
             ("I6", lambda: i6_admission(seed, plant)),
             ("I9", lambda: i9_bound(plant, seed)),
             ("I10", lambda: i10_order(plant)),
             ("I8", i8_cadence))
    for name, fn in steps:
        if only and name not in only:
            continue
        ok[name], res[name] = fn()
    return ok, res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261103)
    ap.add_argument("--plant", default=None)
    ap.add_argument("--only", default=None, help="comma-separated invariants")
    ap.add_argument("--run-on", default=None, help="the run day, for the fresh seed")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    only = set(a.only.split(",")) if a.only else None
    seed = a.seed
    if a.run_on and a.seed == -1:
        seed = _dt.date.fromisoformat(a.run_on).toordinal()
    ok, res = run(seed, a.plant, only)
    if not a.plant and (only is None or "I7" in only):
        ok2, res2 = run(seed, None, {"I4", "I5"})
        ok["I7"] = json.dumps(res2, sort_keys=True, default=str) == json.dumps(
            {k: res[k] for k in ("I4", "I5")}, sort_keys=True, default=str)
    gated = {k: v for k, v in ok.items() if k != "I8"}
    verdict = "GREEN" if all(gated.values()) else "RED"
    record = {"gate": "mc_cl517_intraday_family", "seed": seed, "plant": a.plant,
              "verdict": verdict, "ok": ok, "results": res}
    text = json.dumps(record, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(json.dumps({"verdict": verdict, "ok": ok, "seed": seed, "plant": a.plant}))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
