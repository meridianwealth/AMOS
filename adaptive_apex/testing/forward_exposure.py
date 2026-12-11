"""What a forward record OBSERVED: one point per BAR, and whether the engine
was exposed to the market at all — `L12 CR-FORWARD-EXPOSURE` (fault cluster
F16, rows CL-08 and CL-63), built 2026-10-07.

THE GAP, NAMED BEFORE THE BUILD (R3). Two faults, one mechanism: **a loop
cycle is read as an observation.**

* CL-08. `data/tester/t1_state.jsonl` is appended once per T1 cycle, ~46 a
  data day, so most of its rows are COPIES of the last bar. Every row was
  fed to `t1_paper.paper_running_score`, so the 20-point floor was met by
  repeats inside one day and the Sharpe was taken over exact zeros between
  copies. Measured 2026-10-07: S-BG-0238 917 rows on 20 bar dates; every
  scored strategy published from at most 21 dates. The same series reached
  family fade's 5-period trend window (10 rows is about five hours) and the
  emitter's drawdown, which aligned strategies by ROW INDEX, not by date.
* CL-63. "No trades" reaches every forward consumer the same way whether
  the rule saw new bars and gave no signal (QUIET), no bar reached the
  engine (STALE), a leg could not be priced (BLOCKED), or an order was
  dropped or left outstanding (STUCK). What the estate did in the gap's
  absence: a halted engine read as a strategy with no edge, and the family
  fade and the evidence floor could learn that from an engine fault.

THE PRECEDENTS THIS FOLLOWS, NOT RE-INVENTS. `g3_resolution.step` already
counts DISTINCT `period_end` dates, after its own first dry run found
"T1 appends one per hourly cycle"; `g3_resolution.paper_daily_returns`
already reduces to one point per date. Neither reached the running score.
`contracts/observation.py` already states the rule that an absent
observation must never pass as a zero; exposure is that rule for periods.

WHAT IT DOES THAT NO CHECK REQUIRES:
  * ONE POINT PER BAR, PER LEG, THEN ACROSS LEGS. A leg's repeats collapse
    to its last snapshot for that date BEFORE legs are averaged, so a leg
    that ran more cycles cannot outweigh its sibling (the weighting
    `paper_daily_returns` gets wrong for a multi-leg strategy, latent today
    because every registered strategy has one leg). A leg with no new bar
    on a date carries its equity forward, which is what a leg without a
    bar actually holds.
  * THE BARS INSIDE ONE STEP. A step that processes several bars records
    their equities (`bar_equity`, written by `t1_paper.step_paper` from
    2026-10-07), so a resumption after a gap is several observations, not
    one. Rows written before then carry only their last bar, and the basis
    says how many points came from which source.
  * ANNUALISED BY THE SERIES' OWN CALENDAR, not by 252 for everything:
    q = returns per year over the span the returns cover (derived from
    data, Lo 2002's sqrt(q) rule). A 24/7 crypto series and a five-day
    equity series then annualise on their own clocks, and a gap in the
    data lowers q instead of being silently treated as one day.
  * THE NOISE TRAVELS WITH THE NUMBER: n, q and Lo's IID standard error
    ride on every score, so a reader can see that a 20-bar Sharpe of 0.5
    has a standard error several times its size.
  * EXPOSURE PER PERIOD, with a closed vocabulary. Only ACTIVE and QUIET
    are exposure; WAITING (no bar is due yet) is neither evidence nor a
    fault; STALE, BLOCKED and STUCK are faults and are never counted as
    "no signal".

R1 — BASES.
  * SCORE_FLOOR_POINTS = 20: the existing a-priori floor
    (`t1_paper.paper_running_score`'s docstring), REUSED and now counted in
    bars, which is what its own words "a handful of bars" always meant.
  * STALE_AFTER_DAYS: crypto 3, otherwise 5 calendar days without a new bar
    — CHOSEN A PRIORI: a 24/7 daily series misses at most one bar to a
    vendor lag; a five-day series adds a weekend and one holiday. Measured
    against the live store on the day of building (addendum of this date),
    never assumed.
  * Lo (2002) for the standard error and the annualisation; the bases of
    the vocabulary are FIX OrdStatus semantics and Rubin (1976) (research
    note `research/R-F16-forward-exposure.md`).

DETERMINISM: pure functions of the rows and dates given; no clock, no
randomness, no I/O.
"""

