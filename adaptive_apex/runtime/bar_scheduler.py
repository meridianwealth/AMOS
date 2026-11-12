"""WHEN each held strategy's bar work is due — the clock of R-CL521-1.

F131 / CL-521, R-CL521-1 (ledger addendum 1063): one scheduler; bar modules
are DUE at each held strategy's bar close on its venue's clock PLUS THE
MEASURED PUBLICATION LAG of its data source, never at a wall-clock hour
(clause (ii)); every tick records its scheduled time, its actual start and
end (clause (v)); and the delay bound is re-derived from the measured drift
plus the venue's accept-to-fill (clause (v)).

This module is the pure core: no wall clock is read, nothing is spawned, no
file is written. A runner passes `now` and records what it returns.

* `bar_closes` — a holder's bar close instants on its venue's clock
  (`intraday_session.SessionClock`): intraday bars on the UTC clock grid of
  their interval, kept only where they close inside a trading session (a
  session venue's last bar of the day closes AT the session close, never
  after it); a daily bar at its trading day's close.
* `due` — for each holder, ONE firing for its NEWEST bar whose close plus the
  source's measured lag has passed and which it has not consumed. Bars missed
  in between COLLAPSE into that firing and are counted (`collapsed`), never
  replayed one by one: a decision taken now on a bar an hour old is a decision
  live would not take.
* A holder whose source lag is UNMEASURED has NO due time; it is returned in
  `waiting` with the reason, and the declared poll stands for it. An
  unmeasured lag is never read as zero.
* A firing is DUE at the bar close plus the source's measured MEDIAN lag and
  is asked again every `RETRY_BACKOFF_S` until the source shows the bar, up to
  its `give_up_at`: the close plus the 95% upper bound on the p90 lag plus
  `RETRY_ATTEMPTS` backoffs; past it the firing records MISSING (`retry_at`).
  The bar is never consumed before the source shows it closed. Amended
  2026-11-10 by the gate's first trial: firing at the upper bound made every
  decision wait as long as the worst bar on a thinly measured source
  (research note section 6).
* `drift_bound` and `derived_bound` — clause (v).

What this module does NOT decide: which SOURCE a holder's bars come from
(ledger addendum 818 leaves the series choice for loops OPEN and Hussain's),
and whether a runner replaces the tester's hourly cycle (the cutover, after
that ruling). Research: `research/R-F131-bar-scheduler.md`. Gate:
`scripts/mc_f131_bar_scheduler.py`.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.intraday_session import (
    BAR_STEP, CONTINUOUS, SESSION, SessionClock)
from adaptive_apex.runtime.execution_delay import quantile_upper_bound
from adaptive_apex.runtime.publication_lag import MEASURED, LagSummary
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

UTC = _dt.timezone.utc
VERSION = "bar-scheduler-1"
DAILY = "1d"

#: The quantile every bound here is on (the delay record's p90).
DRIFT_QUANTILE = 0.90

#: A firing whose bar is not yet shown is asked again this often, at most
#: this many times. R1: chosen a priori. 15 s is a quarter of the coarsest
#: price bar any fill is priced from (one minute); eight attempts cover two
#: minutes past the measured bound, beyond which the bound itself is wrong
#: and the firing records MISSING rather than waiting silently.
RETRY_BACKOFF_S = 15.0
RETRY_ATTEMPTS = 8

#: How far ahead `next_firing` searches before it says there is none.
HORIZON = _dt.timedelta(days=10)

#: The venue's accept-to-fill, the third part of clause (v)'s bound. R1:
#: kraken MEASURED 0.0 s venue-side by the two Kraken probes (ledger addendum
#: 1057's reading); ibkr CHOSEN A PRIORI at 60 s, no IBKR probe has filled —
#: the same figures `fill_convention.DELAY_BOUNDS` carries, kept as one pair
#: here because the scheduler adds them to what IT measures.
ACCEPT_TO_FILL = {
    "kraken": (0.0, "MEASURED 0.0 s venue-side, the two Kraken probes (addendum 1057)"),
    "ibkr": (60.0, "A PRIORI 60 s, no IBKR probe has filled (addendum 1057)"),
}

WAIT_UNMEASURED = "the source's publication lag is UNMEASURED"
WAIT_NO_CLOCK = "the symbol has no venue clock"
WAIT_NO_LAG_ROW = "no publication-lag summary for the source"


class SchedulerMisuse(ValueError):
    """A question the scheduler cannot answer honestly."""


@dataclass(frozen=True)
class Holder:
    strategy_id: str
    symbol: str
    interval: str
    source: str


@dataclass(frozen=True)
class Firing:
    holder: Holder
    bar_close: _dt.datetime
    due_at: _dt.datetime
    collapsed: int = 0
    give_up_at: Optional[_dt.datetime] = None

    def as_dict(self) -> dict:
        return {"give_up_at": None if self.give_up_at is None else self.give_up_at.isoformat(),
                "strategy_id": self.holder.strategy_id,
                "symbol": self.holder.symbol, "interval": self.holder.interval,
                "source": self.holder.source,
                "bar_close": self.bar_close.isoformat(),
                "due_at": self.due_at.isoformat(), "collapsed": self.collapsed}


@dataclass(frozen=True)
class TickRecord:
    """One module's run on one tick: R-CL521-1 (v)."""
    module: str
    strategy_id: str
    scheduled: _dt.datetime
    started: _dt.datetime
    ended: _dt.datetime
    #: the bar the module consumed, and the instant it consumed it (after any
    #: retries); None for a module that consumes no bar
    bar_close: Optional[_dt.datetime] = None
    decided: Optional[_dt.datetime] = None
    attempts: int = 0

    @property
    def drift_s(self) -> float:
        return (self.started - self.scheduled).total_seconds()

    @property
    def close_to_decision_s(self) -> Optional[float]:
        if self.bar_close is None or self.decided is None:
            return None
        return (self.decided - self.bar_close).total_seconds()

    def as_dict(self) -> dict:
        return {"module": self.module, "strategy_id": self.strategy_id,
                "scheduled": self.scheduled.isoformat(),
                "started": self.started.isoformat(),
                "ended": self.ended.isoformat(), "drift_s": self.drift_s,
                "bar_close": None if self.bar_close is None else self.bar_close.isoformat(),
                "decided": None if self.decided is None else self.decided.isoformat(),
                "attempts": self.attempts,
                "close_to_decision_s": self.close_to_decision_s}


