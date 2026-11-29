r"""CL-521 question (ii): price the same sub-day decisions three ways under a delay
bound, against 1-minute truth at decision + bound. Research only. The
pre-registration is `research/R-CL521-ii-bound-pricing.md` §0, fixed before this
first ran. One week, three instruments; it reads prices and no strategy's return.

    py -3.14 scripts/measure_cl521_ii_bound_pricing.py [--out PATH]
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import os
import random
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True

from adaptive_apex.data_vendors import market_data as md            # noqa: E402
from adaptive_apex.research import intraday_session as isn          # noqa: E402
from adaptive_apex.research.fill_convention import positions_for    # noqa: E402
from adaptive_apex.runtime.durable_replace import open_shared       # noqa: E402
from adaptive_apex.series import minute_bars as mb                  # noqa: E402
import scripts.run_specifications as rs                             # noqa: E402

UTC = dt.timezone.utc
SYMBOLS = ("SPY.US", "EURUSD.FOREX", "BTC-USD.CC")
BOUNDS = (900, 1800, 3660)
SEEDS = (521, 11, 20261104)
CANDIDATES = ("1_same_series", "2_coarser_1h", "3_next_close")
WIN_START = dt.datetime(2026, 10, 26, tzinfo=UTC)
WIN_END = dt.datetime(2026, 10, 31, tzinfo=UTC)
HISTORY_FROM = "2026-09-01"
#: a minute close later than this after the instant is not a reading of it
TRUTH_MAX_LAG = dt.timedelta(minutes=5)
#: on a continuous venue, a bar this far after the target is across a closure
CONTINUOUS_MAX_LAG = dt.timedelta(hours=2)


def load(symbol, interval):
    safe = symbol.replace("/", "-").replace(".", "_")
    with open_shared(str(md.CACHE / f"{safe}_{interval}.csv")) as f:
        rows = list(csv.reader(f))[1:]
    return [(r[0], float(r[1])) for r in rows if r[0] >= HISTORY_FROM]


class Series:
    def __init__(self, symbol, interval, rows, clock):
        self.rows = rows
        self.t = [isn.close_instant(symbol, interval, s, clock) for s, _ in rows]
        self.p = [v for _, v in rows]

    def first_at(self, target):
        j = bisect.bisect_left(self.t, target)
        return j if j < len(self.t) else None


class Minutes:
    def __init__(self, symbol):
        rows = mb.read(symbol)
        self.t = [t for t, _ in rows]
        self.p = [v for _, v in rows]

    def at(self, target):
        j = bisect.bisect_left(self.t, target)
        if j < len(self.t) and self.t[j] - target <= TRUTH_MAX_LAG:
            return self.p[j], self.t[j]
        return None, None


def session_end(clock, t):
    """The close of the session bar-close `t` belongs to; None on a continuous
    venue, and for a bar outside any session."""
    if clock.kind != isn.SESSION:
        return None
    day = clock.day_of(t - dt.timedelta(seconds=1))
    b = clock.bounds(day) if day is not None else None
    return b[1] if b else None


def price_all(sym, clock, s15, s1h, i, bound):
    """Each candidate's (price, instant), or (None, reason)."""
    t = s15.t[i]
    target = t + dt.timedelta(seconds=bound)
    end = session_end(clock, t)
    out = {}
    for name, ser in ((CANDIDATES[0], s15), (CANDIDATES[1], s1h)):
        if end is not None and target > end:
            out[name] = (None, "no bar of this session at or after the bound")
            continue
        j = ser.first_at(target)
        if j is None:
            out[name] = (None, "no bar at or after the bound in the cache")
        elif end is not None and ser.t[j] > end:
            out[name] = (None, "no bar of this session at or after the bound")
        elif end is None and ser.t[j] - target > CONTINUOUS_MAX_LAG:
            out[name] = (None, "the next bar is across a closure")
        else:
            out[name] = (ser.p[j], ser.t[j])
    if i + 1 >= len(s15.t):
        out[CANDIDATES[2]] = (None, "no next bar in the cache")
    elif end is not None and s15.t[i + 1] > end:
        out[CANDIDATES[2]] = (None, "the next close is in a later session")
    elif end is None and s15.t[i + 1] - t > CONTINUOUS_MAX_LAG:
        out[CANDIDATES[2]] = (None, "the next bar is across a closure")
    else:
        out[CANDIDATES[2]] = (s15.p[i + 1], s15.t[i + 1])
    return target, out


