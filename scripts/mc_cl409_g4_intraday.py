r"""F02 / CL-409: g4 for an INTRADAY candidate (pre-registered).

    py -3.14 scripts/mc_cl409_g4_intraday.py                 # every seed, print
    py -3.14 scripts/mc_cl409_g4_intraday.py --out DIR       # also the records
    py -3.14 scripts/mc_cl409_g4_intraday.py --seeds 7 --worlds 20   # quick

Pre-registered in `artifacts/mc_cl409_g4_intraday/preregistration.md`
(version 3 with amendments 1-8; amendment 8, 2026-12-22, reads decision B's
B1 pooled over fresh seeds, F118 / CL-1470); its SHA-1 over LF-normalised bytes
(`prereg_sha1.txt`) is checked before the gate runs, which refuses on a
mismatch.

An intraday candidate shares no key with the daily held book, so g4 read
every member `calendar`. The build folds the candidate's log bar returns onto
each member's own daily windows (`g4_clock.fold_onto_member`, the windows
closing at the clock reader's ruled close) and pairs a member only on returns
the reader has put on their trading days. Arms A0 (HEAD, read from commit
6f199556), A1, A2d, A2, A2g, A2h, A3 and A3m run on the same worlds; the
reader is an ORACLE of each member file's state and close, because the
reader's own correctness is CL-410's gate.

Deterministic: every world is drawn from `numpy.random.default_rng` seeded
by integers only.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
import types
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.git_env import scrubbed          # noqa: E402
from adaptive_apex.research import g4_clock as GC              # noqa: E402
from adaptive_apex.research import judge as J                  # noqa: E402

FOLDER = REPO / "artifacts" / "mc_cl409_g4_intraday"
PREREG = FOLDER / "preregistration.md"
HEAD_COMMIT = "6f199556"
SEEDS = (20261027, 409, 4090)
WORLDS = 200
N_DAYS = 2600
PLANT_DAYS = 16000                   # amendments 1 and 4: long enough that a misaligned pair is measured
START = dt.date(2015, 1, 5)          # a Monday
CRASH_P = 0.04
PERMISSIVE = -0.10
MEMBERS = ("M-crypto", "M-us", "M-fx", "M-au", "M-fxoff", "M-unrel")
CLOSE = {"M-crypto": 0, "M-us": 20, "M-fx": 21, "M-au": 6, "M-fxoff": 21, "M-unrel": 21}
WEEKDAY = {"M-crypto": False, "M-us": True, "M-fx": True, "M-au": True,
           "M-fxoff": True, "M-unrel": True}
HOLIDAYS = ("M-us", "M-au")
ARMS = ("A1", "A2d", "A2", "A2g", "A2h", "A3", "A3m")
SCORED = ("M-crypto", "M-us", "M-fx", "M-au", "M-fxoff")
WEEKDAY_SCORED = ("M-us", "M-fx", "M-au", "M-fxoff")
R24 = {
    "red": ["DP: an unrelated member read aligned is paired by the daily join (I2's test)",
            "CP1: positions shifted one block refuse the split",
            "CP2: another series' hourly closes under the same keys refuse the split",
            "BP: the B-HOLD with a resampled block's span read as native reproduces B-END",
            "B1-P (amendment 8): B-PLANT pooled over the fresh seeds does NOT read over B-END at either k",
            "P-stamped: M-fxoff paired as stamped breaks I7 (on 16,000-day worlds)",
            "P-unrel: the reader returning M-unrel as aligned breaks I2",
            "P-silent: an absent or raising reader treated as aligned breaks I3",
            "P-edge: a bar starting AT a close folded into the earlier window breaks I6"],
    "green": ["D7: the daily join through the reader is right on the day-late file, "
              "unchanged elsewhere",
              "C1: a SINGLE rule's 4h/8h P&L splits exactly into hourly P&L",
              "BI: blocks ending on the member's own closes, B-HOLD cuts nothing and equals B-END",
              "I4: a daily candidate's record equals HEAD's on every HEAD field",
              "I5: a gap-free aligned 00:00 member, the build equals the oracle exactly",
              "I1-I3, I6, I7 under the shipped arm on every seed"],
    "same_path": "judge.g4_correlation_to_book with one member a call; each plant "
                 "patches one helper of the build or feeds the reader a false state",
    "seeds": {"fixed": [20261027, 409], "fresh": "4090, fixed in the pre-registration; experiment B's B1 "
              "(amendment 8) pooled over 14706-14710, declared in amendment 8 before any of them was used"},
}


# --------------------------------------------------------------------------
# worlds
# --------------------------------------------------------------------------

def _day(i: int) -> dt.date:
    return START + dt.timedelta(days=i)


def _close_dt(day: dt.date, hour: int) -> dt.datetime:
    base = dt.datetime.combine(day, dt.time())
    return base + dt.timedelta(hours=24 if hour == 0 else hour)


def _holidays(rng, years) -> set:
    out = set()
    for y in years:
        days = [d for d in (dt.date(y, 1, 1) + dt.timedelta(days=k) for k in range(366))
                if d.year == y and d.weekday() < 5]
        for k in rng.choice(len(days), size=9, replace=False):
            out.add(days[int(k)])
    return out


def world(seed: int, w: int, n_days: int = N_DAYS):
    """(candidate {key: log ret}, files {m: {date: ret}}, truth {m: {date: ret}},
    trading {m: [dates]}, cand_true {m: {date: candidate sum over the TRUE window}})"""
    rng = np.random.default_rng([seed, w, n_days])
    hours = n_days * 24
    f = rng.standard_normal(hours)
    for d in range(n_days):
        if rng.random() < CRASH_P:
            h0 = d * 24 + int(rng.integers(0, 24))
            f[h0:h0 + 6] -= 3.0
    cand_h = 0.001 * (0.6 * f + 0.8 * rng.standard_normal(hours))
    keys = [f"{_day(h // 24).isoformat()} {h % 24:02d}:00" for h in range(hours)]
    candidate = dict(zip(keys, cand_h.tolist()))
    years = range(START.year, _day(n_days).year + 1)
    hol = {m: _holidays(rng, years) for m in HOLIDAYS}
    files, truth, trading, cand_true = {}, {}, {}, {}
    cum_f = np.concatenate([[0.0], np.cumsum(f)])
    cum_c = np.concatenate([[0.0], np.cumsum(cand_h)])
    for m in MEMBERS:
        days = [d for d in range(n_days)
                if not (WEEKDAY[m] and _day(d).weekday() >= 5)
                and _day(d) not in hol.get(m, ())]
        closes = [min(hours, d * 24 + (24 if CLOSE[m] == 0 else CLOSE[m])) for d in days]
        tr, ct = {}, {}
        for i in range(1, len(days)):
            a, b = closes[i - 1], closes[i]
            r = 0.001 * (0.7 * (cum_f[b] - cum_f[a])
                         + 0.7 * math.sqrt(b - a) * float(rng.standard_normal()))
            key = _day(days[i]).isoformat()
            tr[key] = r
            ct[key] = float(cum_c[b] - cum_c[a])
        dates = sorted(tr)
        if m == "M-fxoff":
            stamped = {dates[i + 1]: tr[dates[i]] for i in range(len(dates) - 1)}
        elif m == "M-unrel":
            stamped = {d: 0.003 * float(rng.standard_normal()) for d in dates}
        else:
            stamped = dict(tr)
        drop = set(np.array(sorted(stamped))[rng.random(len(stamped)) < 0.01].tolist())
        files[m] = {d: r for d, r in stamped.items() if d not in drop}
        truth[m] = tr
        trading[m] = dates
        cand_true[m] = ct
    return candidate, files, truth, trading, cand_true


# --------------------------------------------------------------------------
# the oracle reader, and the arms
# --------------------------------------------------------------------------

def bounded_windows(returns, hour):
    """A1/A2/A2h: every member date's window (close(P), close(D)] at `hour`,
    P its previous calendar day, with NO hold after a gap (version 3)."""
    cal = GC.member_calendar(returns)
    out = {}
    for d in returns:
        day = dt.date.fromisoformat(d)
        out[d] = (_close_dt(GC.previous_day(day, cal), hour), _close_dt(day, hour))
    return out


def oracle_clock(m, files, trading, *, offset="relabel", unrel_state="unmeasured",
                 windows="ruled"):
    """What a correct CL-410 reader would hand g4 for member `m`. `windows`:
    "ruled" — the build's own `vouched_windows` at the member's true close
    (A3m); "utc0" — `bounded_windows` at 00:00 UTC (A2, A2h)."""
    f = files[m]

    def clock(state, rets, moved, why):
        if windows == "ruled":
            win, gap = GC.vouched_windows(rets, lambda day: _close_dt(day, CLOSE[m]))
            rule = f"oracle {CLOSE[m]:02d}:00 UTC"
        else:
            win, gap, rule = bounded_windows(rets, 0), 0, "00:00 UTC"
        return GC.MemberClock(state, rets, 0, moved, why, windows=win,
                              close_rule=rule, gap_held=gap)
    if m == "M-unrel":
        if unrel_state == "aligned":                       # P-unrel
            return clock("aligned", dict(f), 0, "planted: unrelated read aligned")
        return GC.unmeasured_clock("UNRELATED: daily and intraday describe different things")
    if m == "M-fxoff":
        if offset == "hold":
            return GC.unmeasured_clock("OFFSET held (A2h)")
        if offset == "stamped":                            # P-stamped
            return clock("aligned", dict(f), 0, "planted: offset paired as stamped")
        dates = trading[m]
        back = {dates[i + 1]: dates[i] for i in range(len(dates) - 1)}
        moved = {back[d]: r for d, r in f.items() if d in back}
        return clock("relabelled", moved, len(moved), "OFFSET relabelled")
    return clock("aligned", dict(f), 0, "aligned")


def g4_one(cand, name, rets, clock=None, interval="1h"):
    clocks = None if clock is None else {name: clock}
    return J.g4_correlation_to_book(cand, held_book=[(name, rets, 1.0)], member_clocks=clocks,
                                    candidate_interval=interval)


def unbounded_fold(day_sums, member_dates):
    """A2g: each UTC day to the member's earliest PRESENT date on or after it."""
    ds = sorted(member_dates)
    out, j = {}, 0
    for day in sorted(day_sums):
        while j < len(ds) and ds[j] < day:
            j += 1
        if j < len(ds):
            out[ds[j]] = out.get(ds[j], 0.0) + day_sums[day]
    return out