@dataclass(frozen=True)
class DerivedBound:
    venue: str
    seconds: Optional[float]
    parts: Dict[str, Optional[float]] = field(default_factory=dict)
    basis: str = ""

    def as_dict(self) -> dict:
        return {"venue": self.venue, "seconds": self.seconds,
                "parts": dict(self.parts), "basis": self.basis}


def _aware(t: _dt.datetime) -> _dt.datetime:
    if not isinstance(t, _dt.datetime) or t.tzinfo is None:
        raise SchedulerMisuse(f"{t!r}: every instant is UTC-aware")
    return t.astimezone(UTC)


_CLOCKS: Dict[str, SessionClock] = {}


def clock_for(symbol: str) -> SessionClock:
    c = _CLOCKS.get(symbol)
    if c is None:
        c = _CLOCKS[symbol] = SessionClock(symbol)
    return c


def bar_closes(symbol: str, interval: str, start: _dt.datetime,
               end: _dt.datetime, clock: Optional[SessionClock] = None
               ) -> List[_dt.datetime]:
    """Every close instant c of `symbol`'s `interval` bars with start < c <= end."""
    start, end = _aware(start), _aware(end)
    clock = clock or clock_for(symbol)
    if clock.kind is None:
        raise SchedulerMisuse(f"{symbol}: {WAIT_NO_CLOCK}")
    out: List[_dt.datetime] = []
    day = start.date() - _dt.timedelta(days=2)
    last = end.date() + _dt.timedelta(days=2)
    if interval == DAILY:
        # F153 / CL-654: a daily bar is due when it may be HELD, the later of
        # the venue clock's close and R-TB-4's session close, by the one owner
        # of that rule (F132's `bar_refresh.daily_close`); spot fx's 17:00 New
        # York close would otherwise fire three hours before 00:00 UTC.
        from adaptive_apex.testing.bar_refresh import daily_close
        while day <= last:
            c = daily_close(symbol, day, clock)
            if c is not None and start < c <= end:
                out.append(c)
            day += _dt.timedelta(days=1)
        return sorted(set(out))
    step = BAR_STEP.get(interval)
    if step is None:
        raise SchedulerMisuse(f"not a scheduled interval: {interval!r}")
    secs = int(step.total_seconds())
    while day <= last:
        b = clock.bounds(day)
        if b is not None:
            o, c = b
            first = int(o.timestamp()) // secs * secs + secs
            t = first
            ce = int(c.timestamp())
            while t < ce:
                inst = _dt.datetime.fromtimestamp(t, UTC)
                if start < inst <= end:
                    out.append(inst)
                t += secs
            if clock.kind == SESSION or ce % secs == 0:
                if start < c <= end:
                    out.append(c)
        day += _dt.timedelta(days=1)
    return sorted(set(out))


