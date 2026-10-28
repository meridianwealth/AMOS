r"""Is a symbol's DAILY file the same instrument as its own 1h file, quarter by quarter?

F03 `DATA-GATE-GATES-NOTHING`, fault CL-415 (logged by prod-8a while folding
F14 / CL-410, 2026-10-27).

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
The row: *"for some cached instruments the daily file and the 1h file of the
SAME symbol describe unrelated returns ... nothing refuses or names the pair."*
What the estate does today in its absence: station 1 (`research/data_gate`)
judges ONE file per hunt interval against itself; `series_clock` reads the pair
UNRELATED and stops there, because a correlation can say "unrelated" and never
"a different instrument". So a daily cell is judged on whatever the daily file
holds, and every reader that joins the daily file to the intraday one
(`research/g4_clock`, the held book's members, a pre-sample block) compares two
instruments under one name.

WHAT STATION 1 RESTATED (research/R-CL415-sibling-identity.md §1)
=================================================================
* The row's class is TWO classes, and only one is an identity fault. On the
  crypto names the daily file is a DIFFERENT, older token that shared the
  ticker (UNI-USD.CC: daily from 2019-10 at 0.0076 ending 2025-04 at 0.00016;
  Uniswap launched 2020-09 and its 1h file reads 7.20 today) — 22 symbols by
  the whole-file table, not the row's 5. The JPY and NOK crosses are the SAME
  instrument: their levels agree on 1,576 of 1,576 dates within 2%; the
  daily file sits on a 3-significant-figure grid (JPYCHF 0.19% of price, 79%
  unchanged days) — the existing GATING `quantised` check's class, not this one.
* A return correlation cannot decide identity: a pegged coin (USDC) reads
  UNRELATED because its returns are noise, and a collision correlated with its
  namesake (LUNA) reads related. LEVELS decide it, as Schwenkler, Shah & Yang
  decide which providers' series under one ticker are one coin (grade A).

THE READING (pre-registered: artifacts/mc_cl415_sibling_identity/preregistration.md,
sha in prereg_sha1.txt, written before this module)
==============================================================================
Per calendar quarter of the daily file and lag l in (-1, 0, +1):
L(D) = ln(daily(D) / h(D + l)), h(X) the close of the last 1h bar closing at
or before the series' RULED close of X (`series_clock.anchor_close_utc`),
within `H_TOL` of it. level(l) = median |L|; track(l) is the VARIANCE RATIO of
L itself, median |L(D_i) - L(D_{i-K})| / (sqrt K * median |L(D_i) -
L(D_{i-1})|), K = 10 kept dates: ~1/sqrt K = 0.32 for one instrument (L is
stationary noise), ~1 for two (L is a random walk). It is the third form: a
one-day ratio to the daily move read an illiquid ADR's 1h bid-ask bounce as a
divergence (DIFTY 8 of 19 quarters at a constant level, amendment 1), and the
same ratio over five days still did on a 3% spread (amendment 3).

* UNMEASURED: no lag forms `N_MIN` (40) values (`series_clock.N_MIN`).
* A class with NO corporate actions (`NO_ACTION_SUFFIXES`: `.CC`, `.FOREX`)
  carries the same price in the same unit in both files, so a level gap is
  evidence: a lag is contradicted when level > `LEVEL_MAX` (ln 3 =
  `data_defects.IDENTITY_MAX_RATIO`, addendum 226, reused) or when level >
  `LEVEL_FLOOR` (0.10, a priori: Alexander & Dakos 2020 measure minor-coin
  cross-venue gaps "more than 10%") AND track > `TRACK_MAX`.
* Every other class may have its daily file ADJUSTED for splits and dividends
  while the 1h file is not, so a level gap is NOT evidence: a lag is
  contradicted when track > `TRACK_MAX` (10^(-1/4) = 0.5623: the geometric
  midpoint of 1/sqrt K and 1, an a priori rule, amendment 3).
* CONSISTENT when some measured lag is not contradicted (identity at SOME
  clock: which clock is `series_clock`'s question); else CONTRADICTED.

THE WITNESS
===========
Where quarters are contradicted, which file is the instrument is named only on
a third source: the venue reference snapshot. A file within `LEVEL_MAX` of the
reference on its date while the other is not is WITNESSED; otherwise which
file is wrong is UNDETERMINED and both are held. A file that has no bar near
the snapshot date is not within it.

WHAT THIS DOES THAT NO CHECK REQUIRES
=====================================
It reads every quarter rather than the window a check covers, so a collision
in part of the history is located; it separates "the same instrument, rounded"
from "another instrument"; it names which file the venue supports instead of
refusing both blindly; and its reading is keyed on the files' content, so a
refetch is a new reading.

LIMITS (stated; research note §6)
=================================
* The pair measured is the daily file against the 1h file. A 15m, 4h or 8h
  file is not read against anything here.
* A level gap on an equity is not evidence, so an equity collision whose two
  instruments TRACK each other (two share classes of one company) is not
  seen. The track route sees any two instruments that move apart.
* The venue snapshot is one date. A file that was the instrument on that date
  and another one earlier is located by its quarters, not by the witness.

DETERMINISM: no clock is read; nothing is random; cache readings are memoised
on the files' (path, size, mtime) and keep the verdicts only, never the rows.
"""
from __future__ import annotations

