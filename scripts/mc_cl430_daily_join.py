r"""F02 / CL-430: which dates g4's DAILY join reads (pre-registered).

    py -3.14 scripts/mc_cl430_daily_join.py                  # every seed, print
    py -3.14 scripts/mc_cl430_daily_join.py --out DIR        # also the records
    py -3.14 scripts/mc_cl430_daily_join.py --seeds 1 --worlds 2 --no-live   # timing

Pre-registered in `artifacts/mc_cl430_daily_join/preregistration.md`. Its
SHA-1 over LF-normalised bytes (`prereg_sha1.txt`) is checked before the gate
runs; it refuses on a mismatch.

R-CL409-1 (RATIFIED, ledger addendum 935) puts a daily candidate and every
held-book member on their trading days through CL-410's reader. The reader
keeps only quarters covered by the series' own 1h bars. On the live book
that join measured 0-1 of 5 members where the files' own dates measured 2-5
(ledger addendum 926, dated note of 2026-10-28; fault CL-430). This gate
measures four arms side by side on worlds where the reader covers only the
end of a long daily file:

* A, the reader;
* B, the files' own dates;
* C, per-member;
* D, a synchronous 17:00 New York candle.

Every arm goes through `judge.g4_correlation_to_book`, the shipped path. The
reader is an ORACLE of what a correct CL-410 reader returns; the reader's own
correctness is CL-410's gate.

Deterministic: every world is drawn from `numpy.random.default_rng` seeded
by integers only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import g4_clock as GC              # noqa: E402
from adaptive_apex.research import judge as J                  # noqa: E402

FOLDER = REPO / "artifacts" / "mc_cl430_daily_join"
PREREG = FOLDER / "preregistration.md"

# R1: every constant's basis is in the pre-registration's table.
SEEDS = (20261028, 430, 4300)
WORLDS = 100
#: The release gate's default run (CL-423's rule, Hussain's "yes" of 2026-10-28,
#: relayed by amos-assistant: a cheaper design before a budget). The VERDICT
#: never read M1, the live leg or the decision; it reads I1, I2, the twin,
#: determinism and the plants, and those run here at the registered seeds on
#: CHECK_WORLDS worlds each (measured 2026-10-28: 271 s a seed at 100 worlds,
#: the census 204 s). `--evidence` is the registered decision run, unchanged:
#: WORLDS worlds, M1, the live leg and the decision, and only it writes records.
CHECK_WORLDS = 20
N_DAYS = 9000
COVER_DAYS = 2190
PLANT_DAYS = 16000
PLANT_WORLDS = 4
START = dt.date(2002, 1, 7)          # a Monday
CRASH_P = 0.04
PERMISSIVE = -0.10
RATE_MAX = 0.05
GAIN_P = 0.01
GAIN_MIN = 0.6
CANDLE_UTC = 21                      # 17:00 New York, DST ignored (stated)
ARMS = ("A", "B", "C", "D")
MEMBERS = ("M-us", "M-fx", "M-au", "M-fxlate", "M-fxold", "M-unrel", "M-usold")
ADMISSIBLE = ("M-us", "M-fx", "M-au", "M-fxlate", "M-fxold", "M-unrel")
CLOSE = {"M-us": 20, "M-fx": 21, "M-au": 6, "M-fxlate": 21, "M-fxold": 21,
         "M-unrel": 21, "M-usold": 20, "c-us": 20, "c-fx": 21}
SESSION = {"M-us", "M-au", "M-usold", "c-us"}
HOLIDAY_CAL = {"M-us": "us", "M-usold": "us", "c-us": "us", "M-au": "au"}
CANDIDATES = ("c-us", "c-fx")


# --------------------------------------------------------------------------
# worlds
# --------------------------------------------------------------------------

def _day(i: int) -> dt.date:
    return START + dt.timedelta(days=i)


def _iso(i: int) -> str:
    return _day(i).isoformat()


def _quarter_start_on_or_after(i: int) -> int:
    d = _day(i)
    q = dt.date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)
    if q < d:
        m = q.month + 3
        q = dt.date(q.year + (m > 12), (m - 1) % 12 + 1, 1)
    return (q - START).days


def _holidays(rng, n_days) -> set:
    out = set()
    for y in range(START.year, _day(n_days).year + 1):
        days = [k for k in range((dt.date(y, 1, 1) - START).days,
                                 (dt.date(y + 1, 1, 1) - START).days)
                if 0 <= k < n_days and _day(k).weekday() < 5]
        if len(days) >= 9:
            for j in rng.choice(len(days), size=9, replace=False):
                out.add(days[int(j)])
    return out


class World:
    """One world: hourly P&L for every series, each series' trading days, its
    TRUE daily returns, its FILE (what the held book records), and the start
    of the covered period."""

    def __init__(self, seed: int, w: int, n_days: int = N_DAYS,
                 cover_days: int = COVER_DAYS):
        rng = np.random.default_rng([seed, w, n_days, cover_days])
        self.n = n_days
        hours = n_days * 24
        f = rng.standard_normal(hours)
        for d in range(n_days):
            if rng.random() < CRASH_P:
                h0 = d * 24 + int(rng.integers(0, 24))
                f[h0:h0 + 6] -= 3.0
        self.cover = (0 if cover_days >= n_days
                      else _quarter_start_on_or_after(n_days - cover_days))
        hol = {"us": _holidays(rng, n_days), "au": _holidays(rng, n_days)}
        weekdays = [d for d in range(n_days) if _day(d).weekday() < 5]
        self.cum, self.days, self.true, self.file = {}, {}, {}, {}
        for s in CANDIDATES + MEMBERS:
            load, noise = (0.6, 0.8) if s in CANDIDATES else (0.7, 0.7)
            h = 0.001 * (load * f + noise * rng.standard_normal(hours))
            self.cum[s] = np.concatenate([[0.0], np.cumsum(h)])
            cal = HOLIDAY_CAL.get(s)
            ds = [d for d in weekdays if d not in hol.get(cal, ())] if cal else list(weekdays)
            self.days[s] = ds
            self.true[s] = {_iso(ds[i]): self.window_sum(s, ds[i - 1], ds[i], CLOSE[s])
                            for i in range(1, len(ds))}
            self.file[s] = self._file(s, rng)

    def window_sum(self, s, prev_day, day, close_h, of=None):
        """The sum of `of`'s (default `s`'s) hourly P&L over (close(prev), close(day)]."""
        c = self.cum[of or s]
        a = min(self.n * 24, prev_day * 24 + close_h)
        b = min(self.n * 24, day * 24 + close_h)
        return float(c[b] - c[a])

    def covered(self, key: str) -> bool:
        return key >= _iso(self.cover)

    def _file(self, s, rng):
        tr = self.true[s]
        dates = sorted(tr)
        if s == "M-unrel":
            stamped = {d: 0.003 * float(rng.standard_normal()) for d in dates}
        elif s == "M-fxlate":
            stamped = {dates[i + 1]: tr[dates[i]] for i in range(len(dates) - 1)}
        elif s in ("M-fxold", "M-usold"):
            stamped = {}
            for i, d in enumerate(dates):
                if self.covered(d):
                    stamped[d] = tr[d]
                elif i + 1 < len(dates):
                    stamped[dates[i + 1]] = tr[d]
        else:
            stamped = dict(tr)
        keys = sorted(stamped)
        drop = set(np.array(keys)[rng.random(len(keys)) < 0.01].tolist())
        return {d: r for d, r in stamped.items() if d not in drop}


# --------------------------------------------------------------------------
# the oracle reader and the arms
# --------------------------------------------------------------------------

def _late_inside(s) -> bool:
    return s == "M-fxlate"


def reader_returns(wd: World, s: str, *, leak=False) -> dict:
    """What a correct CL-410 reader hands g4 for `s`: covered dates only,
    an offset quarter relabelled onto the true trading day, an unrelated
    series nothing. `leak` (P1): an offset series' UNCOVERED stamped dates
    passed through as aligned."""
    f = wd.file[s]
    if s == "M-unrel":
        return {}
    if _late_inside(s):
        ds = [_iso(d) for d in wd.days[s]]
        back = {ds[i + 1]: ds[i] for i in range(len(ds) - 1)}
        out = {back[d]: r for d, r in f.items() if wd.covered(d) and d in back}
    else:
        out = {d: r for d, r in f.items() if wd.covered(d)}
    if leak:                       # amendment 3: every series, both legs
        out.update({d: r for d, r in f.items() if not wd.covered(d) and d not in out})
    return out


def clock_of(rets: dict, held: int, why: str) -> GC.MemberClock:
    if not rets:
        return GC.unmeasured_clock(why)
    return GC.MemberClock("aligned", rets, held, 0, why)


def arm_inputs(wd: World, arm: str, k: str, m: str, plant=None):
    """(candidate returns, member returns, member_clocks, candidate_clock)
    for arm `arm`, candidate `k`, member `m`. `None` member returns mean the
    arm cannot form this pair at all (it is held)."""
    if arm == "B":
        return wd.file[k], wd.file[m], None, None
    if arm in ("A", "C"):
        def rets(s):
            r = reader_returns(wd, s, leak=(plant == "P1" and arm == "A"))
            session = s in SESSION or (plant == "P2" and arm == "C")
            if arm == "C" and session and s != "M-unrel":
                r = dict(r)
                r.update({d: v for d, v in wd.file[s].items() if not wd.covered(d)})
            return r
        cr, mr = rets(k), rets(m)
        cc = clock_of(cr, len(wd.file[k]) - len(cr), "the candidate's reader reading")
        mc = clock_of(mr, len(wd.file[m]) - len(mr), "UNRELATED or outside every period")
        return wd.file[k], wd.file[m], {m: mc}, cc
    if arm == "D":
        if m == "M-unrel":
            return None, None, None, None
        ds = [d for d in range(wd.n) if _day(d).weekday() < 5 and d >= wd.cover]
        # amendment 1: P3 shifts the member leg 12 HOURS (half the overlap),
        # because a whole-day shift is uncorrelated and the tail floor hides it
        m_close = CANDLE_UTC - 12 if plant == "P3" else CANDLE_UTC
        cand, mem = {}, {}
        for i in range(1, len(ds)):
            key = _iso(ds[i])
            cand[key] = wd.window_sum(k, ds[i - 1], ds[i], CANDLE_UTC)
            mem[key] = wd.window_sum(m, ds[i - 1], ds[i], m_close)
        return cand, mem, None, None
    raise ValueError(arm)


def g4(cand, name, rets, mc=None, cc=None):
    return J.g4_correlation_to_book(cand, held_book=[(name, rets, 1.0)],
                                    member_clocks=mc, candidate_clock=cc)


def truth(wd: World, k: str, m: str, covered_only=False):
    """Hayashi-Yoshida on TRUE returns: the candidate summed over the member's
    own windows, on every one of the member's trading days."""
    ds = wd.days[m]
    cand, mem = {}, {}
    for i in range(1, len(ds)):
        key = _iso(ds[i])
        if covered_only and not wd.covered(key):
            continue
        cand[key] = wd.window_sum(m, ds[i - 1], ds[i], CLOSE[m], of=k)
        mem[key] = wd.true[m][key]
    return g4(cand, m, mem)


