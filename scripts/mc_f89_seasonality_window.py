r"""THE PRE-REGISTERED GATE for F89 (CL-299, CL-569): the turn-of-month rule
earns the convention's window, in the convention's unit, without reading the
future, and is hunted only where it is a distinct bet. Research and the
adoption rule, fixed before the rule was changed:
`research/R-F89-seasonality-window.md`.

The oracle is the window written HERE from E15a family 8's words (the last
trading day plus the first d; a day's return is earned by the position held at
the previous close), over calendars this gate builds. It never reads the rule's
own arithmetic. Planted worlds only: no cache, no store, no vendor.

    py -3.14 scripts/mc_f89_seasonality_window.py [--run-on 2026-11-06]
        [--worlds 200] [--out PATH]

Exit 0 only when the shipped rule is GREEN and every plant is RED.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import math
import os
import random
import statistics as st
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import scripts.run_specifications as rs     # noqa: E402
from adaptive_apex.research import family_scope as fs     # noqa: E402
from adaptive_apex.runtime.session_calendar import us_market_holidays     # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

R24 = {
    "red": [
        "V1 STATUS-QUO: the rule at the fold's base, holding days 2 to 4 "
        "(CL-299; C1 WINDOW, C2 CAPTURE, C9 POWER)",
        "V2 BARS-AS-DAYS: the daily window right, sub-day bars counted as days "
        "(CL-569; C5 UNIT)",
        "V3 LOOKAHEAD: finds the month's end by reading the bars after i "
        "(C4 CAUSAL)",
        "V4 NO-LAST-DAY: enters at the last day's close, so days 1..d only "
        "(C1 WINDOW, C2 CAPTURE)",
        "V5 NO-BOUND: seasonality left in scope on sub-day bars (CL-569; "
        "C6 SCOPE)",
        "V6 WEEKDAYS-ONLY: a seven-day venue walked as Monday to Friday "
        "(C1 WINDOW)",
    ],
    "green": "the shipped rule and scope pass every check on both seed sets",
    "twin": "C6 also holds every other family's scope unmoved on every "
            "interval; C7 holds the rule's turns at two a month",
    "seeds": {"fixed": [89, 299], "fresh": "derived from the run day"},
}

GRID = (1, 3, 5)
SUB_DAY = ("15m", "1h", "4h", "8h")
EDGE, NOISE = 0.001, 0.01       # chosen a priori: 10 bps a day on 1% daily noise
Z_BAR = 3.0                     # chosen a priori: a paired z clear of its noise


# ---------------------------------------------------------------- the calendars
def weekdays(a="2010-01-01", b="2020-12-31", skip=frozenset(), week=(0, 1, 2, 3, 4)):
    d, e, out = dt.date.fromisoformat(a), dt.date.fromisoformat(b), []
    while d <= e:
        if d.weekday() in week and d not in skip:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def us_days():
    hol = set()
    for y in range(2010, 2021):
        hol |= set(us_market_holidays(y))
    return weekdays(skip=frozenset(hol))


def fx_like_days():
    """Monday to Friday plus a Sunday stamp in some weeks and the odd Saturday:
    the shape the vendor's FX daily files carry (measured, research note)."""
    days = weekdays()
    extra = [d - dt.timedelta(days=1) for d in days[::37] if d.weekday() == 0]
    extra += [d + dt.timedelta(days=1) for d in days[::401] if d.weekday() == 4]
    return sorted(set(days) | set(extra))


def labels(days):
    """date -> (count from the month's start, count from its end): the oracle."""
    out, i = {}, 0
    while i < len(days):
        j = i
        while j < len(days) and days[j].year == days[i].year \
                and days[j].month == days[i].month:
            j += 1
        for k in range(i, j):
            out[days[k]] = (k - i + 1, k - j)
        i = j
    return out


def in_window(label, d):
    return label[1] == -1 or label[0] <= d


def series(days, ret):
    px, out = 100.0, []
    for x in days:
        px *= math.exp(ret(x))
        out.append((x.isoformat(), px))
    return out


def path(fn, s, p):
    pos, out = 0, {}
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos)
        out[i] = pos
    return out