import bisect
import datetime as _dt
import math
import os
import pathlib
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.data_defects import IDENTITY_MAX_RATIO, Reading
from adaptive_apex.series import series_clock as _sc

LAGS: Tuple[int, ...] = (-1, 0, 1)
N_MIN = _sc.N_MIN
#: ln 3: the estate's identity line, reused (addendum 226), never re-chosen.
LEVEL_MAX = math.log(IDENTITY_MAX_RATIO)
LEVEL_FLOOR = 0.10
#: the variance ratio's horizon in kept dates (pre-registration amendment 3:
#: chosen on exploration seed 99 between 5 and 10 by the wider separation)
K = 10
#: the track line: the geometric midpoint of the two theoretical values, one
#: instrument 1/sqrt K and two instruments 1, so 10^(-1/4) = 0.5623 (amendment
#: 3, an a priori rule; it replaced 1.0 when the statistic changed)
TRACK_MAX = K ** -0.25
#: the ORIGINAL statistic's line, kept only for the plant "k1" (amendment 3)
TRACK_MAX_K1 = 1.0
#: a 1h bar stands for the ruled close only if it closes within this of it
H_TOL = _dt.timedelta(hours=6)
#: the witness reads each file's bar on the snapshot date or up to this before
WITNESS_DAYS = 3
NO_ACTION_SUFFIXES = (".CC", ".FOREX")

CONSISTENT = "CONSISTENT"
CONTRADICTED = "CONTRADICTED"
UNMEASURED = "UNMEASURED"
VERDICTS = (CONSISTENT, CONTRADICTED, UNMEASURED)
DAILY = "daily"
INTRADAY = "intraday"

#: THE PLANTS (scripts/mc_cl415_sibling_identity.py). Never set outside the gate.
#: "nolevel" removes the level route; "notrack" removes the track route;
#: "levelforequity" admits a level gap as evidence on every class; "k1" reads
#: the track over ONE kept date (amendment 1's rejected statistic);
#: "wholefile" copies one whole-file verdict to every quarter.
PLANT: Optional[str] = None


def corporate_actions(symbol: str) -> bool:
    """True where the daily file may be adjusted and the 1h file not."""
    return not symbol.endswith(NO_ACTION_SUFFIXES)


# ------------------------------------------------------------------ arithmetic

def _closes_by_time(h1_rows: Sequence[Tuple[str, float]]):
    """(close times, closes) of the 1h bars, keyed by their OPEN (EODHD
    intraday keys are UTC bar opens; a bar closes one hour later)."""
    rows = sorted((k[:16], float(v)) for k, v in h1_rows if v and float(v) > 0)
    times = [_dt.datetime.fromisoformat(k).replace(tzinfo=_sc.UTC) + _dt.timedelta(hours=1)
             for k, _ in rows]
    return times, [v for _, v in rows]