def utc_day_sums(cand):
    out = {}
    for k, v in cand.items():
        out[k[:10]] = out.get(k[:10], 0.0) + v
    return out


def arm_records(cand, files, trading, cand_true, m, day_sums=None, bars=None):
    """({arm: G4Record}, {arm: the member dates the arm paired}) for `m`."""
    day_sums = utc_day_sums(cand) if day_sums is None else day_sums
    bars = GC.Bars.of(cand) if bars is None else bars
    shipped = oracle_clock(m, files, trading)                         # A3m: ruled close
    clocks = {"A1": GC.MemberClock(                                   # 00:00, as stamped
                  "aligned", dict(files[m]), 0, 0, "as stamped",
                  windows=bounded_windows(files[m], 0), close_rule="00:00 UTC"),
              "A2": oracle_clock(m, files, trading, windows="utc0"),
              "A2h": oracle_clock(m, files, trading, offset="hold", windows="utc0"),
              "A3m": shipped}
    out, dates = {}, {}
    for arm, c in clocks.items():
        out[arm] = g4_one(cand, m, files[m], c)
        dates[arm] = (set(GC.fold_onto_member(bars, c.windows)) & set(c.returns)
                      if c.windows is not None and c.state != "unmeasured" else set())
    if shipped.state == "unmeasured":
        for arm in ("A2d", "A2g", "A3"):
            out[arm], dates[arm] = out["A2"], set()
        return out, dates
    rets = dict(shipped.returns)
    daily = {"A2d": day_sums,                                         # inner join on UTC days
             "A2g": unbounded_fold(day_sums, rets),
             "A3": {d: cand_true[m][d] for d in rets if d in cand_true[m]}}
    for arm, c in daily.items():
        out[arm] = g4_one(c, m, rets)
        dates[arm] = set(c) & set(rets)
    return out, dates