from __future__ import annotations

import datetime as _dt
import math
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.testing.leg_keys import belongs as _leg_belongs

#: The closed exposure vocabulary — every period carries exactly one.
ACTIVE = "ACTIVE"      #: the engine saw new bars and traded
QUIET = "QUIET"        #: the engine saw new bars; the rule gave no trade
WAITING = "WAITING"    #: no new bar, and none is due yet
STALE = "STALE"        #: no new bar, and one is overdue
BLOCKED = "BLOCKED"    #: a leg could not be priced or fetched
STUCK = "STUCK"        #: an order was dropped, or is outstanding past its life

VOCABULARY = (ACTIVE, QUIET, WAITING, STALE, BLOCKED, STUCK)
#: Only these say anything about whether the RULE trades.
EXPOSED = frozenset({ACTIVE, QUIET})
#: These are the engine's faults; "no trades" under them is not evidence.
FAULTS = frozenset({STALE, BLOCKED, STUCK})

#: When several legs disagree, the worst status names the period.
_SEVERITY = {ACTIVE: 0, QUIET: 1, WAITING: 2, STALE: 3, BLOCKED: 4, STUCK: 5}

SCORE_FLOOR_POINTS = 20
STALE_AFTER_DAYS = {"crypto": 3, "default": 5}
STALE_BASIS = ("STALE after 3 calendar days without a new bar for crypto "
               "(24/7: one missed bar plus a vendor lag), 5 otherwise (a "
               "weekend plus one holiday) — chosen a priori, UNRULED")


class ExposureMisuse(ValueError):
    pass


# ----------------------------------------------------------------- the bars

def _belongs(sid: str, strategy_id: str) -> bool:
    # F16 / CL-1058: the leg grammar's one reader. This read `sid|` only while
    # `asset_access.leg_key` writes `sid::inst`, so a multi-leg strategy's
    # bar path, running score and daily returns found no legs.
    return _leg_belongs(sid, strategy_id)


def leg_bar_points(state_rows: Sequence[Mapping], strategy_id: str
                   ) -> Dict[str, Dict[str, float]]:
    """{leg key: {bar date: equity}} — one value per bar per leg.

    A row's `bar_equity` (every bar the step processed) is used where it is
    present; otherwise its (`last_date`, `equity`). Rows are taken in file
    order, which is time order for an append-only store, so a later
    snapshot of the same bar wins — and every snapshot of one bar carries
    the same equity, because the engine only moves equity on a bar.
    """
    out: Dict[str, Dict[str, float]] = {}
    # F57 / CL-813 (R-F57-1 option (H), PROVISIONAL): a leg re-based onto
    # another scoring series stands on that series' rows alone; an old-series
    # bar on a date the new calendar lacks must not survive into the path.
    from adaptive_apex.testing.series_seam import on_current
    for r in on_current(state_rows):
        sid = str(r.get("strategy_id", ""))
        if not _belongs(sid, strategy_id):
            continue
        pts = out.setdefault(sid, {})
        be = r.get("bar_equity")
        if isinstance(be, list) and be:
            for item in be:
                if (isinstance(item, (list, tuple)) and len(item) == 2
                        and isinstance(item[0], str)
                        and isinstance(item[1], (int, float))
                        and not isinstance(item[1], bool)):
                    pts[item[0]] = float(item[1])
            continue
        d, eq = r.get("last_date"), r.get("equity")
        if (isinstance(d, str) and isinstance(eq, (int, float))
                and not isinstance(eq, bool)):
            pts[d] = float(eq)
    return {k: v for k, v in out.items() if v}


def bar_path(state_rows: Sequence[Mapping], strategy_id: str
             ) -> List[Tuple[str, float]]:
    """The strategy's equity path, one point per bar date.

    Multi-leg: R-CL-26's equal-weight mean of LEG equities, each leg
    collapsed to one value per date FIRST. The path starts on the first
    date every leg has a point; after that a leg without a bar on a date
    carries its last equity forward (it held, it did not vanish)."""
    return combine_legs(leg_bar_points(state_rows, strategy_id))


