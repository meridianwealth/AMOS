"""When an AUX value becomes knowable — one owner, per series (F14 / CL-856, R-CL856-1 option R-c, BUILT
PROVISIONAL 2026-12-02, session A9; research/R-CL856-aux-availability-four-steps.md sections 3-6).

THE GAP (R3). An aux row carries its REFERENCE date only, never the time its value became knowable, so
whether a rule could have read it at the decision was a per-rule choice of lookup
(`run_specifications._aux_at` at-or-before, `_aux_before` strictly before), not a fact on the data. Measured
(note section 5): `aux_trend` read a hash-rate date the store did not yet hold on 39 of 45 live sightings,
a look-ahead every engine and causality proof passes.

WHAT THIS IS. Each aux series is DECLARED one of three kinds:
  * SAME_CLOCK  — on the bar's own clock (own volume, a same-clock leader, a peer panel, TRIN): read at D.
  * PRIOR_CLOSE — published after the bar's close (the VIX, 16:15 ET): read strictly before D.
  * PUBLISHED   — a vendor series with no stated release (hash-rate, chain TVL): read at D - K days, K
                  DERIVED FROM DATA, the fetch sightings' 0.90-quantile 95% upper bound
                  (`runtime/execution_delay.quantile_upper_bound`, the statistic `runtime/publication_lag`
                  already uses: F131, R-CL521-1 (ii)), taken as the larger of all sightings and the
                  near-midnight subset (a sighting hours after midnight understates the decision's lag).
                  Below the statistic's floor (`publication_lag.min_observations`, 29) K is UNMEASURED and
                  the sightings' MAXIMUM is used, stated, never zero (R4 clause (c)); no sighting at all
                  gives no K, and the series is not read as known.
A name the owner does not declare is UNDECLARED: reported, never read as known.

A SIGHTING is (t, newest): at instant t the store's newest date for the series was `newest`. Its lag at
the decision is k = (date(t) - 1) - newest, in DATES: which date the store held when bar D's decision was
taken. Sources: the producer's vintage rows (`aux_feeds.refresh_due` writes `newest_by_series`, R-b) and
the loop log's "feeds last <series> <date>" lines (the only record before R-b).

HELD. `run_specifications.AUX_AVAILABILITY` stays False until Hussain's yes on R-CL856-1 (and the note's
pre-registered run 2); until then no rule reads through this owner and no verdict moves.

Pure except `sightings_from_store` (reads the files it is given). No clock: `t` comes from the record.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple

SAME_CLOCK = "SAME_CLOCK"
PRIOR_CLOSE = "PRIOR_CLOSE"
PUBLISHED = "PUBLISHED"
UNDECLARED = "UNDECLARED"

MEASURED = "MEASURED"
UNMEASURED = "UNMEASURED"
NO_SIGHTINGS = "NO_SIGHTINGS"

#: The quantile and confidence of K: the estate's own lag statistic (F131), not a new choice.
Q = 0.90
CONFIDENCE = 0.95

#: The near-midnight subset: sightings within this many hours after a midnight. Chosen a priori in the
#: note's section 3.3: the producer's retry interval, `aux_feeds.RETRY_AFTER_S` (6 h).
NEAR_HOURS = 6

#: Declarations by exact name, then by prefix. Grounds: note sections 1 and 3.1 (M3: the readers found
#: correct are SAME_CLOCK, and the VIX PRIOR_CLOSE, as today).
DECLARED = {
    "hash-rate": PUBLISHED,
    "vix": PRIOR_CLOSE,
    "trin": SAME_CLOCK,
}
PREFIXES: Tuple[Tuple[str, str], ...] = (
    ("tvl.", PUBLISHED),
    ("vol.", SAME_CLOCK),
    ("lvrank", SAME_CLOCK),
)

#: The frozen artifact's newest date per series: a sighting that still saw it is the store before the
#: producer ran, an outage and not a publication lag, so it is left out of K. Primary source: the note's
#: step-4 pre-registration (6cef2510), "N not the frozen artifact's 2026-08-24". Measured 2026-12-02 on
#: the live stores: 60 hash-rate sightings since 2026-10-19 give K = 63 with them and K = 7 (48
#: sightings, 32 near midnight) without, against run 1's K = 8 on 45.
FROZEN_NEWEST = {"hash-rate": "2026-08-24"}

_LOG_LINE = re.compile(r"feeds last (\S+) (\d{4}-\d\d-\d\d)")


def kind_of(name: str) -> str:
    if name in DECLARED:
        return DECLARED[name]
    for pre, kind in PREFIXES:
        if name.startswith(pre):
            return kind
    return UNDECLARED


def lag_of(t: _dt.datetime, newest: _dt.date) -> int:
    """k, in dates: at a decision taken on date(t), the store held `newest`, so a read of D - 1 (the last
    complete day) is k days ahead of what was held."""
    return ((t.date() - _dt.timedelta(days=1)) - newest).days


@dataclass(frozen=True)
class Lag:
    """K for one series, how it was reached, and from how many sightings."""
    k: Optional[int]
    state: str
    n_all: int
    n_near: int
    k_all: Optional[int]
    k_near: Optional[int]

    def record(self) -> dict:
        return {"k": self.k, "state": self.state, "n_all": self.n_all, "n_near": self.n_near,
                "k_all": self.k_all, "k_near": self.k_near,
                "rule": "max(p90 95% upper bound on all, on near-midnight); below the floor the maximum"}


def _one(ks: Sequence[int]) -> Tuple[Optional[int], str]:
    from adaptive_apex.runtime.execution_delay import quantile_upper_bound
    from adaptive_apex.runtime.publication_lag import min_observations
    if not ks:
        return None, NO_SIGHTINGS
    if len(ks) < min_observations(Q, CONFIDENCE):
        return max(ks), UNMEASURED
    return int(quantile_upper_bound(list(ks), Q, CONFIDENCE)), MEASURED


def declared_lag(sightings: Iterable[Tuple[_dt.datetime, _dt.date]]) -> Lag:
    """K from (t, newest) sightings: the larger of the all-sightings and near-midnight figures. The state
    is the WEAKER of the two that produced a figure (UNMEASURED if either is), so a measured K never
    rests on an unmeasured subset."""
    s = list(sightings)
    ks = [lag_of(t, n) for t, n in s]
    near = [lag_of(t, n) for t, n in s if t.hour < NEAR_HOURS]
    k_all, st_all = _one(ks)
    k_near, st_near = _one(near)
    got = [k for k in (k_all, k_near) if k is not None]
    if not got:
        return Lag(None, NO_SIGHTINGS, len(ks), len(near), None, None)
    states = {st for st, k in ((st_all, k_all), (st_near, k_near)) if k is not None}
    state = UNMEASURED if UNMEASURED in states or st_near == NO_SIGHTINGS else MEASURED
    return Lag(max(max(got), 0), state, len(ks), len(near), k_all, k_near)


def read_date(name: str, d: str, lag: Optional[Lag] = None) -> Optional[str]:
    """The newest reference date a rule deciding at bar date `d` may read of `name`, as an ISO date, or
    None when nothing may be read as known (UNDECLARED, or PUBLISHED with no K). SAME_CLOCK -> d;
    PRIOR_CLOSE -> the day before d (strictly before); PUBLISHED -> d - K."""
    kind = kind_of(name)
    day = _dt.date.fromisoformat(str(d)[:10])
    if kind == SAME_CLOCK:
        return day.isoformat()
    if kind == PRIOR_CLOSE:
        return (day - _dt.timedelta(days=1)).isoformat()
    if kind == PUBLISHED and lag is not None and lag.k is not None:
        return (day - _dt.timedelta(days=lag.k)).isoformat()
    return None


def read_at(name: str, d: str, series: Optional[dict], lag: Optional[Lag] = None):
    """The newest value of `series` (ISO date -> value) dated at or before `read_date`; never a later one."""
    if not series:
        return None
    cut = read_date(name, d, lag)
    if cut is None:
        return None
    keys = [k for k in series if k[:10] <= cut]
    return series[max(keys)] if keys else None


# -- sightings -----------------------------------------------------------------------------------------
def sightings_from_vintages(rows: Iterable[dict], name: str) -> List[Tuple[_dt.datetime, _dt.date]]:
    """(t, newest) from the producer's vintage rows that carry `newest_by_series` (R-b)."""
    out = []
    for r in rows:
        nb = (r or {}).get("newest_by_series") or {}
        n = nb.get(name)
        if not n or not r.get("t"):
            continue
        try:
            t = _dt.datetime.fromisoformat(r["t"])
            if t.tzinfo is not None:                 # one convention with the log: naive UTC
                t = t.astimezone(_dt.timezone.utc).replace(tzinfo=None)
            out.append((t, _dt.date.fromisoformat(n[:10])))
        except ValueError:
            continue
    return out