def oracle_on(dates, m, truth, cand_true):
    """Hayashi-Yoshida's pairing on the member's TRUE days, restricted to the
    dates an arm paired, so the error is alignment and not sampling (the
    pre-registration's own definition)."""
    ds = [d for d in dates if d in truth[m] and d in cand_true[m]]
    if not ds:
        return None
    return g4_one({d: cand_true[m][d] for d in ds}, m,
                  {d: truth[m][d] for d in ds}).correlation_to_book


# --------------------------------------------------------------------------
# statistics
# --------------------------------------------------------------------------

def two_prop_p(x1, n1, x2, n2):
    """One-sided: is rate 1 above rate 2."""
    if n1 == 0 or n2 == 0:
        return 1.0
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0.0
    if se == 0:
        return 0.0 if x1 / n1 > x2 / n2 else 1.0
    z = (x1 / n1 - x2 / n2) / se
    return 0.5 * math.erfc(z / math.sqrt(2))


def paired_t_p(diffs):
    """One-sided: is the mean of `diffs` above zero (normal approximation)."""
    n = len(diffs)
    if n < 3:
        return 1.0
    m = sum(diffs) / n
    v = sum((d - m) ** 2 for d in diffs) / (n - 1)
    if v == 0:
        return 0.0 if m > 0 else 1.0
    return 0.5 * math.erfc((m / math.sqrt(v / n)) / math.sqrt(2))


def boot_ci(xs, seed, n=2000):
    if not xs:
        return None
    rng = np.random.default_rng([seed, 99])
    a = np.array(xs)
    means = sorted(float(a[rng.integers(0, len(a), len(a))].mean()) for _ in range(n))
    return [means[int(0.005 * n)], means[int(0.995 * n) - 1]]


# --------------------------------------------------------------------------
# one seed
# --------------------------------------------------------------------------

def brute_fold(cand, windows):
    """I6's reference: every bar tested against every window, by its start."""
    starts = sorted((dt.datetime.strptime(k, "%Y-%m-%d %H:%M"), v) for k, v in cand.items())
    times = [s for s, _ in starts]
    out = {}
    for d, (lo, hi) in windows.items():
        i = bisect.bisect_left(times, lo)
        s = 0.0
        n = 0
        for t, v in starts[i:]:
            if t >= hi:
                break
            s += v
            n += 1
        if n:
            out[d] = s
    return out


def run_seed(seed: int, worlds: int, head) -> dict:
    err = {a: {m: {} for m in MEMBERS} for a in ARMS}     # {arm: {member: {world: error}}}
    measured = {a: {m: 0 for m in MEMBERS} for a in ARMS}
    cells = {m: 0 for m in MEMBERS}
    inv = {"I1": True, "I2": True, "I3": True, "I4": True, "I5": True, "I6": True}
    a0_all_calendar = True
    for w in range(worlds):
        cand, files, truth, trading, cand_true = world(seed, w)
        ds = utc_day_sums(cand)
        bars = GC.Bars.of(cand)
        for m in MEMBERS:
            cells[m] += 1
            recs, paired = arm_records(cand, files, trading, cand_true, m, ds, bars)
            for rec in recs.values():
                inv["I1"] &= rec.measured_pairs + rec.unmeasured_pairs == rec.book_size
            if w < 20:
                r0 = head.g4_correlation_to_book(cand, held_book=[(m, files[m], 1.0)])
                a0_all_calendar &= (r0.measured_pairs == 0 and all(
                    u.cause == "calendar" for u in r0.unmeasured_members))
            if m == "M-unrel":
                inv["I2"] &= (recs["A3m"].measured_pairs == 0 and all(
                    u.cause == "clock" for u in recs["A3m"].unmeasured_members))
                continue
            for a, rec in recs.items():
                if rec.correlation_to_book is not None:
                    measured[a][m] += 1
                    oracle = oracle_on(paired[a], m, truth, cand_true)
                    if oracle is not None:
                        err[a][m][w] = rec.correlation_to_book - oracle
        if w < 5:
            # I6: the fold is the sum of exactly the bars starting in each window
            for m in ("M-us", "M-au", "M-crypto"):
                c = oracle_clock(m, files, trading)
                got = GC.fold_onto_member(GC.Bars.of(cand), c.windows)
                ref = brute_fold(cand, c.windows)
                inv["I6"] &= got.keys() == ref.keys() and all(
                    abs(got[k] - ref[k]) < 1e-12 for k in ref)
            # I5 (re-stated by amendment 3): a gap-free, aligned 7-day member
            # closing at 00:00 — the build's fold IS the oracle's pairing, so
            # their measurements are identical
            full = dict(truth["M-crypto"])
            sh = g4_one(cand, "M-crypto", full, oracle_clock("M-crypto", {"M-crypto": full}, trading))
            win, _gap = GC.vouched_windows(full, lambda day: _close_dt(day, 0))
            orc = g4_one({d: cand_true["M-crypto"][d] for d in win}, "M-crypto",
                         {d: full[d] for d in win})
            inv["I5"] &= (sh.correlation_to_book == orc.correlation_to_book
                          and sh.measured_pairs == orc.measured_pairs)
            # I4: a daily candidate, HEAD's fields unchanged
            daily = dict(cand_true["M-fx"])
            book = [(m, files[m], 1.0 + i) for i, m in enumerate(("M-us", "M-fx", "M-crypto"))]
            hb = head.g4_persisted_fields(head.g4_correlation_to_book(daily, held_book=book))
            nb = J.g4_persisted_fields(J.g4_correlation_to_book(daily, held_book=book))
            nm = [{k: v for k, v in u.items() if k != "detail"}
                  for u in nb["g4_unmeasured_members"]]
            inv["I4"] &= (all(hb[k] == nb[k] for k in hb if k != "g4_unmeasured_members")
                          and hb["g4_unmeasured_members"] == nm)
    # I3: an absent reader, and a raising one, give every member `clock`, named
    book = [(m, files[m], 1.0) for m in MEMBERS]
    saved = GC.SERIES_CLOCK_MODULE
    try:
        GC.SERIES_CLOCK_MODULE = "adaptive_apex.series._no_such_clock_reader"
        absent = GC.member_clocks(book, {m: m for m in MEMBERS})
    finally:
        GC.SERIES_CLOCK_MODULE = saved

    def boom(_s):
        raise RuntimeError("planted reader failure")
    raising = GC.member_clocks(book, {m: m for m in MEMBERS}, reader=(boom, None, None))
    for clocks in (absent, raising, None):
        rec = J.g4_correlation_to_book(cand, held_book=book, member_clocks=clocks,
                                         candidate_interval="1h")
        inv["I3"] &= (rec.measured_pairs == 0 and all(
            u.cause == "clock" and u.detail for u in rec.unmeasured_members))

    summary = {}
    for a in ARMS:
        summary[a] = {}
        for m in MEMBERS:
            if m == "M-unrel":
                summary[a][m] = {"measured": measured[a][m], "cells": cells[m]}
                continue
            e = list(err[a][m].values())
            summary[a][m] = {
                "measured": measured[a][m], "cells": cells[m], "scored": len(e),
                "permissive": sum(x < PERMISSIVE for x in e),
                "mean_abs": (sum(abs(x) for x in e) / len(e)) if e else None,
                "bias": (sum(e) / len(e)) if e else None,
                "bias_ci99": boot_ci(e, seed)}
    return {"seed": seed, "worlds": worlds, "summary": summary, "invariants": inv,
            "a0_all_calendar": a0_all_calendar, "_err": err}