def p90(xs):
    return statistics.quantiles(xs, n=10, method="inclusive")[-1] if len(xs) > 1 else (xs[0] if xs else None)


def summarise(rows):
    """rows: (day, signed_bps)."""
    if not rows:
        return {"n": 0}
    vals = [v for _, v in rows]
    abs_vals = [abs(v) for v in vals]
    by_day, by_day_abs = {}, {}
    for d, v in rows:
        by_day.setdefault(d, []).append(v)
        by_day_abs.setdefault(d, []).append(abs(v))
    se = lambda g: (statistics.stdev([statistics.fmean(x) for x in g.values()]) / len(g) ** 0.5
                    if len(g) > 1 else None)
    return {"n": len(vals), "days": len(by_day), "mean": statistics.fmean(vals),
            "p90": p90(vals), "se": se(by_day), "mean_abs": statistics.fmean(abs_vals),
            "p90_abs": p90(abs_vals), "se_abs": se(by_day_abs)}


def prefer(stats, key, se_key):
    """The pre-registered rule: closer to zero by more than the larger of the two
    standard errors, else tied, and a tie goes to the most positive signed mean."""
    live = {c: s for c, s in stats.items() if s.get("n")}
    if not live:
        return {"preferred": None, "tied": [], "basis": "no comparable decisions"}
    order = sorted(live, key=lambda c: abs(live[c][key]))
    best, tied = order[0], [order[0]]
    for c in order[1:]:
        ses = [live[best][se_key], live[c][se_key]]
        if any(x is None for x in ses):
            tied.append(c)
        elif abs(live[c][key]) - abs(live[best][key]) <= max(ses):
            tied.append(c)
    if len(tied) == 1:
        return {"preferred": best, "tied": [], "basis": "clear by more than the standard error"}
    pick = max(tied, key=lambda c: live[c]["mean"])
    return {"preferred": pick, "tied": tied, "basis": "tie, to the most positive signed mean"}


def clock_basis(sym, ser, minutes):
    gaps = []
    for t, p in zip(ser.t, ser.p):
        if not WIN_START <= t < WIN_END:
            continue
        m, at = minutes.at(t)
        if m is not None and at == t:
            gaps.append(abs(p - m) / m * 1e4)
    if not gaps:
        return {"n": 0}
    return {"n": len(gaps), "median_bps": statistics.median(gaps), "p90_bps": p90(gaps),
            "share_within_half_bp": sum(g <= 0.5 for g in gaps) / len(gaps)}


def family_decisions(sym, rows, s15):
    seen = {}
    for confirm in (0, 1):
        params = {"open_min": 30, "hold_min": 30, "confirm": confirm, "symbol": sym,
                  "interval": "15m"}
        pos = positions_for(rs.r_intraday_momentum, rows, params, 1)
        prev = 0
        for i in sorted(pos):
            if pos[i] != prev and WIN_START <= s15.t[i] < WIN_END:
                seen[(i, 1 if pos[i] > prev else -1)] = "entry" if pos[i] > prev else "exit"
            prev = pos[i]
    return [(i, side, kind) for (i, side), kind in sorted(seen.items())]