def sightings_from_log(lines: Iterable[str], name: str) -> List[Tuple[_dt.datetime, _dt.date]]:
    """(t, newest) from loop-log lines "<ISO t> ... feeds last <series> <date>", the record before R-b."""
    out = []
    for line in lines:
        m = _LOG_LINE.search(line)
        if not m or m.group(1) != name:
            continue
        try:
            out.append((_dt.datetime.fromisoformat(line[:23]), _dt.date.fromisoformat(m.group(2))))
        except ValueError:
            continue
    return out


def sightings_from_store(name: str, *, vintages=None, log=None,
                         since: Optional[_dt.date] = None) -> List[Tuple[_dt.datetime, _dt.date]]:
    """Both sources, de-duplicated by (t, newest), from `since` (the note's live window starts
    2026-10-19), less any sighting of the frozen artifact (`FROZEN_NEWEST`). A missing or unreadable
    file contributes nothing."""
    got = set()
    if vintages is not None:
        try:
            from adaptive_apex.governance.jsonl_rows import lines as _lines   # CL-672: NUL residue
            with open(vintages, encoding="utf-8", errors="replace") as fh:
                rows = []
                for line in _lines(fh, str(vintages)):
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        continue
            got.update(sightings_from_vintages(rows, name))
        except OSError:
            pass
    if log is not None:
        try:
            with open(log, encoding="utf-8", errors="replace") as fh:
                got.update(sightings_from_log(fh, name))
        except OSError:
            pass
    frozen = FROZEN_NEWEST.get(name)
    out = sorted((t, n) for t, n in got if n.isoformat() != frozen)
    if since is not None:
        out = [(t, n) for t, n in out if t.date() >= since]
    return out