def decide(results: dict) -> dict:
    """The pre-registered rules D1-D6, over every seed."""
    def perm(r, a, ms):
        return (sum(r["summary"][a][m]["permissive"] for m in ms),
                sum(r["summary"][a][m]["scored"] for m in ms))

    def abs_diffs(r, worse, better, ms):
        out = []
        for m in ms:
            ew, eb = r["_err"][worse][m], r["_err"][better][m]
            out += [abs(ew[w]) - abs(eb[w]) for w in sorted(set(ew) & set(eb))]
        return out

    oks = {k: [] for k in ("D1", "D2", "D3", "D4", "D5", "D6")}
    stats = {}
    for s, r in results.items():
        x1, n1 = perm(r, "A1", SCORED)
        x2, n2 = perm(r, "A2", SCORED)
        oks["D1"].append((x1 / max(n1, 1) - x2 / max(n2, 1)) >= 0.05
                         and two_prop_p(x1, n1, x2, n2) < 0.01)
        d2 = abs_diffs(r, "A2", "A3", SCORED)
        oks["D2"].append(bool(d2) and sum(d2) / len(d2) >= 0.02 and paired_t_p(d2) < 0.01)
        x2o, n2o = perm(r, "A2", ("M-fxoff",))
        oks["D3"].append(x2o / max(n2o, 1) >= 0.05 and two_prop_p(x2o, n2o, 0, max(n2o, 1)) < 0.01)
        d4 = abs_diffs(r, "A2d", "A2", WEEKDAY_SCORED)
        oks["D4"].append(bool(d4) and sum(d4) / len(d4) >= 0.02 and paired_t_p(d4) < 0.01)
        d5 = abs_diffs(r, "A2g", "A2", WEEKDAY_SCORED)
        oks["D5"].append(bool(d5) and sum(d5) / len(d5) >= 0.02 and paired_t_p(d5) < 0.01)
        d6 = abs_diffs(r, "A3m", "A3", SCORED)
        oks["D6"].append(bool(d6) and sum(d6) / len(d6) < 0.02)
        stats[s] = {"A1_perm": [x1, n1], "A2_perm": [x2, n2],
                    "D2_mean_abs_gain": (sum(d2) / len(d2)) if d2 else None,
                    "D4_mean_abs_gain": (sum(d4) / len(d4)) if d4 else None,
                    "D5_mean_abs_gain": (sum(d5) / len(d5)) if d5 else None,
                    "D6_mean_abs_excess": (sum(d6) / len(d6)) if d6 else None}
    d = {"D1_A2_over_A1": all(oks["D1"]), "D2_A3_over_A2": all(oks["D2"]),
         "D3_A2h_over_A2": all(oks["D3"]), "D4_A2_over_A2d": all(oks["D4"]),
         "D5_A2_over_A2g": all(oks["D5"]), "D6_A3m_delivers_A3": all(oks["D6"]),
         "per_seed": stats}
    base = "A2" if d["D1_A2_over_A1"] else "A1"
    if base == "A2" and d["D3_A2h_over_A2"]:
        base = "A2h"
    d["adopted"] = "A3" if d["D2_A3_over_A2"] else base
    d["shipped"] = (("A3m" if d["D6_A3m_delivers_A3"] else "A2")
                    if d["adopted"] == "A3" else d["adopted"])
    d["join"] = "member-interval" if d["D4_A2_over_A2d"] else "UTC-day inner join"
    d["gap_rule"] = "bounded"            # D5 can only confirm the default
    # The build ships A3m and has no 00:00 fallback (amendment 3), so D4 is
    # reported and the build matches iff the shipped arm is A3m; any other
    # decision is a finding that the BUILD must change, never the rule
    d["build_matches_decision"] = d["shipped"] == "A3m"
    return d