#: the ruled close per (close rule, day): it depends on the suffix's rule only
_ANCHOR: Dict[str, Dict[_dt.date, _dt.datetime]] = {}


def level_points(symbol: str, daily_rows: Sequence[Tuple[str, float]],
                 times: Sequence[_dt.datetime], closes: Sequence[float],
                 lag: int) -> List[Tuple[str, float, float]]:
    """[(date, L, daily close)] for every daily date whose lagged ruled close
    has a 1h bar closing at or before it within `H_TOL`."""
    out = []
    if not times:
        return out
    lo, hi = times[0], times[-1] + _dt.timedelta(hours=2)
    memo = _ANCHOR.setdefault(_sc.close_rule(symbol), {})
    for k, v in sorted((k[:10], float(v)) for k, v in daily_rows if v and float(v) > 0):
        d = _dt.date.fromisoformat(k) + _dt.timedelta(days=lag)
        c = memo.get(d)
        if c is None:
            c = memo[d] = _sc.anchor_close_utc(symbol, d)
        if c < lo or c > hi:
            continue
        i = bisect.bisect_right(times, c) - 1
        if i < 0 or c - times[i] > H_TOL:
            continue
        out.append((k, math.log(v / closes[i]), v))
    return out


def lag_stats(points: Sequence[Tuple[str, float, float]]) -> Optional[dict]:
    """level and track over one quarter's points at one lag."""
    if len(points) < N_MIN:
        return None
    level = statistics.median(abs(x) for _, x, _ in points)
    if PLANT == "k1":
        # the ORIGINAL statistic (one-day dL over the daily move), refuted by
        # amendments 1 and 3; reachable only as the gate's plant
        dl = [abs(b[1] - a[1]) for a, b in zip(points, points[1:])]
        r = [abs(math.log(b[2] / a[2])) for a, b in zip(points, points[1:])]
        mr = statistics.median(r)
        return {"n": len(points), "level": level,
                "track": None if mr <= 0 else statistics.median(dl) / mr}
    # amendment 3: the variance ratio of L itself (Lo & MacKinlay 1988). One
    # instrument's L is stationary — noise of any kind, a bounce, rounding, an
    # auction, a clock — and reads ~1/sqrt K; two instruments' L is a random
    # walk however correlated they are, and reads ~1
    d1 = statistics.median(abs(b[1] - a[1]) for a, b in zip(points, points[1:]))
    dk = statistics.median(abs(b[1] - a[1]) for a, b in zip(points, points[K:]))
    track = None if d1 <= 0 else dk / (math.sqrt(K) * d1)
    return {"n": len(points), "level": level, "track": track}


def contradicted(st: dict, actions: bool) -> bool:
    """The pre-registered rule for one lag."""
    level, track = st["level"], st["track"]
    line = TRACK_MAX_K1 if PLANT == "k1" else TRACK_MAX
    by_track = track is not None and track > line
    if PLANT == "notrack":
        by_track = False
    if actions and PLANT != "levelforequity":
        return by_track
    if PLANT == "nolevel":
        return by_track
    return level > LEVEL_MAX or (level > LEVEL_FLOOR and by_track)


# --------------------------------------------------------------------- reading

@dataclass
class QuarterIdentity:
    period: str
    start: str
    end: str
    verdict: str
    by_lag: Dict[int, Optional[dict]]
    reason: str = ""

    def record(self) -> dict:
        return {"period": self.period, "start": self.start, "end": self.end,
                "verdict": self.verdict, "reason": self.reason,
                "by_lag": {str(l): (None if s is None else
                                    {"n": s["n"], "level": round(s["level"], 5),
                                     "track": None if s["track"] is None else round(s["track"], 4),
                                     "contradicted": s.get("contradicted")})
                           for l, s in self.by_lag.items()}}