def truth_on(wd: World, k: str, m: str, keys):
    """Amendment 1: `truth` restricted to the member trading days among the
    keys the arm paired, so the error is alignment and not sampling."""
    ds = wd.days[m]
    keys = set(keys)
    cand, mem = {}, {}
    for i in range(1, len(ds)):
        key = _iso(ds[i])
        if key in keys:
            cand[key] = wd.window_sum(m, ds[i - 1], ds[i], CLOSE[m], of=k)
            mem[key] = wd.true[m][key]
    if len(mem) < 2:
        return None
    return g4(cand, m, mem)


def date_truth(wd: World, k: str, m: str, keys):
    """Amendment 3: both legs' TRUE daily returns on the keys the arm paired
    that are true trading days of both — the DATES question alone."""
    keys = set(keys) & set(wd.true[k]) & set(wd.true[m])
    if len(keys) < 2:
        return None
    return g4({d: wd.true[k][d] for d in keys}, m, {d: wd.true[m][d] for d in keys})


def candle_truth(wd: World, k: str, m: str, keys):
    """Amendment 2: D's truth — both legs' TRUE hourly P&L over D's own
    candle windows, on the keys D paired."""
    c, r, _, _ = arm_inputs(wd, "D", k, m)
    if r is None:
        return None
    keys = set(keys)
    c = {d: v for d, v in c.items() if d in keys}
    r = {d: v for d, v in r.items() if d in keys}
    if len(r) < 2:
        return None
    return g4(c, m, r)