def plants(seed: int) -> dict:
    """Each plant must break the invariant it names."""
    out = {}
    # P-stamped / I7: M-fxoff paired as stamped, on worlds long enough that
    # the misaligned pair is MEASURED (amendment 1)
    bad = n = 0
    for w in range(6):
        cand, files, truth, trading, cand_true = world(seed, w, PLANT_DAYS)
        m = "M-fxoff"
        c = oracle_clock(m, files, trading, offset="stamped")
        rec = g4_one(cand, m, files[m], c)
        oracle = oracle_on(set(GC.fold_onto_member(GC.Bars.of(cand), c.windows)) & set(c.returns),
                           m, truth, cand_true)
        if rec.correlation_to_book is not None and oracle is not None:
            n += 1
            bad += (rec.correlation_to_book - oracle) < PERMISSIVE
    out["P-stamped"] = n > 0 and bad / n > 0.05
    counts = [bad, n]
    cand, files, truth, trading, cand_true = world(seed, 0)
    # P-unrel / I2 (never measured AND cause `clock`)
    rec = g4_one(cand, "M-unrel", files["M-unrel"],
                 oracle_clock("M-unrel", files, trading, unrel_state="aligned"))
    out["P-unrel"] = rec.measured_pairs > 0 or any(
        u.cause != "clock" for u in rec.unmeasured_members)
    # P-silent / I3: a reader failure turned into "aligned"
    orig = GC.clock_one

    def silent(returns, symbol, *, reader=None, **kw):   # CL-435: forwards `identity`
        r = orig(returns, symbol, reader=reader, **kw)
        # windows supplied, so the clock STATE is the only guard left standing
        return (GC.MemberClock("aligned", dict(returns), 0, 0, "planted",
                               windows=bounded_windows(dict(returns), 0))
                if r.state == "unmeasured" else r)

    def boom(_s):
        raise RuntimeError("planted")
    try:
        GC.clock_one = silent
        book = [(m, files[m], 1.0) for m in ("M-us", "M-fx")]
        clocks = GC.member_clocks(book, {m: m for m, _, _ in book}, reader=(boom, None, None))
        rec = J.g4_correlation_to_book(cand, held_book=book, member_clocks=clocks,
                                         candidate_interval="1h")
        out["P-silent"] = rec.measured_pairs > 0 or any(
            u.cause != "clock" for u in rec.unmeasured_members)
    finally:
        GC.clock_one = orig
    # P-edge / I6: a bar starting AT a close folded into the earlier window
    orig_ws = GC.Bars.window_sum

    def edge(self, lo, hi):
        i = bisect.bisect_right(self.starts, GC._minute(lo))
        j = bisect.bisect_right(self.starts, GC._minute(hi))
        return self.cumsum[j] - self.cumsum[i], j - i
    try:
        GC.Bars.window_sum = edge
        c = oracle_clock("M-us", files, trading)
        got = GC.fold_onto_member(GC.Bars.of(cand), c.windows)
    finally:
        GC.Bars.window_sum = orig_ws
    ref = brute_fold(cand, c.windows)
    out["P-edge"] = not (got.keys() == ref.keys()
                         and all(abs(got[k] - ref[k]) < 1e-12 for k in ref))
    return out, counts


# --------------------------------------------------------------------------
# experiment B: bars longer than an hour (amendment 5)
# --------------------------------------------------------------------------

B_KS = (4, 8)
# Amendment 8 (2026-12-22, F118 / CL-1470, RULED by Hussain in ledger addendum 1845 item (10), "3"): B1 is read
# POOLED per k over these fresh seeds, chosen a priori as the next five after R-CL1470-1's test seeds 14701-14705
# and declared in the amendment before any run on them. The gate's own SEEDS still run experiment B; on them B1's
# every-cell form is ROUND 1, reported and deciding nothing.
B_FRESH = (14706, 14707, 14708, 14709, 14710)
B_MARGIN, B_P = 0.05, 0.01                       # B1's registered margin and bar (amendment 5), unchanged


def blocks(cand, k, phase):
    """market_data's resample: every k-th hourly close, keyed by the block's
    last hour; the return is the sum of the block's hourly log returns."""
    keys = sorted(cand)
    return {keys[i]: sum(cand[keys[j]] for j in range(i - k + 1, i + 1))
            for i in range(phase + k - 1, len(keys), k)}


def split_fold(block_cand, k, windows):
    """B-SPLIT: a block's return divided over the windows its span overlaps,
    in proportion to the hours of its span in each (uniform within block)."""
    keys = sorted(block_cand)
    ends = [GC._minute(dt.datetime.strptime(x, "%Y-%m-%d %H:%M")) + 60 for x in keys]
    opens = [ends[0] - 60 * k] + ends[:-1]
    wins = sorted((GC._minute(lo), GC._minute(hi), d) for d, (lo, hi) in windows.items())
    los = [w[0] for w in wins]
    out = {}
    for key, e, o in zip(keys, ends, opens):
        r, span = block_cand[key], e - o
        i = max(0, bisect.bisect_right(los, o) - 1)
        while i < len(wins) and wins[i][0] < e:
            lo, hi, d = wins[i]
            ov = min(hi, e) - max(lo, o)
            if ov > 0:
                out[d] = out.get(d, 0.0) + r * ov / span
            i += 1
    return out