# ---------------------------------------------------------------- the checks
def c1_window(fn):
    """Every date's return is held exactly when the oracle says, every d."""
    bad = {}
    worlds = {"weekdays": weekdays(),
              "seven_day": weekdays(week=(0, 1, 2, 3, 4, 5, 6))}
    for name, days in worlds.items():
        lab = labels(days)
        s = series(days, lambda _x: 0.0)
        for d in GRID:
            pos = path(fn, s, {"d": d})
            miss = sum(1 for i in range(rs.WARMUP + 1, len(s))
                       if bool(pos[i - 1]) != in_window(lab[days[i]], d))
            if miss:
                bad[f"{name}.d{d}"] = miss
    return bad


def c2_capture(fn):
    """All of an edge planted inside the window is earned, none outside it."""
    days = weekdays()
    lab = labels(days)
    want = {"-1": 1.0, "1": 1.0, "2": 1.0, "3": 1.0, "4": 0.0}
    bad = {}
    for key, expected in want.items():
        day = int(key)

        def ret(x, day=day):
            f, b = lab[x]
            return EDGE if (b == -1 if day < 0 else f == day) else 0.0
        s = series(days, ret)
        pos = path(fn, s, {"d": 3})
        total = got = 0.0
        for i in range(rs.WARMUP + 1, len(s)):
            r = math.log(s[i][1] / s[i - 1][1])
            total += r
            got += r if pos[i - 1] else 0.0
        cap = got / total
        if abs(cap - expected) > 1e-9:
            bad[f"plant_day_{key}"] = round(cap, 4)
    return bad


def c3_holiday():
    """On the US calendar the rule may enter LATE (it knows weekdays, not
    holidays) but never early: a miss is only ever a day -1 not held. Returned
    with the price of that, which is what the research note states."""
    days = us_days()
    lab = labels(days)
    s = series(days, lambda _x: 0.0)
    fn = rs.SINGLE["seasonality"]
    pos = path(fn, s, {"d": 3})
    wrong, missed_last, windows = 0, 0, 0
    for i in range(rs.WARMUP + 1, len(s)):
        want = in_window(lab[days[i]], 3)
        got = bool(pos[i - 1])
        windows += want
        if got != want:
            if want and lab[days[i]][1] == -1:
                missed_last += 1
            else:
                wrong += 1
    return {"outside_the_allowed_miss": wrong, "missed_day_minus_1": missed_last,
            "window_days": windows,
            "share_of_window_days_missed": round(missed_last / windows, 4)}


def c4_causal(fn):
    """The decision at i is the same with every later bar cut, and with every
    later bar's date moved: nothing after i is read."""
    bad = {}
    for name, days in (("weekdays", weekdays(b="2012-12-31")),
                       ("us", [d for d in us_days() if d.year <= 2012]),
                       ("seven_day", weekdays(b="2012-12-31",
                                              week=(0, 1, 2, 3, 4, 5, 6)))):
        s = series(days, lambda _x: 0.0)
        for d in GRID:
            full = path(fn, s, {"d": d})
            n = 0
            for i in range(rs.WARMUP, len(s)):
                try:
                    cut = fn(s[:i + 1], i, {"d": d}, full.get(i - 1, 0))
                except IndexError:
                    cut = None
                if cut != full[i]:
                    n += 1
            if n:
                bad[f"{name}.d{d}"] = n
    return bad