def covered_reading(wd, arm, k, m):
    """Amendment 2: a daily-file arm's reading on its COVERED keys only, and
    own-window truth on the same keys."""
    c, r, mc, cc = arm_inputs(wd, arm, k, m)
    if r is None:
        return None, None
    if mc is not None:
        if cc.state == "unmeasured" or mc[m].state == "unmeasured":
            return None, None
        c, r = dict(cc.returns), dict(mc[m].returns)
    keys = {d for d in set(c) & set(r) if wd.covered(d)}
    if len(keys) < 2:
        return None, None
    rec = g4({d: c[d] for d in keys}, m, {d: r[d] for d in keys})
    return rec, truth_on(wd, k, m, keys)


def cell(wd, arm, k, m, plant=None):
    """(the G4Record or None, the set of member dates the arm paired)."""
    if plant == "P4":
        rec = truth(wd, k, m)
        return rec, set(wd.true[m])
    c, r, mc, cc = arm_inputs(wd, arm, k, m, plant)
    if r is None:
        return None, set()
    if mc is not None:
        a = cc.returns if cc.state != "unmeasured" else {}
        b = mc[m].returns if mc[m].state != "unmeasured" else {}
        keys = set(a) & set(b)
    else:
        keys = set(c) & set(r)
    return g4(c, m, r, mc, cc), keys