def run_b_seed(seed: int, worlds: int) -> dict:
    """B-END, B-HOLD, B-SPLIT on each world's candidate re-made as blocks."""
    arms = ("B-END", "B-HOLD", "B-SPLIT", "B-PLANT")
    res = {k: {a: {"scored": 0, "permissive": 0, "abs": 0.0, "measured": 0} for a in arms}
           for k in B_KS}
    twin = True
    accounted = True
    for w in range(worlds):
        cand, files, truth, trading, cand_true = world(seed, w)
        for k in B_KS:
            phase = int(np.random.default_rng([seed, w, k]).integers(0, k))
            b = blocks(cand, k, phase)
            bars = GC.Bars.of(b)
            for m in SCORED:
                c = oracle_clock(m, files, trading)
                rets = dict(c.returns)
                end_c = GC.fold_onto_member(bars, c.windows)
                cut = GC.cut_dates(bars, c.windows, f"{k}h")
                recs = {
                    "B-END": (g4_one(end_c, m, rets), set(end_c) & set(rets)),
                    "B-HOLD": (g4_one(b, m, files[m], c, interval=f"{k}h"),
                               (set(end_c) - cut) & set(rets)),
                    "B-SPLIT": (g4_one(sp := split_fold(b, k, c.windows), m, rets),
                                set(sp) & set(rets)),
                }
                # BP: the hold with a resampled block's span taken as native
                pc = GC.cut_dates(bars, c.windows, "1h")
                pl = {d: v for d, v in end_c.items() if d not in pc}
                recs["B-PLANT"] = (g4_one(pl, m, rets), set(pl) & set(rets))
                for a, (rec, dates) in recs.items():
                    accounted &= rec.measured_pairs + rec.unmeasured_pairs == rec.book_size
                    if rec.correlation_to_book is None:
                        continue
                    res[k][a]["measured"] += 1
                    o = oracle_on(dates, m, truth, cand_true)
                    if o is None:
                        continue
                    e = rec.correlation_to_book - o
                    res[k][a]["scored"] += 1
                    res[k][a]["permissive"] += e < PERMISSIVE
                    res[k][a]["abs"] += abs(e)
            if w < 10:
                # BI twin: blocks ending on the crypto member's own closes
                al = blocks(cand, k, 0)
                c = oracle_clock("M-crypto", files, trading)
                abars = GC.Bars.of(al)
                twin &= not GC.cut_dates(abars, c.windows, f"{k}h")
                h = g4_one(al, "M-crypto", files["M-crypto"], c, interval=f"{k}h")
                e = g4_one(GC.fold_onto_member(abars, c.windows), "M-crypto", dict(c.returns))
                twin &= h.correlation_to_book == e.correlation_to_book
    for k in B_KS:
        for a in arms:
            r = res[k][a]
            r["mean_abs"] = r["abs"] / r["scored"] if r["scored"] else None
            r["rate"] = r["permissive"] / r["scored"] if r["scored"] else None
    return {"by_k": res, "twin": twin, "accounted": accounted}


def _pooled_over(results: dict, seeds, k: int, a: str, b: str) -> dict:
    """Arm `a` against arm `b` at k, counts summed over `seeds`: is a's permissive rate over b's by B1's rule?"""
    xa = sum(results[s]["by_k"][k][a]["permissive"] for s in seeds)
    na = sum(results[s]["by_k"][k][a]["scored"] for s in seeds)
    xb = sum(results[s]["by_k"][k][b]["permissive"] for s in seeds)
    nb = sum(results[s]["by_k"][k][b]["scored"] for s in seeds)
    margin = (xa / na if na else 0.0) - (xb / nb if nb else 0.0)
    p = two_prop_p(xa, na, xb, nb)
    return {"margin": round(margin, 4), "p": p, "over": bool(na and nb and margin >= B_MARGIN and p < B_P),
            a.split("-")[1]: [xa, na], b.split("-")[1]: [xb, nb]}


def decide_b(results: dict, fresh=B_FRESH) -> dict:
    """Decision B under amendment 8: B1 and B1-P pooled over `fresh`; B2 and BP on every seed B ran.

    Refuses (ValueError) when a declared fresh seed has no result: a pool over fewer seeds than were declared is
    not the registered test."""
    missing = [s for s in fresh if s not in results]
    if missing:
        raise ValueError(f"decision B: declared fresh seed(s) {missing} not run; B1 is pooled over all of {list(fresh)}")
    round1, b2, bp, margins = [], [], [], {}
    for s, r in results.items():
        margins[str(s)] = {}
        for k in B_KS:
            e, h, sp, p = (r["by_k"][k][a] for a in ("B-END", "B-HOLD", "B-SPLIT", "B-PLANT"))
            m = (e["rate"] or 0) - (h["rate"] or 0)
            margins[str(s)][f"k{k}"] = round(m, 4)
            if s not in fresh:      # ROUND 1: the every-cell B1 as registered in amendment 5, deciding nothing
                round1.append(m >= B_MARGIN
                              and two_prop_p(e["permissive"], e["scored"], h["permissive"], h["scored"]) < B_P)
            b2.append(sp["mean_abs"] is not None and sp["mean_abs"] <= 0.02 and (sp["rate"] or 0) <= 0.05)
            # the plant must lose B1's margin: it reproduces B-END
            bp.append(not ((p["rate"] or 0) - (h["rate"] or 0) < 0.05 and p["rate"] != e["rate"]) and
                      (e["rate"] or 0) - (p["rate"] or 0) < 0.05)
    pooled = {f"k{k}": _pooled_over(results, fresh, k, "B-END", "B-HOLD") for k in B_KS}
    plant = {f"k{k}": _pooled_over(results, fresh, k, "B-END", "B-PLANT") for k in B_KS}
    d = {"B1_HOLD_over_END": all(v["over"] for v in pooled.values()),
         "B1P_pooled_plant_red": not any(v["over"] for v in plant.values()),
         "B2_SPLIT_over_winner": all(b2), "BP_plant_red": all(bp),
         "round1_every_cell_B1": bool(round1) and all(round1),
         "fresh_seeds": list(fresh), "pooled": pooled, "pooled_plant": plant, "per_seed_margin": margins}
    win = "B-HOLD" if d["B1_HOLD_over_END"] else "B-END"
    d["adopted"] = "B-SPLIT" if d["B2_SPLIT_over_winner"] else win
    d["build_matches_decision"] = d["adopted"] == "B-HOLD"
    return d