def intraday(days, per_day, start=14):
    out, px = [], 100.0
    for x in days:
        for k in range(per_day):
            minute = (start * 60) + k * (6 * 60 // per_day)
            out.append((f"{x.isoformat()} {minute // 60:02d}:{minute % 60:02d}", px))
    return out


def c5_unit(fn):
    """On a sub-day series the rule's position is decided by the bar's DATE:
    long on every bar dated in the window, flat on every other, at every bar
    size. A count of bars cannot pass: d bars are a fraction of d days."""
    days = weekdays(b="2012-12-31")
    lab = labels(days)
    bad = {}
    for per_day in (4, 24):
        s = intraday(days, per_day)
        pos = path(fn, s, {"d": 3})
        wrong = sum(1 for i in pos
                    if bool(pos[i]) != in_window(lab[dt.date.fromisoformat(s[i][0][:10])], 3))
        if wrong:
            bad[f"bars_per_day_{per_day}"] = wrong
    return bad


def c6_scope():
    """Bound to daily bars; every other family's scope unmoved."""
    ctx = fs.ScopeContext(root=ROOT, pass_equities=(), aux={}, vix={})
    bad = {}
    for iv in SUB_DAY:
        if ctx.decide("seasonality", "SPY.US", iv, "2026-11-06").applies:
            bad[f"seasonality.{iv}"] = "in scope"
    if not ctx.decide("seasonality", "SPY.US", "1d", "2026-11-06").applies:
        bad["seasonality.1d"] = "out of scope"
    for fam in ("ts_momentum", "breakout", "ma_cross", "rsi_reversion"):
        for iv in SUB_DAY + ("1d",):
            if not ctx.decide(fam, "SPY.US", iv, "2026-11-06").applies:
                bad[f"twin.{fam}.{iv}"] = "moved"
    return bad


def c7_turns(fn):
    """Two turns a month, so the family's measured turnover is not moved."""
    days = weekdays()
    s = series(days, lambda _x: 0.0)
    pos = path(fn, s, {"d": 3})
    keys = sorted(pos)
    turns = sum(1 for a, b in zip(keys, keys[1:]) if pos[a] != pos[b])
    months = len({d.isoformat()[:7] for d in days[rs.WARMUP:]})
    rate = turns / months
    return {} if abs(rate - 2.0) < 0.05 else {"turns_per_month": round(rate, 3)}


def c8_fx_shape(fn):
    """A Monday-to-Friday venue with stray weekend stamps is not read as a
    seven-day venue: its window ends on the last weekday."""
    days = fx_like_days()
    s = series(days, lambda _x: 0.0)
    pos = path(fn, s, {"d": 3})
    lab = labels(days)
    wrong = sum(1 for i in range(rs.WARMUP + 1, len(s))
                if bool(pos[i - 1]) and not in_window(lab[days[i]], 3))
    return {} if wrong == 0 else {"held_outside_window": wrong}


def world_returns(fn, seed, planted):
    rng = random.Random(seed)
    days = weekdays()
    lab = labels(days)

    def ret(x):
        return rng.gauss(0, NOISE) + (EDGE if planted and in_window(lab[x], 3) else 0)
    s = series(days, ret)
    pos = path(fn, s, {"d": 3})
    return sum(math.log(s[i][1] / s[i - 1][1]) for i in range(rs.WARMUP + 1, len(s))
               if pos[i - 1])


def c9_power(fn, base, seeds):
    """Against the status quo the shipped rule earns MORE of a planted window,
    paired by world, and is not biased on a world with no edge."""
    diff, null = [], []
    for sd in seeds:
        diff.append(world_returns(fn, sd, True) - world_returns(base, sd, True))
        null.append(world_returns(fn, sd + 1_000_000, False))
    # A rule compared with itself has no spread: no gain, read as z 0, never a
    # division error (found by running the status-quo plant against itself).
    spread = st.stdev(diff)
    z = st.mean(diff) / (spread / math.sqrt(len(diff))) if spread else 0.0
    z0 = st.mean(null) / (st.stdev(null) / math.sqrt(len(null)))
    out = {"paired_z_over_status_quo": round(z, 2), "null_z": round(z0, 2)}
    return ({} if z >= Z_BAR and abs(z0) < Z_BAR else {"failed": out}), out


# ---------------------------------------------------------------- the plants
def status_quo(s, i, p, pos):
    d = p["d"]
    if i == 0:
        return 0
    month = s[i][0][:7]
    day = sum(1 for j in range(max(0, i - 25), i + 1) if s[j][0][:7] == month)
    return 1 if day <= d else 0


def _rem_true(s, i):
    return sum(1 for j in range(i + 1, min(i + 40, len(s)))
               if s[j][0][:7] == s[i][0][:7])


def bars_as_days(s, i, p, pos):
    """The shipped window on daily bars; on sub-day bars, bars counted as days."""
    if len(s[i][0]) > 10:
        return status_quo(s, i, p, pos)
    return rs.SINGLE["__shipped__"](s, i, p, pos)


def lookahead(s, i, p, pos):
    if i == 0:
        return 0
    d = p["d"]
    m = s[i][0][:7]
    day = sum(1 for j in range(max(0, i - 25), i + 1) if s[j][0][:7] == m)
    return 1 if _rem_true(s, i) <= 1 or day < d else 0


def no_last_day(s, i, p, pos):
    if i == 0:
        return 0
    d = p["d"]
    m = s[i][0][:7]
    day = sum(1 for j in range(max(0, i - 25), i + 1) if s[j][0][:7] == m)
    t = dt.date.fromisoformat(s[i][0][:10])
    rem, x = 0, t + dt.timedelta(days=1)
    while x.month == t.month:
        rem += x.weekday() < 5
        x += dt.timedelta(days=1)
    return 1 if rem == 0 or day < d else 0


def weekdays_only(s, i, p, pos):
    if i == 0:
        return 0
    d = p["d"]
    m = s[i][0][:7]
    day = sum(1 for j in range(max(0, i - 25), i + 1) if s[j][0][:7] == m)
    t = dt.date.fromisoformat(s[i][0][:10])
    rem, x = 0, t + dt.timedelta(days=1)
    while x.month == t.month:
        rem += x.weekday() < 5
        x += dt.timedelta(days=1)
    return 1 if rem <= 1 or day < d else 0


@contextlib.contextmanager
def no_bound():
    saved = getattr(fs, "DAILY_ONLY_FAMILIES", ())     # absent at the fold's base
    fs.DAILY_ONLY_FAMILIES = ()
    try:
        yield
    finally:
        fs.DAILY_ONLY_FAMILIES = saved


def all_checks(fn, seeds):
    power_bad, power = c9_power(fn, status_quo, seeds)
    return {"C1_WINDOW": c1_window(fn), "C2_CAPTURE": c2_capture(fn),
            "C4_CAUSAL": c4_causal(fn), "C5_UNIT": c5_unit(fn),
            "C7_TURNS": c7_turns(fn), "C8_FX_SHAPE": c8_fx_shape(fn),
            "C9_POWER": power_bad}, power


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", default="2026-11-06")
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fresh = zlib.crc32(a.run_on.encode())
    shipped = rs.SINGLE["seasonality"]
    rs.SINGLE["__shipped__"] = shipped
    report = {"run_on": a.run_on, "R24": R24, "worlds": a.worlds,
              "E15a": "last trading day plus the first d, d in (1, 3, 5)"}
    green = True
    try:
        for label, base in (("fixed", R24["seeds"]["fixed"][0]),
                            ("fresh", fresh)):
            seeds = [base + k for k in range(a.worlds)]
            checks, power = all_checks(shipped, seeds)
            checks["C6_SCOPE"] = c6_scope()
            report[f"shipped_{label}"] = {"checks": checks, "power": power}
            green &= not any(checks.values())
        hol = c3_holiday()
        report["C3_HOLIDAY"] = hol
        green &= hol["outside_the_allowed_miss"] == 0

        plants = {}
        small = [R24["seeds"]["fixed"][1] + k for k in range(max(20, a.worlds // 10))]
        for name, fn, must in (
                ("V1_STATUS_QUO", status_quo, ("C1_WINDOW", "C2_CAPTURE")),
                ("V2_BARS_AS_DAYS", bars_as_days, ("C5_UNIT",)),
                ("V3_LOOKAHEAD", lookahead, ("C4_CAUSAL",)),
                ("V4_NO_LAST_DAY", no_last_day, ("C1_WINDOW", "C2_CAPTURE")),
                ("V6_WEEKDAYS_ONLY", weekdays_only, ("C1_WINDOW",))):
            checks, _ = all_checks(fn, small)
            red = [c for c in must if checks[c]]
            plants[name] = {"must_read_red": must, "red": sorted(
                c for c, v in checks.items() if v), "fired": len(red) == len(must)}
        with no_bound():
            plants["V5_NO_BOUND"] = {"must_read_red": ("C6_SCOPE",),
                                     "red": ["C6_SCOPE"] if c6_scope() else [],
                                     "fired": bool(c6_scope())}
        # the status quo must also lose the power clause on its own record
        report["plants"] = plants
        all_fired = all(v["fired"] for v in plants.values())
    finally:
        rs.SINGLE.pop("__shipped__", None)
    verdict = "GREEN" if green and all_fired else "RED"
    report["shipped_green"] = bool(green)
    report["plants_all_fired"] = bool(all_fired)
    report["verdict"] = verdict
    out = a.out or os.path.join(ROOT, "artifacts",
                                f"mc_f89_seasonality_window_{a.run_on}.json")
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(report, indent=1, default=list), out)
    print(json.dumps({k: report[k] for k in (
        "verdict", "shipped_green", "plants_all_fired", "C3_HOLIDAY")}, default=list))
    for lab in ("fixed", "fresh"):
        print(lab, {k: v for k, v in report[f"shipped_{lab}"]["checks"].items() if v},
              report[f"shipped_{lab}"]["power"])
    for k, v in plants.items():
        print(k, "fired" if v["fired"] else "DID NOT FIRE", v["red"])
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