def lag_seconds(summary: Optional[LagSummary]) -> Tuple[Optional[float], str]:
    """The lag a due time adds — the source's measured MEDIAN, never above
    its bound — or (None, why). UNMEASURED is never 0."""
    if summary is None:
        return None, WAIT_NO_LAG_ROW
    if summary.state != MEASURED or summary.p90_upper_s is None:
        return None, f"{WAIT_UNMEASURED}: {summary.basis}"
    point = summary.p50_s if summary.p50_s is not None else summary.p90_upper_s
    return float(min(point, summary.p90_upper_s)), summary.basis


def give_up_after_s(summary: LagSummary) -> float:
    """How long after a bar's close the scheduler stops asking for it."""
    return float(summary.p90_upper_s) + RETRY_BACKOFF_S * RETRY_ATTEMPTS


def next_firing(holder: Holder, after: _dt.datetime, lag_s: float,
                clock: Optional[SessionClock] = None) -> Optional[Firing]:
    """The first bar whose close plus `lag_s` is later than `after`."""
    after = _aware(after)
    lag = _dt.timedelta(seconds=float(lag_s))
    lo = after - lag
    span = _dt.timedelta(days=1)
    while True:      # growing windows: a weekend or a holiday needs more than a day
        hi = min(after + span, after + HORIZON)
        for c in bar_closes(holder.symbol, holder.interval, lo, hi, clock):
            if c + lag > after:
                return Firing(holder, c, c + lag)
        if hi >= after + HORIZON:
            return None
        lo, span = hi - lag, span * 3


@dataclass(frozen=True)
class DueReading:
    firings: Tuple[Firing, ...]
    waiting: Tuple[Tuple[str, str], ...]   # (strategy_id, reason)
    next_due_at: Optional[_dt.datetime]


def due(holders: Sequence[Holder], now: _dt.datetime,
        last_bar: Mapping[str, _dt.datetime],
        lags: Mapping[str, Optional[LagSummary]],
        lookback: _dt.timedelta = _dt.timedelta(days=4)) -> DueReading:
    """What is due at `now`: per holder at most ONE firing, for its newest bar
    whose close plus lag is at or before `now` and later than the bar it last
    consumed; the bars skipped in between are counted, never fired. Also the
    earliest future due instant across holders, so a runner sleeps exactly
    until then."""
    now = _aware(now)
    fires: List[Firing] = []
    waiting: List[Tuple[str, str]] = []
    nexts: List[_dt.datetime] = []
    for h in holders:
        lag, why = lag_seconds(lags.get(h.source))
        if lag is None:
            waiting.append((h.strategy_id, why))
            continue
        try:
            clock = clock_for(h.symbol)
            lagd = _dt.timedelta(seconds=lag)
            prev = last_bar.get(h.strategy_id)
            lo = _aware(prev) if prev is not None else now - lookback
            closes = [c for c in bar_closes(h.symbol, h.interval, lo,
                                            now - lagd, clock)]
        except SchedulerMisuse as e:
            waiting.append((h.strategy_id, str(e)))
            continue
        if closes:
            newest = closes[-1]
            gu = newest + _dt.timedelta(seconds=give_up_after_s(lags[h.source]))
            fires.append(Firing(h, newest, newest + lagd,
                                collapsed=len(closes) - 1 if prev is not None else 0,
                                give_up_at=gu))
        nf = next_firing(h, now, lag, clock)
        if nf is not None:
            nexts.append(nf.due_at)
    return DueReading(tuple(fires), tuple(waiting), min(nexts) if nexts else None)