def combine_legs(legs: Mapping[str, Mapping[str, float]]
                 ) -> List[Tuple[str, float]]:
    """`bar_path`'s combination of {leg: {date: equity}}, extracted unchanged
    (F95 / CL-801) so `paper_rate.restated_bar_path` combines restated legs
    by the one rule rather than a copy of it."""
    if not legs:
        return []
    if len(legs) == 1:
        (pts,) = legs.values()
        return sorted(pts.items())
    start = max(min(p) for p in legs.values())
    dates = sorted({d for p in legs.values() for d in p if d >= start})
    last: Dict[str, float] = {}
    for k, p in legs.items():
        before = [d for d in p if d <= start]
        last[k] = p[max(before)]
    path = []
    for d in dates:
        for k, p in legs.items():
            if d in p:
                last[k] = p[d]
        path.append((d, sum(last.values()) / len(last)))
    return path


def bar_returns(state_rows: Sequence[Mapping], strategy_id: str
                ) -> List[Tuple[str, float]]:
    """(date, simple return) between consecutive bar points."""
    path = bar_path(state_rows, strategy_id)
    return [(d1, e1 / e0 - 1.0) for (_, e0), (d1, e1) in zip(path, path[1:])
            if e0 > 0]


def _days(a: str, b: str) -> int:
    return (_dt.date.fromisoformat(b[:10]) - _dt.date.fromisoformat(a[:10])).days


def score_from_path(path: Sequence[Tuple[str, float]], *, weight: float,
                    floor: int = SCORE_FLOOR_POINTS) -> dict:
    """The paper running score with its evidence attached.

    `{"score": float | None, "n_points", "n_returns", "returns_per_year",
    "se", "reason"}` — `score` is None below the floor, at zero variance,
    or when the path spans no calendar time; `reason` says which.
    Annualisation: q = n_returns / (span_days / 365.25), the series' own
    calendar (Lo 2002, sqrt(q) under IID). se = weight * sqrt(q) *
    sqrt((1 + SR_p^2 / 2) / n) — Lo's IID standard error of the
    per-period Sharpe, scaled exactly as the score is."""
    n_pts = len(path)
    base = {"score": None, "n_points": n_pts, "n_returns": max(n_pts - 1, 0),
            "returns_per_year": None, "se": None, "rho1": None}
    if n_pts < floor:
        return {**base, "reason": (f"{n_pts} bar points < the {floor}-point "
                                   "floor: a score on a handful of bars is "
                                   "noise wearing a number")}
    eq = [e for _, e in path]
    rets = [eq[i] / eq[i - 1] - 1.0 for i in range(1, len(eq)) if eq[i - 1] > 0]
    n = len(rets)
    span = _days(path[0][0], path[-1][0])
    if n < 2 or span <= 0:
        return {**base, "reason": "the bar path spans no calendar time"}
    m = sum(rets) / n
    var = sum((x - m) ** 2 for x in rets) / (n - 1)
    if var <= 0:
        return {**base, "n_returns": n,
                "reason": "zero variance: a flat path measures no risk"}
    q = n / (span / 365.25)
    sr_p = m / math.sqrt(var)
    # Lo (2002): sqrt(q) is exact only under IID; serial correlation can
    # overstate an annual Sharpe "by as much as 65 percent". The lag-1
    # autocorrelation is RECORDED beside the score, not corrected for — at
    # n near the floor it is itself noise, and saying so beats adjusting.
    rho1 = (sum((rets[i] - m) * (rets[i - 1] - m) for i in range(1, n))
            / ((n - 1) * var))
    score = weight * sr_p * math.sqrt(q)
    se = weight * math.sqrt(q) * math.sqrt((1.0 + sr_p * sr_p / 2.0) / n)
    return {"score": score, "n_points": n_pts, "n_returns": n,
            "returns_per_year": q, "se": se, "rho1": rho1,
            "reason": (f"Sharpe over {n} bar returns, annualised by "
                       f"sqrt({q:.1f}) from the series' own calendar "
                       f"(Lo 2002); IID standard error {se:.3f}")}