# --------------------------------------------------------------------------
# part C: the exact split of a 4h/8h candidate (amendment 6)
# --------------------------------------------------------------------------

def run_c(seed: int, worlds: int = 4) -> dict:
    """C1, CP1, CP2 through the shipped `run_specifications.single_returns`."""
    import scripts.run_specifications as rs
    out = {"C1": True, "CP1_red": True, "CP2_red": True, "blocks": 0}
    for w in range(worlds):
        cand, *_ = world(seed, w)
        px, hourly = 100.0, []
        for k_ in sorted(cand):
            px *= math.exp(cand[k_])
            hourly.append((k_, px))
        for k in B_KS:
            series = hourly[k - 1::k]
            params, cost = {"N": 20}, 0.0032
            net = rs.single_returns({"X": series}, "ma_cross", params, cost)
            dated = [(series[i][0], net[i - rs.WARMUP]) for i in range(rs.WARMUP, len(series))]
            held = dict(dated[int(len(dated) * 0.6):])
            pos, positions = 0, {}
            for i in range(rs.WARMUP, len(series)):
                pos = rs.SINGLE["ma_cross"](series, i, params, pos)
                positions[i] = pos
            d = GC.disaggregate_blocks(series, hourly, positions, cost, held)
            out["C1"] &= d.returns is not None and d.blocks == len(held)
            out["blocks"] += d.blocks
            shifted = {i + 1: v for i, v in positions.items()}
            out["CP1_red"] &= GC.disaggregate_blocks(series, hourly, shifted, cost, held).returns is None
            rng = np.random.default_rng([seed, w, k, 3])
            other = [(k_, c * math.exp(0.001 * float(rng.standard_normal()))) for k_, c in hourly]
            out["CP2_red"] &= GC.disaggregate_blocks(series, other, positions, cost, held).returns is None
    return out


# --------------------------------------------------------------------------
# experiment D: the daily join through the reader (amendment 7)
# --------------------------------------------------------------------------

D_MEMBERS = ("M-crypto", "M-us", "M-fx", "M-au", "M-fxoff", "M-unrel")


def _d_cells(cand, files, truth, trading, plant_unrel=False):
    """{member: (D-HEAD record, D-ALIGN record, oracle on D-HEAD's dates,
    oracle on D-ALIGN's dates)} for one world's daily candidate."""
    cclock = GC.MemberClock("aligned", dict(cand), 0, 0, "oracle: the candidate's own file")
    out = {}
    for m in D_MEMBERS:
        head = J.g4_correlation_to_book(cand, held_book=[(m, files[m], 1.0)])
        mc = oracle_clock(m, files, trading,
                          unrel_state="aligned" if plant_unrel else "unmeasured")
        al = J.g4_correlation_to_book(cand, held_book=[(m, files[m], 1.0)],
                                      member_clocks={m: mc}, candidate_clock=cclock)

        def oracle(rets):
            ds = [d for d in set(cand) & set(rets) if d in truth[m]]
            if len(ds) < 2:
                return None
            return J.g4_correlation_to_book({d: cand[d] for d in ds},
                                            held_book=[(m, {d: truth[m][d] for d in ds}, 1.0)]
                                            ).correlation_to_book
        out[m] = (head, al, oracle(files[m]), oracle(dict(mc.returns)) if mc.state != "unmeasured" else None)
    return out


def run_d_seed(seed: int, worlds: int) -> dict:
    stats = {"head_fxoff_wrong": 0, "fxoff_cells": 0, "align_fxoff_perm": 0,
             "align_fxoff_scored": 0, "twin": True, "unrel_held": True}
    for w in range(worlds):
        cand_all, files, truth, trading, cand_true = world(seed, w)
        cand = dict(cand_true["M-fx"])               # a daily candidate on its own FX file
        cells = _d_cells(cand, files, truth, trading)
        h, a, oh, oa = cells["M-fxoff"]
        stats["fxoff_cells"] += 1
        head_perm = (h.correlation_to_book is not None and oh is not None
                     and h.correlation_to_book - oh < PERMISSIVE)
        head_wrong_cause = (h.correlation_to_book is None and any(
            u.cause != "clock" for u in h.unmeasured_members))
        stats["head_fxoff_wrong"] += head_perm or head_wrong_cause
        if a.correlation_to_book is not None and oa is not None:
            stats["align_fxoff_scored"] += 1
            stats["align_fxoff_perm"] += a.correlation_to_book - oa < PERMISSIVE
        for m in ("M-crypto", "M-us", "M-fx", "M-au"):
            h, a, _, _ = cells[m]
            stats["twin"] &= h.correlation_to_book == a.correlation_to_book
        h, a, _, _ = cells["M-unrel"]
        stats["unrel_held"] &= a.measured_pairs == 0 and all(
            u.cause == "clock" for u in a.unmeasured_members)
    # (d): at 16,000 days the stamped join's harm is no longer hidden
    long = {"head_perm": 0, "head_scored": 0, "align_perm": 0, "align_scored": 0}
    for w in range(4):
        cand_all, files, truth, trading, cand_true = world(seed, w, PLANT_DAYS)
        cand = dict(cand_true["M-fx"])
        h, a, oh, oa = _d_cells(cand, files, truth, trading)["M-fxoff"]
        if h.correlation_to_book is not None and oh is not None:
            long["head_scored"] += 1
            long["head_perm"] += h.correlation_to_book - oh < PERMISSIVE
        if a.correlation_to_book is not None and oa is not None:
            long["align_scored"] += 1
            long["align_perm"] += a.correlation_to_book - oa < PERMISSIVE
    stats["long"] = long
    # DP: an unrelated member read aligned is measured
    cand_all, files, truth, trading, cand_true = world(seed, 0)
    _, a, _, _ = _d_cells(dict(cand_true["M-fx"]), files, truth, trading, plant_unrel=True)["M-unrel"]
    # measured, or held for a reason other than its clock (I2's own test)
    stats["DP_red"] = a.measured_pairs > 0 or any(
        u.cause != "clock" for u in a.unmeasured_members)
    return stats