def retry_at(due_at: _dt.datetime, attempt: int,
             give_up_at: Optional[_dt.datetime] = None) -> Optional[_dt.datetime]:
    """When to ask again for a bar the source did not yet show at `due_at`;
    None once past `give_up_at` (default: `RETRY_ATTEMPTS` backoffs past the
    due time) — the firing records MISSING."""
    if attempt < 1:
        raise SchedulerMisuse("attempt counts from 1")
    t = _aware(due_at) + _dt.timedelta(seconds=RETRY_BACKOFF_S * attempt)
    limit = (_aware(give_up_at) if give_up_at is not None else
             _aware(due_at) + _dt.timedelta(seconds=RETRY_BACKOFF_S * RETRY_ATTEMPTS))
    return None if t > limit else t


def drift_bound(ticks: Iterable[TickRecord], module: Optional[str] = None
                ) -> Tuple[Optional[float], int]:
    """The 95% upper bound on the p90 of started - scheduled, and n; None when
    too few ticks for a bound (never zero)."""
    xs = [max(0.0, t.drift_s) for t in ticks if module is None or t.module == module]
    if not xs:
        return None, 0
    up = quantile_upper_bound(xs, DRIFT_QUANTILE)
    return (None if up is None else float(up)), len(xs)


def decision_delay_bound(ticks: Iterable[TickRecord], venue_of=None,
                         venue: Optional[str] = None) -> Tuple[Optional[float], int]:
    """The 95% upper bound on the p90 of the MEASURED close-to-decision delay
    (`decided - bar_close`, retries included), and n; None when too few.

    Amended before the gate's first run (research note section 6): a sum of
    per-part p90 bounds (lag + drift) does NOT bound the p90 of the realised
    delay, because the bars that publish after their due time are retried and
    sit in exactly that tail. So the bound reads the delay itself."""
    xs = []
    for t in ticks:
        d = t.close_to_decision_s
        if d is None:
            continue
        if venue is not None and venue_of is not None and venue_of(t) != venue:
            continue
        xs.append(max(0.0, d))
    if not xs:
        return None, 0
    up = quantile_upper_bound(xs, DRIFT_QUANTILE)
    return (None if up is None else float(up)), len(xs)


def derived_bound(venue: str, close_to_decision_upper_s: Optional[float],
                  accept: Optional[Tuple[float, str]] = None,
                  n: Optional[int] = None) -> DerivedBound:
    """R-CL521-1 (v): the measured close-to-decision delay (which carries the
    source's publication lag and the tick's drift, each as they happened)
    plus the venue's accept-to-fill. Any part missing reads seconds None with
    the part named, and the declared `fill_convention.DELAY_BOUNDS` stand."""
    acc = accept if accept is not None else ACCEPT_TO_FILL.get(venue)
    parts = {"close_to_decision_s": close_to_decision_upper_s,
             "accept_to_fill_s": None if acc is None else float(acc[0])}
    missing = [k for k, v in parts.items() if v is None]
    if missing:
        return DerivedBound(venue, None, parts,
                            f"not derivable, unmeasured: {', '.join(missing)}")
    total = sum(float(v) for v in parts.values())
    return DerivedBound(venue, total, parts,
                        f"R-CL521-1 (v): close-to-decision {close_to_decision_upper_s:.1f} s "
                        f"(95% upper bound on the p90 of {n if n is not None else '?'} "
                        f"scheduled decisions, lag, drift and retries included) + "
                        f"accept-to-fill {acc[0]:.0f} s ({acc[1]})")


# -- the tick store and the bound it derives (F153 / CL-629, R-CL629-1 (iii)) --

#: Where the live bar loop appends one `TickRecord` row per module run, each
#: row carrying the `venue` whose broker bars it read. Under the live tree's
#: `data/loop_state/`, which the store-liveness census walks.
TICK_STORE = ("data", "loop_state", "bar_ticks.jsonl")