@dataclass
class IdentityReading:
    symbol: str
    corporate_actions: bool
    quarters: List[QuarterIdentity]
    witness: Optional[str] = None
    witness_detail: str = ""
    source: Dict[str, object] = field(default_factory=dict)

    def tally(self) -> Dict[str, int]:
        out = {v: 0 for v in VERDICTS}
        for q in self.quarters:
            out[q.verdict] += 1
        return out

    def contradicted_quarters(self, start: Optional[str] = None,
                              end: Optional[str] = None) -> List[QuarterIdentity]:
        """CONTRADICTED quarters overlapping [start, end] (ISO dates; None is open)."""
        return [q for q in self.quarters if q.verdict == CONTRADICTED
                and (end is None or q.start <= end[:10])
                and (start is None or q.end >= start[:10])]

    def record(self) -> dict:
        return {"symbol": self.symbol, "corporate_actions": self.corporate_actions,
                "tally": self.tally(), "witness": self.witness,
                "witness_detail": self.witness_detail, "source": self.source,
                "quarters": [q.record() for q in self.quarters]}


def _bar_on(rows: Sequence[Tuple[str, float]], day: _dt.date) -> Optional[Tuple[str, float]]:
    """The last row dated on `day` or up to `WITNESS_DAYS` before it."""
    best = None
    lo = (day - _dt.timedelta(days=WITNESS_DAYS)).isoformat()
    hi = day.isoformat()
    for k, v in rows:
        d = k[:10]
        if lo <= d <= hi and v and float(v) > 0 and (best is None or k >= best[0]):
            best = (k, float(v))
    return best


def witness(daily_rows: Sequence[Tuple[str, float]], h1_rows: Sequence[Tuple[str, float]],
            reference: Optional[Tuple[str, float]]) -> Tuple[Optional[str], str]:
    """Which file the venue reference (date, price) supports, or None."""
    if not reference or not reference[1] or float(reference[1]) <= 0:
        return None, "no venue reference: which file is the instrument is UNDETERMINED"
    day = _dt.date.fromisoformat(str(reference[0])[:10])
    ref = float(reference[1])
    got = {}
    for name, rows in ((DAILY, daily_rows), (INTRADAY, h1_rows)):
        bar = _bar_on(rows, day)
        got[name] = (None if bar is None else
                     (bar, abs(math.log(bar[1] / ref)) <= LEVEL_MAX))
    within = [n for n, g in got.items() if g is not None and g[1]]
    desc = "; ".join(f"{n} " + ("no bar near the snapshot" if g is None else
                                f"{g[0][1]:.6g} on {g[0][0][:10]}")
                     for n, g in got.items())
    detail = f"venue {ref:.6g} on {day.isoformat()}: {desc}"
    if len(within) == 1:
        return within[0], f"{within[0]} WITNESSED — {detail}"
    return None, f"no single file witnessed — {detail}"