def run_set(sym, clock, s15, s1h, minutes, decisions, bound):
    per = {c: [] for c in CANDIDATES}
    timing = {c: [] for c in CANDIDATES}
    undefined = {c: {} for c in CANDIDATES}
    no_truth = 0
    for i, side in decisions:
        target, prices = price_all(sym, clock, s15, s1h, i, bound)
        truth, _ = minutes.at(target)
        for c, (pr, why) in prices.items():
            if pr is None:
                undefined[c][why] = undefined[c].get(why, 0) + 1
        if truth is None:
            no_truth += 1
            continue
        if any(pr is None for pr, _ in prices.values()):
            continue
        day = s15.t[i].date().isoformat()
        for c, (pr, instant) in prices.items():
            per[c].append((day, side * (pr - truth) / truth * 1e4))
            mp, _ = minutes.at(instant)
            if mp is not None:
                timing[c].append((day, side * (mp - truth) / truth * 1e4))
    stats = {c: summarise(v) for c, v in per.items()}
    tstats = {c: summarise(v) for c, v in timing.items()}
    return {"decisions": len(decisions), "no_truth": no_truth, "undefined": undefined,
            "fill": stats, "timing_only": tstats,
            "preferred_on_signed_mean": prefer(stats, "mean", "se"),
            "preferred_on_abs_mean": prefer(stats, "mean_abs", "se_abs"),
            "timing_preferred_on_signed_mean": prefer(tstats, "mean", "se"),
            "timing_preferred_on_abs_mean": prefer(tstats, "mean_abs", "se_abs")}


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = {"gate": "measure_cl521_ii_bound_pricing", "window": [WIN_START.isoformat(), WIN_END.isoformat()],
           "bounds_s": list(BOUNDS), "seeds": list(SEEDS), "instruments": {}}
    for sym in SYMBOLS:
        clock = isn.SessionClock(sym)
        r15, r1h = load(sym, "15m"), load(sym, "1h")
        s15, s1h = Series(sym, "15m", r15, clock), Series(sym, "1h", r1h, clock)
        minutes = Minutes(sym)
        idx = [i for i, t in enumerate(s15.t) if WIN_START <= t < WIN_END]
        fam = family_decisions(sym, r15, s15)
        rec = {"kind": clock.kind, "bars_15m_in_week": len(idx), "family_decisions": len(fam),
               "family_kinds": {k: sum(1 for _, _, x in fam if x == k) for k in ("entry", "exit")},
               "basis": {"15m": clock_basis(sym, s15, minutes), "1h": clock_basis(sym, s1h, minutes)},
               "bounds": {}}
        trend = []
        for i in idx:
            if i > 0 and s15.p[i] != s15.p[i - 1]:
                trend.append((i, 1 if s15.p[i] > s15.p[i - 1] else -1))
        for bound in BOUNDS:
            b = {"FAMILY": run_set(sym, clock, s15, s1h, minutes, [(i, s) for i, s, _ in fam], bound),
                 "TREND": run_set(sym, clock, s15, s1h, minutes, trend, bound)}
            for sd in SEEDS:
                rng = random.Random(f"{sd}:{sym}:{bound}")
                b[f"RANDOM_{sd}"] = run_set(sym, clock, s15, s1h, minutes,
                                            [(i, rng.choice((1, -1))) for i in idx], bound)
            rec["bounds"][str(bound)] = b
        out["instruments"][sym] = rec
    text = json.dumps(out, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text, a.out))
    for sym, rec in out["instruments"].items():
        print(f"\n=== {sym} kind={rec['kind']} 15m bars={rec['bars_15m_in_week']} family={rec['family_decisions']} {rec['family_kinds']}")
        print("  basis 15m", {k: round(v, 3) if isinstance(v, float) else v for k, v in rec["basis"]["15m"].items()})
        print("  basis 1h ", {k: round(v, 3) if isinstance(v, float) else v for k, v in rec["basis"]["1h"].items()})
        for bound, b in rec["bounds"].items():
            for setname in ("FAMILY", "TREND", "RANDOM_521"):
                r = b[setname]
                print(f"  bound {bound} {setname}: decisions {r['decisions']} no_truth {r['no_truth']}")
                print(f"    undefined { {c[:1]: v for c, v in r['undefined'].items() if v} }")
                for arm in ("fill", "timing_only"):
                    for c in CANDIDATES:
                        s = r[arm][c]
                        if s.get("n"):
                            se = "-" if s["se"] is None else f"{s['se']:.2f}"
                            print(f"    {arm:11s} {c[:1]} n={s['n']:4d} mean={s['mean']:7.2f} se={se:>6s} p90={s['p90']:7.2f} |mean|={s['mean_abs']:6.2f} |p90|={s['p90_abs']:6.2f}")
                for k in ("preferred_on_signed_mean", "preferred_on_abs_mean", "timing_preferred_on_signed_mean", "timing_preferred_on_abs_mean"):
                    v = r[k]
                    print(f"    {k}: {str(v['preferred'])[:1]} tied={[t[:1] for t in v['tied']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