# ------------------------------------------------------------- the exposure

def stale_after(asset_class: Optional[str]) -> int:
    return STALE_AFTER_DAYS.get(asset_class or "", STALE_AFTER_DAYS["default"])


def classify_leg_step(step: Optional[Mapping], *, as_of: str,
                      asset_class: Optional[str],
                      blocked_reason: Optional[str] = None) -> Tuple[str, str]:
    """One leg's status for one run, from what `step_paper` returned.

    `step` None with a `blocked_reason` is BLOCKED. A dropped (expired)
    pending order is STUCK even if the step also traded — an order the
    engine declined to act on is the fault, and it must not be hidden by a
    trade on a later bar. A step without `bars_this_step` (written before
    2026-10-07) is read as no-new-bar only when it made no trade, and the
    reason says the count was absent."""
    if blocked_reason is not None or step is None:
        return BLOCKED, (blocked_reason or "no step result: the leg did not run")
    if step.get("pending_expired"):
        return STUCK, ("a pending order was DROPPED as stale "
                       f"({step['pending_expired'].get('reason', '')[:120]})")
    if step.get("scale_break"):
        # F320 / CL-1397: the engine HELD a close on another scale (`t1_paper._scale_break`).
        # It is not a quiet leg nor a late bar: the vendor served a print the path cannot
        # book, and the leg waits until it is corrected or a person reads it.
        sb = step["scale_break"]
        return STUCK, (f"a close on {sb.get('date')} at x{sb.get('ratio')} of {sb.get('previous_date')}'s "
                       f"was HELD as a change of scale, not booked (CL-1397)")
    trades = int(step.get("trades_this_step") or 0)
    if trades > 0:
        return ACTIVE, f"{trades} trade(s) on new bars"
    bars = step.get("bars_this_step")
    if isinstance(bars, int) and bars > 0:
        return QUIET, f"{bars} new bar(s) evaluated; the rule gave no trade"
    last = step.get("last_date")
    if not isinstance(last, str):
        return STALE, "no bar has ever reached the engine since admission"
    age = _days(last, as_of)
    limit = stale_after(asset_class)
    counted = "" if isinstance(bars, int) else " (bar count not recorded)"
    if age > limit:
        return STALE, (f"no new bar for {age} days (> {limit}, "
                       f"{asset_class or 'default'}){counted}")
    return WAITING, f"no new bar; the last is {age} day(s) old (<= {limit}){counted}"


def worst(statuses: Sequence[str]) -> str:
    if not statuses:
        raise ExposureMisuse("a period with no legs has no status")
    for s in statuses:
        if s not in _SEVERITY:
            raise ExposureMisuse(f"{s!r} is not in the exposure vocabulary")
    return max(statuses, key=lambda s: _SEVERITY[s])


def period_exposure(legs: Sequence[Tuple[str, str, str]], *, as_of: str) -> dict:
    """The period row's `exposure` block from per-leg (key, status, reason).
    The strategy's status is the WORST leg's: one blocked leg means the
    strategy's "no trades" cannot be read as the rule's."""
    status = worst([s for _, s, _ in legs])
    return {"status": status, "exposed": status in EXPOSED,
            "fault": status in FAULTS, "as_of": as_of,
            "legs": {k: {"status": s, "reason": why} for k, s, why in legs},
            "basis": ("closed vocabulary ACTIVE/QUIET/WAITING/STALE/BLOCKED/"
                      "STUCK; only ACTIVE and QUIET are exposure; the worst "
                      "leg names the period; " + STALE_BASIS)}


def exposure_of(period_row: Mapping) -> Optional[str]:
    """A period row's status, or None for a row written before 2026-10-07
    (UNRECORDED, which a reader must not read as QUIET)."""
    e = period_row.get("exposure")
    if isinstance(e, Mapping) and e.get("status") in _SEVERITY:
        return str(e["status"])
    return None