def read_identity(symbol: str, daily_rows: Sequence[Tuple[str, float]],
                  h1_rows: Sequence[Tuple[str, float]], *,
                  reference: Optional[Tuple[str, float]] = None) -> IdentityReading:
    """One verdict per calendar quarter of the daily file."""
    actions = corporate_actions(symbol)
    times, closes = _closes_by_time(h1_rows)
    daily = sorted((k[:10], float(v)) for k, v in daily_rows if v and float(v) > 0)
    lags = LAGS
    pts = {l: level_points(symbol, daily, times, closes, l) for l in lags}
    by_q: Dict[str, List[str]] = {}
    for k, _ in daily:
        by_q.setdefault(_sc.quarter_of(k), []).append(k)
    whole = None
    if PLANT == "wholefile":
        stats = {l: lag_stats(p) for l, p in pts.items()}
        meas = {l: s for l, s in stats.items() if s is not None}
        whole = (UNMEASURED if not meas else
                 CONSISTENT if any(not contradicted(s, actions) for s in meas.values())
                 else CONTRADICTED)
    grouped: Dict[int, Dict[str, list]] = {}
    for l, p in pts.items():
        g = grouped[l] = {}
        for row in p:
            g.setdefault(_sc.quarter_of(row[0]), []).append(row)
    quarters = []
    for q in sorted(by_q):
        ks = by_q[q]
        st: Dict[int, Optional[dict]] = {}
        for l in lags:
            s = lag_stats(grouped[l].get(q, []))
            if s is not None:
                s["contradicted"] = contradicted(s, actions)
            st[l] = s
        meas = [s for s in st.values() if s is not None]
        if whole is not None and meas:
            verdict, why = whole, "PLANT wholefile"
        elif not meas:
            verdict, why = UNMEASURED, f"no lag forms {N_MIN} pairs"
        elif any(not s["contradicted"] for s in meas):
            verdict, why = CONSISTENT, ""
        else:
            best = min(meas, key=lambda s: s["level"])
            verdict = CONTRADICTED
            why = (f"level {best['level']:.3f}"
                   + ("" if best["track"] is None else f", track {best['track']:.2f}")
                   + (" (equity: track only)" if actions else ""))
        quarters.append(QuarterIdentity(q, ks[0], ks[-1], verdict, st, why))
    w, wd = (None, "")
    if any(q.verdict == CONTRADICTED for q in quarters):
        w, wd = witness(daily, h1_rows, reference)
    return IdentityReading(symbol, actions, quarters, w, wd)


# --------------------------------------------------------------- station 1

def judged_file(interval: str) -> Optional[str]:
    """Which file of the pair a hunt interval judges."""
    if interval in ("1d", "daily", "d"):
        return DAILY
    if interval == "1h":
        return INTRADAY
    return None


def station_reading(reading: Optional[IdentityReading], interval: str,
                    start: Optional[str], end: Optional[str]) -> Reading:
    """The data gate's `sibling_identity` value for the file `interval`
    judges over [start, end]: the number of CONTRADICTED quarters in that
    span, none counted where the witness names the judged file. None where
    the pair cannot answer, with the reason."""
    judged = judged_file(interval)
    if judged is None:
        return Reading("sibling_identity", None, "",
                       why=f"interval {interval}: the pair measured is daily vs 1h")
    if reading is None:
        return Reading("sibling_identity", None, "", why="no daily/1h pair cached")
    measured = [q for q in reading.quarters if q.verdict != UNMEASURED
                and (end is None or q.start <= end[:10])
                and (start is None or q.end >= start[:10])]
    if not measured:
        return Reading("sibling_identity", None, "",
                       why="no quarter of the pair measured inside the judged span")
    bad = reading.contradicted_quarters(start, end)
    if bad and reading.witness == judged:
        return Reading("sibling_identity", 0.0,
                       f"{len(bad)} of {len(measured)} quarters contradict the "
                       f"{'1h' if judged == INTRADAY else 'daily'} sibling; {reading.witness_detail}"[:300])
    if not bad:
        return Reading("sibling_identity", 0.0,
                       f"{len(measured)} quarter(s) of the daily/1h pair agree")
    first, last = bad[0], bad[-1]
    return Reading("sibling_identity", float(len(bad)),
                   f"{len(bad)} of {len(measured)} quarters {first.period}..{last.period} "
                   f"read the daily and 1h files as different instruments "
                   f"({first.reason}); {reading.witness_detail or 'witness UNDETERMINED'}"[:300])


# ------------------------------------------------------------------- the cache

_MEMO: Dict[tuple, IdentityReading] = {}


def _cache_dir(cache_dir) -> pathlib.Path:
    if cache_dir is not None:
        return pathlib.Path(cache_dir)
    from adaptive_apex.governance.live_root import live_root
    return pathlib.Path(live_root()) / "data" / "cache"