# --------------------------------------------------------------------------
# statistics
# --------------------------------------------------------------------------

def paired_p(diffs):
    """One-sided: is the mean of `diffs` above zero (normal approximation)."""
    n = len(diffs)
    if n < 3:
        return 1.0
    mu = sum(diffs) / n
    v = sum((x - mu) ** 2 for x in diffs) / (n - 1)
    if v == 0:
        return 0.0 if mu > 0 else 1.0
    return 0.5 * math.erfc((mu / math.sqrt(v / n)) / math.sqrt(2))


def wilson_upper(x, n, z=1.6448536269514722):
    if n == 0:
        return None
    p = x / n
    den = 1 + z * z / n
    return (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den


# --------------------------------------------------------------------------
# one seed
# --------------------------------------------------------------------------

def run_seed(seed: int, worlds: int, n_days: int = N_DAYS, cover_days: int = COVER_DAYS,
             plant=None, arms=ARMS) -> dict:
    stat = {a: {m: {"cells": 0, "measured": 0, "scored": 0, "permissive": 0,
                    "abs": [], "abs_full": [], "signed": []} for m in MEMBERS} for a in arms}
    per_world = {a: [] for a in arms}
    cov_err = {}
    inv = {"I1": True, "I2": True}
    for w in range(worlds):
        wd = World(seed, w, n_days, cover_days)
        counts = {a: 0 for a in arms}
        for k in CANDIDATES:
            for m in MEMBERS:
                t = truth(wd, k, m)
                for a in arms:
                    rec, keys = cell(wd, a, k, m, plant)
                    s = stat[a][m]
                    s["cells"] += 1
                    if rec is None:
                        continue
                    inv["I1"] &= rec.measured_pairs + rec.unmeasured_pairs == rec.book_size
                    if rec.correlation_to_book is None:
                        continue
                    s["measured"] += 1
                    if m in ADMISSIBLE:
                        counts[a] += 1
                    to = (candle_truth(wd, k, m, keys) if a == "D"
                          else truth_on(wd, k, m, keys) if plant == "P4"
                          else date_truth(wd, k, m, keys))
                    if to is not None and to.correlation_to_book is not None:
                        e = rec.correlation_to_book - to.correlation_to_book
                        s["scored"] += 1
                        s["permissive"] += e < PERMISSIVE
                        s["abs"].append(abs(e))
                        s["signed"].append(e)
                    if t.correlation_to_book is not None:
                        s["abs_full"].append(abs(rec.correlation_to_book - t.correlation_to_book))
                    if a in ("A", "B", "C") and plant is None:
                        cr, ct = covered_reading(wd, a, k, m)
                        if (cr is not None and ct is not None and cr.correlation_to_book is not None
                                and ct.correlation_to_book is not None):
                            cov_err.setdefault(a, {}).setdefault(m, []).append(
                                cr.correlation_to_book - ct.correlation_to_book)
                if plant is None and "A" in arms:
                    mc = reader_returns(wd, m)
                    inv["I2"] &= all(d >= _iso(wd.cover) or _late_inside(m) and d >= _iso(wd.cover - 4)
                                     for d in mc)
        for a in arms:
            per_world[a].append(counts[a])
    summary = {}
    for a in arms:
        summary[a] = {}
        for m in MEMBERS:
            s = stat[a][m]
            summary[a][m] = {"cells": s["cells"], "measured": s["measured"],
                             "scored": s["scored"], "permissive": s["permissive"],
                             "rate": (s["permissive"] / s["scored"]) if s["scored"] else None,
                             "rate_upper95": wilson_upper(s["permissive"], s["scored"]),
                             "mean_abs": (sum(s["abs"]) / len(s["abs"])) if s["abs"] else None,
                             "mean_signed": (sum(s["signed"]) / len(s["signed"])) if s["signed"] else None,
                             "mean_abs_full": ((sum(s["abs_full"]) / len(s["abs_full"]))
                                               if s["abs_full"] else None)}
    # amendment 2: the asynchronous-close attenuation in the covered quarters,
    # each daily-file arm's SIGNED error against own-window truth; D's is 0
    # by construction and not reported as a win
    covered = {a: {m: {"n": len(v), "mean_signed": sum(v) / len(v)}
                   for m, v in by_m.items()} for a, by_m in cov_err.items()}
    return {"summary": summary, "per_world_measured": per_world, "covered_signed": covered,
            "invariants": inv}


def admissible(summary, arm) -> bool:
    for m in ADMISSIBLE:
        s = summary[arm][m]
        if s["scored"] and s["permissive"] / s["scored"] > RATE_MAX:
            return False
    return True


def decide(results: dict, live: dict, m1: dict) -> dict:
    out = {"admissible": {}, "gain": {}, "qualifies": {}}
    for a in ARMS:
        out["admissible"][a] = all(admissible(r["summary"], a) for r in results.values())
    for x in ("B", "C", "D"):
        rows, ok = [], True
        for s, r in results.items():
            diffs = [xi - ai for xi, ai in zip(r["per_world_measured"][x],
                                                r["per_world_measured"]["A"])]
            mu = sum(diffs) / len(diffs)
            p = paired_p(diffs)
            rows.append({"seed": s, "mean_gain": mu, "p": p})
            ok &= p < GAIN_P and mu >= GAIN_MIN
        live_ok = (live.get("state") == "RAN" and live["totals"].get(x) is not None
                   and live["totals"][x] >= live["totals"]["A"])
        q = out["admissible"][x] and ok and live_ok and (x != "C" or m1.get("holds", False))
        out["gain"][x] = {"by_seed": rows, "material_on_every_seed": ok, "live_ok": live_ok}
        out["qualifies"][x] = q
    winners = [x for x in ("B", "C", "D") if out["qualifies"][x]]
    if winners:
        best = max(winners, key=lambda x: min(r["mean_gain"] for r in out["gain"][x]["by_seed"]))
        out["decision"] = best
    else:
        out["decision"] = "A"
    return out


# --------------------------------------------------------------------------
# plants, the twin, determinism
# --------------------------------------------------------------------------

PLANT_MARGIN = 0.25                  # amendment 3: chosen a priori, rigged to the extreme


def _rate(summary, arm, m):
    s = summary[arm][m]
    return s["permissive"] / s["scored"] if s["scored"] else 0.0


def plants(seed: int) -> dict:
    """Amendment 3: a plant is RED only if, on its target member, its
    permissive rate exceeds its UNPLANTED twin's by PLANT_MARGIN."""
    out = {}
    tw_ac = run_seed(seed, PLANT_WORLDS, PLANT_DAYS, arms=("A", "C"))["summary"]
    tw_d = run_seed(seed, PLANT_WORLDS, PLANT_DAYS, PLANT_DAYS, arms=("D",))["summary"]
    r1 = run_seed(seed, PLANT_WORLDS, PLANT_DAYS, plant="P1", arms=("A",))
    out["P1_red"] = _rate(r1["summary"], "A", "M-fxlate") - _rate(tw_ac, "A", "M-fxlate") >= PLANT_MARGIN
    r2 = run_seed(seed, PLANT_WORLDS, PLANT_DAYS, plant="P2", arms=("C",))
    out["P2_red"] = any(_rate(r2["summary"], "C", m) - _rate(tw_ac, "C", m) >= PLANT_MARGIN
                        for m in ("M-fxlate", "M-fxold"))
    r3 = run_seed(seed, PLANT_WORLDS, PLANT_DAYS, PLANT_DAYS, plant="P3", arms=("D",))
    out["P3_red"] = any(_rate(r3["summary"], "D", m) - _rate(tw_d, "D", m) >= PLANT_MARGIN
                        for m in ADMISSIBLE)
    out["twins"] = {"A": {m: _rate(tw_ac, "A", m) for m in ("M-fxlate", "M-fxold")},
                    "C": {m: _rate(tw_ac, "C", m) for m in ("M-fxlate", "M-fxold")},
                    "D": {m: _rate(tw_d, "D", m) for m in ADMISSIBLE}}
    r4 = run_seed(seed, 2, plant="P4", arms=("A",))
    s4 = r4["summary"]["A"]
    out["P4_green"] = all((v["permissive"] == 0 and (v["mean_abs"] or 0.0) <= 1e-12)
                          for v in s4.values())
    out["detail"] = {"P1": r1["summary"]["A"]["M-fxlate"], "P2": {m: r2["summary"]["C"][m]
                     for m in ("M-fxlate", "M-fxold")},
                     "P3": {m: r3["summary"]["D"][m]["rate"] for m in ADMISSIBLE}}
    return out


def twin(seed: int, worlds: int = 3) -> bool:
    ok = True
    for w in range(worlds):
        wd = World(seed, w, 3000, 3000)
        for k in CANDIDATES:
            for m in MEMBERS:
                a, _ = cell(wd, "A", k, m)
                c, _ = cell(wd, "C", k, m)
                ok &= (a.correlation_to_book == c.correlation_to_book
                       and a.unmeasured_pairs == c.unmeasured_pairs)
    return ok


# --------------------------------------------------------------------------
# M1 and the live leg (read-only)
# --------------------------------------------------------------------------

def m1_census() -> dict:
    """Every symbol cached at both 1h and daily: the committed reader's verdict
    per quarter, tallied by the class of its ruled close."""
    from adaptive_apex.series import series_clock as SC
    from adaptive_apex.governance.live_root import live_root
    cache = Path(live_root()) / "data" / "cache"
    stems = sorted(p.name[:-len("_1h.csv")] for p in cache.glob("*_1h.csv"))
    tally = {}
    contradicting = []
    errors = 0
    for stem in stems:
        if "_" not in stem:
            continue
        sym = ".".join(stem.rsplit("_", 1))
        rule = SC.close_rule(sym)
        cls = ("session" if rule.startswith("session_calendar") else
               "fx" if rule.startswith("fx_day") else "utc_day")
        try:
            reading = SC.reading_for(sym)
        except Exception:                     # counted, never silent
            errors += 1
            continue
        t = tally.setdefault(cls, {v: 0 for v in SC.VERDICTS})
        for p in reading.periods:
            t[p.verdict] = t.get(p.verdict, 0) + 1
            if cls == "session" and p.verdict in (SC.OFFSET, SC.MIXED):
                contradicting.append(f"{sym} {p.period} {p.verdict}")
    s = tally.get("session", {})
    measured = sum(s.get(v, 0) for v in ("ALIGNED", "OFFSET", "MIXED"))
    bad = s.get("OFFSET", 0) + s.get("MIXED", 0)
    return {"symbols": len(stems), "errors": errors, "tally": tally,
            "session_measured": measured, "session_contradicting": bad,
            "session_rate": (bad / measured) if measured else None,
            "contradicting": contradicting[:60],
            "holds": bool(measured) and bad / measured <= 0.01}


def live_leg() -> dict:
    """Leave-one-out over the live held book: A, B, C through the committed
    reader; D UNMEASURED by name (no member hourly P&L)."""
    from adaptive_apex.research import held_book as hb
    from adaptive_apex.series import series_clock as SC
    book, report = hb.load_held_book(REPO)
    if not book:
        return {"state": "SKIPPED", "reason": "the live held book is empty"}
    syms = {sid: (rec or {}).get("series_symbol")
            for sid, rec in ((report or {}).get("series") or {}).items()}

    def through_reader(rets, sym, extend_session):
        if not sym:
            return GC.unmeasured_clock("no series symbol")
        reading = SC.reading_for(sym)
        al = SC.align(sorted(rets.items()), reading, kind="return")
        out = {str(d)[:10]: float(v) for d, v in al.pairs}
        if extend_session and SC.close_rule(sym).startswith("session_calendar"):
            for d, why in al.held:
                if why in (SC.OUTSIDE, SC.UNMEASURED) and d in rets and d not in out:
                    out[d] = float(rets[d])
        if not out:
            return GC.unmeasured_clock(f"{sym}: every date held")
        return GC.MemberClock("aligned", out, len(al.held), al.moved, sym)

    rows, totals = {}, {"A": 0, "B": 0, "C": 0, "D": None}
    for sid, rets, _ in book:
        others = [(n, r, w) for n, r, w in book if n != sid]
        if not others or sum(w for *_, w in others) <= 0:
            continue
        row = {}
        for arm in ("A", "B", "C"):
            if arm == "B":
                rec = J.g4_correlation_to_book(rets, held_book=others)
            else:
                ext = arm == "C"
                cc = through_reader(dict(rets), syms.get(sid), ext)
                mcs = {n: through_reader(dict(r), syms.get(n), ext) for n, r, _ in others}
                rec = J.g4_correlation_to_book(rets, held_book=others,
                                               member_clocks=mcs, candidate_clock=cc)
            row[arm] = {"measured": rec.measured_pairs, "book": rec.book_size,
                        "causes": sorted({u.cause for u in rec.unmeasured_members})}
            totals[arm] += rec.measured_pairs
        row["D"] = "UNMEASURED: the held book carries no member hourly P&L"
        rows[sid] = row
    return {"state": "RAN", "members": len(book), "rows": rows, "totals": totals}


# --------------------------------------------------------------------------

R24 = {"sources": "research/R-CL430-daily-join-arms.md", "prereg": str(PREREG.relative_to(REPO))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seeds", type=int, nargs="*")
    ap.add_argument("--worlds", type=int)
    ap.add_argument("--no-live", action="store_true")
    ap.add_argument("--evidence", action="store_true",
                    help="the registered decision run: WORLDS worlds, M1, the live leg, the decision")
    a = ap.parse_args(argv)
    if a.out and not a.evidence:
        print("REFUSED: --out writes the registered records, which only --evidence produces")
        return 2
    if a.worlds is None:
        a.worlds = WORLDS if a.evidence else CHECK_WORLDS
    sha = hashlib.sha1(PREREG.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    declared = (FOLDER / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    if sha != declared:
        print(f"REFUSED: preregistration sha1 {sha} != declared {declared}")
        return 2
    seeds = tuple(a.seeds) if a.seeds else SEEDS
    results = {s: run_seed(s, a.worlds) for s in seeds}
    det = (json.dumps(run_seed(seeds[0], 5), sort_keys=True, default=str)
           == json.dumps(run_seed(seeds[0], 5), sort_keys=True, default=str))
    tw = twin(seeds[0])
    pl = {s: plants(s) for s in seeds}
    if a.evidence:
        live = {"state": "SKIPPED", "reason": "--no-live"} if a.no_live else live_leg()
        m1 = {"holds": False, "state": "SKIPPED"} if a.no_live else m1_census()
        dec = decide(results, live, m1)
    else:
        why = "the machinery check; the decision is the --evidence run's, recorded beside the prereg"
        live = {"state": "SKIPPED", "reason": why}
        m1 = {"holds": False, "state": "SKIPPED"}
        dec = {"decision": "not re-run (" + why + ")"}
    for s, r in results.items():
        print(f"seed {s}: invariants {r['invariants']}")
        for arm in ARMS:
            print("  ", arm, {m: (v["measured"], v["scored"], v["permissive"],
                                  None if v["mean_abs"] is None else round(v["mean_abs"], 4))
                              for m, v in r["summary"][arm].items()})
        print("   covered signed error:", {a: {m: (v["n"], round(v["mean_signed"], 4))
                                               for m, v in bm.items()}
                                           for a, bm in r["covered_signed"].items()})
        print(f"   plants {({k: v for k, v in pl[s].items() if k != 'detail'})}")
    print(f"twin {tw} deterministic {det}")
    print(f"M1: {json.dumps({k: v for k, v in m1.items() if k != 'contradicting'})}")
    print(f"live: {json.dumps(live.get('totals', live))}")
    print(f"decision: {json.dumps(dec, default=str)}")
    ok = (det and tw and all(r["invariants"]["I1"] and r["invariants"]["I2"] for r in results.values())
          and all(p["P1_red"] and p["P2_red"] and p["P3_red"] and p["P4_green"] for p in pl.values()))
    verdict = "GREEN" if ok else "RED"
    print(f"VERDICT {verdict}: {len(seeds)} seed(s) x {a.worlds} worlds, decision "
          f"{dec['decision']}; prereg sha1 {sha[:8]}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        for s, r in results.items():
            rec = {"prereg_sha1": sha, "seed": s, "worlds": a.worlds, "result": r,
                   "plants": pl[s], "twin": tw, "deterministic": det, "m1": m1, "live": live,
                   "decision": dec, "verdict": verdict, "r24": R24}
            write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n",
                         Path(a.out) / f"run_seed{s}.json")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