#: The order a PERIOD's words are read in (`period_word`): seeing a bar outranks
#: every word that did not, then the worst fault, then WAITING.
PERIOD_WORD_ORDER = (ACTIVE, QUIET, STUCK, BLOCKED, STALE, WAITING)


def period_word(words: Sequence[Optional[str]]) -> Optional[str]:
    """The word that names a PERIOD from the words of its cycles (CL-545).

    T1 writes a period row every cycle, and most cycles of a period see no new
    bar, so the LAST word is usually the least informative. A period that saw a
    bar was exposed, whatever the cycles after it read; one that saw none takes
    its worst fault, which a later WAITING must not hide. None when no cycle
    recorded a word (rows before 2026-10-07)."""
    seen = {w for w in words if w is not None}
    return next((w for w in PERIOD_WORD_ORDER if w in seen), None)


def one_per_period(period_rows: Sequence[Mapping]) -> List[Mapping]:
    """The LAST period row per (strategy_id, period_end), in period order.

    T1 writes a period row every cycle, so a window of N "periods" over the
    raw rows is a window of N cycles — about N/46 data days. This is the
    reduction `g3_resolution.step` already applies to its tick.

    [Dated amendment, 2026-11-04, F16 / CL-545.] The last row is right for a
    SCORE and was wrong for the exposure WORD: on that date no strategy's
    reduced record showed one exposed period, though 364 raw rows read ACTIVE
    or QUIET. So the row kept is still the last, every other field untouched,
    and its `exposure` is a COPY whose `status` (with `exposed` and `fault`)
    is `period_word` over the period's cycles, `cycle_words` counting each word
    and `last_status` keeping the word it replaced. Nothing recorded is
    rewritten. "What is the state NOW" stays `latest_exposure`'s question."""
    last: Dict[Tuple[str, str], Mapping] = {}
    words: Dict[Tuple[str, str], List[Optional[str]]] = {}
    for r in period_rows:
        if r.get("shape") != "period":
            continue
        key = (str(r.get("strategy_id")), str(r.get("period_end")))
        last[key] = r
        words.setdefault(key, []).append(exposure_of(r))
    out: List[Mapping] = []
    for k in sorted(last, key=lambda k: (k[1], k[0])):
        word = period_word(words[k])
        r = last[k]
        if word is None:
            out.append(r)
            continue
        counts: Dict[str, int] = {}
        for w in words[k]:
            if w is not None:
                counts[w] = counts.get(w, 0) + 1
        prior = r.get("exposure") if isinstance(r.get("exposure"), Mapping) else {}
        out.append({**r, "exposure": {
            **prior, "status": word, "exposed": word in EXPOSED,
            "fault": word in FAULTS, "cycle_words": counts,
            "last_status": exposure_of(r)}})
    return out


def accrual(statuses: Sequence[Optional[str]]) -> dict:
    """How a strategy's forward record is accruing, over its periods.

    Returns counts per status (UNRECORDED for pre-2026-10-07 rows), the
    number of EXPOSED periods, and `now`: the latest period's status. A
    consumer that would read "no trades yet" as "evidence not yet accrued"
    asks `now` first: under a FAULT nothing is accruing."""
    counts: Dict[str, int] = {}
    for s in statuses:
        key = s if s is not None else "UNRECORDED"
        counts[key] = counts.get(key, 0) + 1
    now = statuses[-1] if statuses else None
    return {"counts": counts,
            "exposed_periods": sum(counts.get(s, 0) for s in EXPOSED),
            "fault_periods": sum(counts.get(s, 0) for s in FAULTS),
            "now": now if now is not None else "UNRECORDED",
            "accruing": (now in EXPOSED or now == WAITING) if now else None}


def latest_exposure(telemetry_rows: Sequence[Mapping], strategy_id: str
                    ) -> Optional[str]:
    """The strategy's most recent recorded exposure status — from its last
    period row or `exposure` row in FILE order (append-only, so time
    order), or None when nothing recorded one (rows before 2026-10-07)."""
    last = None
    for r in telemetry_rows:
        if r.get("strategy_id") != strategy_id:
            continue
        if r.get("shape") in ("period", "exposure"):
            s = exposure_of(r)
            if s is not None:
                last = s
    return last