def venue_reference(symbol: str, cache: pathlib.Path) -> Tuple[Optional[Tuple[str, float]], Optional[pathlib.Path]]:
    """(snapshot date, price) for `symbol` from the venue reference snapshot,
    keyed as the creation loop keys it (the vendor suffix stripped)."""
    p = cache / "kraken_reference_prices.json"
    if not p.exists():
        return None, None
    try:
        import json
        from adaptive_apex.runtime.durable_replace import read_shared_text
        raw = json.loads(read_shared_text(str(p), encoding="utf-8"))
        px = (raw.get("prices") or {}).get(symbol.split(".")[0])
        if px and raw.get("fetched_on"):
            return (str(raw["fetched_on"]), float(px)), p
    except (OSError, ValueError, TypeError):
        pass
    return None, p


def reading_for(symbol: str, *, cache_dir=None, daily_path=None) -> Optional[IdentityReading]:
    """The identity reading of `symbol`'s daily file (the one
    `series/adjusted_source.resolve` chooses, unless `daily_path` names
    another) against its own 1h file; None when either is absent. Read-only;
    memoised on the files' (path, size, mtime)."""
    cache = _cache_dir(cache_dir)
    stem = symbol.replace(".", "_")
    column = None
    if daily_path is None:
        from adaptive_apex.series import adjusted_source
        chosen = adjusted_source.resolve(stem, cache).chosen
        if chosen is None:
            return None
        daily_path, column = pathlib.Path(chosen.path), chosen.column
    daily_path = pathlib.Path(daily_path)
    h1 = cache / f"{stem}_1h.csv"
    if not daily_path.exists() or not h1.exists():
        return None
    ref, ref_path = venue_reference(symbol, cache)
    key = (symbol, PLANT) + tuple(_sc._stat(p) for p in [daily_path, h1] + ([ref_path] if ref_path else []))
    if key in _MEMO:
        return _MEMO[key]
    rd = read_identity(symbol, _sc._read_rows(daily_path, column), _sc._read_rows(h1),
                       reference=ref)
    rd.source = {"daily": daily_path.name, "intraday": h1.name,
                 "reference": None if ref is None else {"date": ref[0], "price": ref[1]},
                 "close_rule": _sc.close_rule(symbol)}
    _MEMO[key] = rd
    return rd


def reading_for_series(symbol: str, interval: str, series: Sequence[Tuple[str, float]], *,
                       cache_dir=None) -> Optional[IdentityReading]:
    """The reading of the series a caller ACTUALLY JUDGES — after its trusted
    prefix, its launch cut and any seam repair — against the same symbol's
    other cached file. A daily hunt's series is the daily side and the 1h file
    is read from the cache; a 1h hunt's series is the 1h side and the daily
    file is the one `series/adjusted_source.resolve` chooses. Reading the raw
    file instead would contradict a series the seam repair already fixed
    (MXNZAR.FOREX's x1000 steps, CL-308). Not memoised: the series is the
    caller's. None where the other file is absent or the interval is neither."""
    judged = judged_file(interval)
    if judged is None or not series:
        return None
    cache = _cache_dir(cache_dir)
    stem = symbol.replace(".", "_")
    if judged == DAILY:
        h1 = cache / f"{stem}_1h.csv"
        if not h1.exists():
            return None
        daily_rows, h1_rows = list(series), _sc._read_rows(h1)
        source = {"daily": "the judged series", "intraday": h1.name}
    else:
        from adaptive_apex.series import adjusted_source
        chosen = adjusted_source.resolve(stem, cache).chosen
        if chosen is None or not pathlib.Path(chosen.path).exists():
            return None
        daily_rows = _sc._read_rows(pathlib.Path(chosen.path), chosen.column)
        h1_rows = list(series)
        source = {"daily": pathlib.Path(chosen.path).name, "intraday": "the judged series"}
    ref, _ = venue_reference(symbol, cache)
    rd = read_identity(symbol, daily_rows, h1_rows, reference=ref)
    rd.source = {**source, "reference": None if ref is None else {"date": ref[0], "price": ref[1]},
                 "close_rule": _sc.close_rule(symbol)}
    return rd