_BOUND_CACHE: Dict[Tuple[str, str], Tuple[float, DerivedBound]] = {}


def tick_from_row(row: Mapping) -> TickRecord:
    def t(k):
        v = row.get(k)
        return None if v is None else _aware(_dt.datetime.fromisoformat(str(v)))
    return TickRecord(module=str(row["module"]), strategy_id=str(row["strategy_id"]),
                      scheduled=t("scheduled"), started=t("started"), ended=t("ended"),
                      bar_close=t("bar_close"), decided=t("decided"),
                      attempts=int(row.get("attempts") or 0))


def read_ticks(path, venue: Optional[str] = None) -> List[TickRecord]:
    """The tick rows of one store, optionally for one venue; a malformed row
    is skipped and never read as a fast decision."""
    from pathlib import Path
    import json
    p = Path(path)
    if not p.exists():
        return []
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out = []
    for line in _jsonl_rows.lines(read_shared_text(p).splitlines()):
        try:
            row = json.loads(line)
            if venue is not None and row.get("venue") != venue:
                continue
            out.append(tick_from_row(row))
        except (ValueError, KeyError, TypeError, SchedulerMisuse):
            continue
    return out


def scheduler_bound(venue: str, root=None) -> DerivedBound:
    """R-CL521-1 (v) and R-CL629-1 (iii): the delay bound DERIVED from the live
    bar loop's own measured close-to-decision delays for `venue` plus its
    accept-to-fill. seconds None (with the missing part named) while the store
    is absent or holds fewer decisions than the bound needs; the declared bound
    stands until then. Cached on the store's mtime."""
    from pathlib import Path
    from adaptive_apex.governance.live_root import live_root
    p = Path(live_root(root)).joinpath(*TICK_STORE)
    try:
        mt = p.stat().st_mtime
    except OSError:
        return derived_bound(venue, None, n=0)
    key = (str(p), venue)
    hit = _BOUND_CACHE.get(key)
    if hit is not None and hit[0] == mt:
        return hit[1]
    ticks = read_ticks(p, venue)
    up, n = decision_delay_bound(ticks)
    b = derived_bound(venue, up, n=n)
    if b.seconds is not None:
        # F153 / CL-520 (RULED, note under addendum 1148): the drift re-check
        # compares two bounds on |ln b_new - ln b_old| > 1.96 sqrt(s_old^2 +
        # s_new^2); s, the bootstrap sd of ln(bound) at this n, rides on the
        # basis so every row priced on this bound carries it.
        sd = ln_bound_sd([t.close_to_decision_s for t in ticks
                          if t.close_to_decision_s is not None])
        b = DerivedBound(b.venue, b.seconds, b.parts,
                         b.basis + (f"; n {n}; ln-sd {sd:.4f}" if sd is not None else f"; n {n}"))
    _BOUND_CACHE[key] = (mt, b)
    return b


#: Bootstrap of the bound's own sampling spread. R1: 200 resamples and a
#: fixed seed, chosen a priori (the determinism rule: the same store gives the
#: same figure); the same resampling `scripts/mc_cl520_rejudge_policy.py` P1
#: was pre-registered on.
LN_SD_RESAMPLES = 200
LN_SD_SEED = 520


def ln_bound_sd(delays: Sequence[float]) -> Optional[float]:
    """The bootstrap standard deviation of ln(the p90 upper bound), or None."""
    import math
    import random
    xs = [max(0.0, float(d)) for d in delays]
    if quantile_upper_bound(xs, DRIFT_QUANTILE) is None:
        return None
    rng = random.Random(LN_SD_SEED)
    logs = []
    for _ in range(LN_SD_RESAMPLES):
        r = [xs[rng.randrange(len(xs))] for _ in xs]
        up = quantile_upper_bound(r, DRIFT_QUANTILE)
        if up is not None and up > 0:
            logs.append(math.log(up))
    if len(logs) < 2:
        return None
    m = sum(logs) / len(logs)
    return (sum((v - m) ** 2 for v in logs) / (len(logs) - 1)) ** 0.5