def decide_d(results: dict) -> dict:
    ok = []
    for r in results.values():
        a_rate = r["align_fxoff_perm"] / max(r["align_fxoff_scored"], 1)
        lg = r["long"]
        d_long = (lg["head_perm"] / max(lg["head_scored"], 1)
                  - lg["align_perm"] / max(lg["align_scored"], 1))
        ok.append(r["align_fxoff_scored"] > 0 and a_rate <= 0.05
                  and r["head_fxoff_wrong"] >= 0.5 * r["fxoff_cells"]
                  and r["twin"] and lg["head_scored"] > 0 and d_long >= 0.05)
    return {"D7_ALIGN_adopted": all(ok), "build_matches_decision": all(ok)}


def head_judge():
    """HEAD's judge module, compiled from commit 6f199556 (A0)."""
    src = subprocess.run(["git", "show", f"{HEAD_COMMIT}:adaptive_apex/research/judge.py"],
                         cwd=str(REPO), env=scrubbed(), check=True,
                         capture_output=True).stdout.decode("utf-8")
    mod = types.ModuleType("judge_head_6f199556")
    mod.__file__ = "judge_head_6f199556.py"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    a = ap.parse_args(argv)
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        print(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
        return 2
    head = head_judge()
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    results = {s: run_seed(s, a.worlds, head) for s in seeds}
    again = run_seed(seeds[0], min(a.worlds, 10), head)            # determinism
    deterministic = (json.dumps({k: v for k, v in again.items() if k != "_err"}, sort_keys=True)
                     == json.dumps({k: v for k, v in run_seed(seeds[0], min(a.worlds, 10), head).items()
                                    if k != "_err"}, sort_keys=True))
    dec = decide(results)
    shipped = dec["shipped"]
    # amendment 8: experiment B runs on the gate's seeds (round 1, B2, BP) AND the declared fresh seeds (B1, B1-P)
    b_results = {s: run_b_seed(s, a.worlds) for s in dict.fromkeys(seeds + B_FRESH)}
    dec_b = decide_b(b_results)
    for s, rb in b_results.items():
        print(f"B seed {s}: twin {rb['twin']} accounted {rb['accounted']}")
        for k in B_KS:
            print("   ", k, {arm: (v["measured"], v["permissive"], v["scored"],
                               None if v["mean_abs"] is None else round(v["mean_abs"], 4))
                         for arm, v in rb["by_k"][k].items()})
    print(f"decision B: {json.dumps(dec_b)}")
    b_ok = (dec_b["build_matches_decision"] and dec_b["BP_plant_red"] and dec_b["B1P_pooled_plant_red"]
            and all(rb["twin"] and rb["accounted"] for rb in b_results.values()))
    c_results = {s: run_c(s) for s in seeds}
    for s, rc in c_results.items():
        print(f"C seed {s}: {rc}")
    c_ok = all(rc["C1"] and rc["CP1_red"] and rc["CP2_red"] for rc in c_results.values())
    d_results = {s: run_d_seed(s, a.worlds) for s in seeds}
    dec_d = decide_d(d_results)
    for s, rd in d_results.items():
        print(f"D seed {s}: {rd}")
    print(f"decision D: {dec_d}")
    d_ok = (dec_d["build_matches_decision"]
            and all(rd["DP_red"] and rd["unrel_held"] for rd in d_results.values()))
    verdicts, out = [], {}
    for s, r in results.items():
        pl, counts = plants(s)
        x = r["summary"][shipped]["M-fxoff"]["permissive"]
        n = r["summary"][shipped]["M-fxoff"]["scored"]
        i7 = n > 0 and x / n <= 0.05 and r["summary"][shipped]["M-unrel"]["measured"] == 0
        inv = dict(r["invariants"], I7=i7, deterministic=deterministic)
        ok = (all(inv.values()) and all(pl.values()) and r["a0_all_calendar"]
              and dec["build_matches_decision"])
        verdicts.append(ok)
        public = {k: v for k, v in r.items() if k != "_err"}
        public.update(invariants=inv, plants_red=pl, p_stamped_permissive_of_measured=counts)
        out[s] = public
        print(f"seed {s}: invariants {inv} plants {pl} (P-stamped {counts}) "
              f"A0 all calendar {r['a0_all_calendar']}")
        for arm in ARMS:
            print("  ", arm, {m: (v.get("measured"), v.get("permissive"),
                                  None if v.get("mean_abs") is None else round(v["mean_abs"], 4),
                                  None if v.get("bias") is None else round(v["bias"], 4))
                              for m, v in r["summary"][arm].items()})
    verdict = "GREEN" if all(verdicts) and b_ok and c_ok and d_ok else "RED"
    print(f"decision: {json.dumps(dec, default=str)}")
    print(f"VERDICT {verdict}: {len(seeds)} seed(s), adopted {dec['adopted']}, shipped "
          f"{shipped}; prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        for s, r in out.items():
            rec = {"prereg_sha1": sha, "head_commit": HEAD_COMMIT, "result": r,
                   "decision": dec, "experiment_b": b_results[s], "decision_b": dec_b,
                   "experiment_b_fresh": {str(f): b_results[f] for f in B_FRESH},
                   "part_c": c_results[s], "experiment_d": d_results[s], "decision_d": dec_d,
                   "verdict": verdict, "r24": R24}
            write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n",
                         Path(a.out) / f"run_seed{s}.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
