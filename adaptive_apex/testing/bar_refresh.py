"""Has a bar CLOSED that the tester's cache does not hold — and if so, ask for it.

F132 / CL-557 (2026-11-11). THE GAP, NAMED BEFORE BUILDING (R3)
================================================================
**What is missing:** a refresher the tester owns. `market_data.get_daily`
and `get_bars` return the cached file whenever it exists and `refresh` is
False, and the forward stage calls them without `refresh`
(`scripts/t1_paper_run.py`, `testing/asset_access.resolve_access`; T2's
`_decision_bar` and the T0 replay read the same files). A closed bar reached
the tester only when ANOTHER loop rewrote that file — the creation loop's
`prepare_instrument`, which refreshes a series when its own sweep happens to
visit the instrument and the cached last bar is older than the wall-clock
day.

**What the system did in its absence** (measured 2026-11-11 over 674 tester
cycles since 2026-10-15, cycle starts from the PR crew's stamps and each
leg's cache history from its vintage ledger; research note section 3): T1
stepped a leg WITHOUT a bar the vendor states it had already published in
16.9% of equity, 17.6% of crypto and 27.8% of fx leg-cycles, a median 2.8 to
5.7 hours and a p90 8.1 to 12.4 hours past the vendor's stated window. The
same day at 13:28 UTC the vendor served the 2026-11-11 bar of 005930.KO,
009150.KO and 1308.HK, five to seven hours after their sessions closed, and
the cache did not hold it.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
* It asks per LEG, on the leg's own venue clock, and only when a bar has
  CLOSED since the newest bar the cache holds — never on a wall-clock hour.
  The trading days are the venue clock's (`intraday_session.SessionClock`);
  a DAILY bar's close is the LATER of that clock's close and the close R-TB-4
  holds it by (`bar_completeness.session_close_utc`), both read and not
  copied. The two disagree for spot FX: the clock ends the day at 17:00 New
  York, R-TB-4 closes the daily bar at 00:00 UTC (the venue calendar's
  `daily_bar_close`, provisional R-F14-1). Timed by the clock alone, the
  refresher asked up to three times for a bar nothing would hold yet — the
  gate's second run found it. An intraday bar's closes are
  `bar_scheduler.bar_closes`.
* "Holds" means the TRUSTED prefix (`trusted_series.trusted_reading`, R-TB-4):
  a 24/7 row written while its day was still forming is not a held bar, so
  the forming day's close re-asks for it instead of reading it as present.
* Every ask goes through the ONE vendor memory the creation loop uses
  (`fetch_memory.shared`, the same `refusal_key`), so a parked refusal, a
  throttled or spent vendor, or an open breaker is honoured here too, and a
  failure here is remembered there.
* Every ask is one row of `data/tester/bar_refresh.jsonl`: the bar sought,
  what the cache held before and after, the outcome, and the closes the
  vendor returned. Those rows are publication-lag SIGHTINGS
  (`publication_lag.Sighting`), so the lag the bar scheduler waits on
  (R-CL521-1 (ii); fault CL-629) is measured for the tester's own sources as
  a by-product (`lag_summaries`). Shadow: nothing here reads it to decide.

THE POLICY, EACH CHOICE WITH ITS BASIS (R1)
============================================
* No publication lag is assumed. The ask starts at the bar's close and
  repeats once per tester cycle until the bar is held: the tester's cycle is
  the declared poll, which is `bar_scheduler`'s own rule for a source whose
  lag is UNMEASURED ("the declared poll stands"). Chosen a priori: every
  measured lag here is unmeasured today, and a lag assumed to delay the first
  ask would be a new number in the path a decision reads.
* At most one ask per (symbol, interval) per cycle, however many strategies
  hold the leg. A bar the vendor never publishes (a holiday the venue clock
  does not know, a halted name) costs one ask per cycle until the next bar
  arrives — a bounded cost, measured in the gate (`scripts/mc_cl557_tester_
  bar_refresh.py`), never a silent stop.
* A leg whose venue has NO clock (the estate does not guess a venue's hours:
  `intraday_session.SessionClock`, addendum 768's fallback) takes the
  creation loop's own rule instead — asked when the cache's newest ROW is
  dated before the UTC day (`loop_background.prepare_instrument`:
  `cached[-1][0][:10] < today`) — and every row says so (`basis: day_rule`).
  The newest row and not the trusted prefix, because R-TB-4 withholds the
  final bar of every such venue whatever its age (basis UNDETERMINED,
  addendum 768's fallback): read on the trusted prefix the rule would ask
  every cycle forever, which the gate's first run measured. It asks a few cycles early on such a
  venue (its close is unknown here); the gate measures that cost. An
  interval the calendar does not schedule is NAMED (`NO_CLOCK`) and never
  asked here; the creation loop's refresh still reaches it.

DETERMINISM
===========
No clock is read here. `now` is the tester cycle's ORCHESTRATION instant —
when to ask the vendor — passed in by `scripts/loop_tester.py`, never a
decision input: every step still consumes the bars its record declares, dated
by the data. Research: `research/R-CL557-tester-bar-refresh.md`.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

VERSION = "tester-bar-refresh-1"
RECORD = os.path.join("data", "tester", "bar_refresh.jsonl")

#: reading states
HELD = "HELD"            # nothing has closed since the newest held bar
DUE = "DUE"              # a bar has closed that the cache does not hold
NO_CLOCK = "NO_CLOCK"    # no venue clock, or an unscheduled interval
EMPTY = "EMPTY"          # the cache read returned no bars at all

#: ask outcomes
GOT = "GOT"                          # the newest held bar moved forward
NOT_YET = "NOT_YET"                  # asked; the vendor did not show it yet
DEFERRED = "DEFERRED"                # the vendor memory said not to ask now
FAILED = "FAILED"                    # the ask raised; remembered in the memory

UTC = _dt.timezone.utc


@dataclass(frozen=True)
class Target:
    """One cache file the forward stage reads: the spec it is read with."""
    symbol: str
    interval: str
    spec: Tuple[Tuple[str, str], ...]

    def spec_dict(self) -> dict:
        return dict(self.spec)


@dataclass(frozen=True)
class Reading:
    target: Target
    state: str
    held_close: Optional[_dt.datetime]     # close of the newest HELD bar
    held_label: Optional[str]
    due_close: Optional[_dt.datetime]      # newest bar close since then, at or before now
    record_state: Optional[str]            # the R-TB-4 reading's state
    why: str = ""
    basis: str = "venue_clock"             # or "day_rule": no venue clock


def _aware(t: _dt.datetime) -> _dt.datetime:
    if not isinstance(t, _dt.datetime) or t.tzinfo is None:
        raise ValueError(f"{t!r}: every instant is UTC-aware")
    return t.astimezone(UTC)


# ---------------------------------------------------------------- the legs

def targets(rows: Iterable[Mapping]) -> List[Target]:
    """Every (symbol, interval) the forward stage reads for `rows` (tester
    registry rows), deduplicated, read with the spec T1 reads it with:
    a daily leg with a series declaration through `series_spec`, the source
    eodhd added (`t1_paper_run`'s daily branch); every other leg as
    `asset_access.resolve_access` asks for it. The file is keyed by symbol
    and interval only, so one ask serves every strategy on the leg.

    F57 / CL-1250: a daily leg T1 SCORES on another series
    (`t0_parity.scoring_spec`: ISUS -> ISUS.LSE since CL-813) is read on that
    series too, with the spec T1 hands `get_daily`. Before this the refresh
    kept only the research series current, and T1's own file, fetched once
    when absent and cache-first ever after, froze at its first fetch."""
    from adaptive_apex.testing.asset_access import legs_of
    from adaptive_apex.testing.t0_parity import scoring_spec, series_spec
    out: Dict[Tuple[str, str], Target] = {}

    def _add(s: dict, inst: str, interval: str) -> None:
        key = (str(s.get("symbol") or inst), interval)
        if key not in out:
            out[key] = Target(key[0], interval,
                              tuple(sorted((k, str(v)) for k, v in s.items())))

    for row in rows:
        interval = row.get("interval") or "1d"
        try:
            legs = legs_of(row)
        except Exception:                                   # noqa: BLE001
            continue
        for inst in legs:
            spec = series_spec(inst) if interval == "1d" else None
            if spec:
                s = dict(spec, source="eodhd")
            else:
                s = {"symbol": inst, "source": "eodhd"}
            _add(s, inst, interval)
            if interval == "1d":
                scored, tag = scoring_spec(inst)
                if tag and scored:
                    _add(dict(scored, source="eodhd"), inst, interval)
    return [out[k] for k in sorted(out)]


# ------------------------------------------------------------- the reading

def daily_close(symbol: str, day: _dt.date, clock) -> Optional[_dt.datetime]:
    """When the daily bar of trading day `day` may be HELD: the later of the
    venue clock's close and R-TB-4's (`bar_completeness.session_close_utc`
    for the symbol's registered venue). None when `day` is no trading day."""
    b = clock.bounds(day)
    if b is None:
        return None
    try:
        from adaptive_apex.data_vendors.bar_completeness import (
            session_close_utc, venue_for)
        v = venue_for(symbol)
        c = session_close_utc(v, day) if v else None
    except Exception:                                       # noqa: BLE001
        c = None
    return max(b[1], c) if c is not None else b[1]


def _close_of(symbol: str, interval: str, label: str, clock) -> Optional[_dt.datetime]:
    if interval == "1d":
        return daily_close(symbol, _dt.date.fromisoformat(str(label)[:10]), clock)
    from adaptive_apex.research.intraday_session import close_instant
    return close_instant(symbol, interval, str(label), clock)


def held_bars(series: Sequence, symbol: str, interval: str, now: _dt.datetime,
              cache_dir=None) -> Tuple[list, Optional[str]]:
    """The bars the cache HOLDS as closed: R-TB-4's trusted prefix where the
    record answers; otherwise every row, its state returned so the caller
    names it (the row whose close is still ahead is dropped below either
    way)."""
    from adaptive_apex.series.trusted_series import trusted_reading
    try:
        r = trusted_reading(list(series), symbol, interval, cache_dir=cache_dir)
    except Exception as exc:                                # noqa: BLE001
        return list(series), f"UNREAD: {type(exc).__name__}"
    return (list(r.kept) if r.state == "OK" else list(series)), r.state


def reading(target: Target, series: Sequence, now: _dt.datetime, *,
            cache_dir=None, clock=None) -> Reading:
    """Is a bar of `target` closed at `now` that `series` (the cache, as the
    data door returned it) does not hold?"""
    now = _aware(now)
    from adaptive_apex.runtime import bar_scheduler as bs
    clock = clock or bs.clock_for(target.symbol)
    bars, rstate = held_bars(series, target.symbol, target.interval, now, cache_dir)
    if clock.kind is None:
        # the creation loop's rule (`prepare_instrument`): no hours guessed
        if not series:
            return Reading(target, EMPTY, None, None, None, rstate,
                           "the cache returned no bars", "day_rule")
        label = str(list(series)[-1][0])
        if label[:10] < now.date().isoformat():
            return Reading(target, DUE, None, label, None, rstate,
                           f"no venue clock: newest row {label[:10]} is before "
                           f"the UTC day", "day_rule")
        return Reading(target, HELD, None, label, None, rstate, "", "day_rule")
    held_c, held_l = None, None
    for label, *_ in reversed(bars):
        try:
            c = _close_of(target.symbol, target.interval, label, clock)
        except Exception:                                   # noqa: BLE001
            c = None
        if c is not None and c <= now:
            held_c, held_l = c, str(label)
            break
    if held_c is None:
        return Reading(target, EMPTY, None, None, None, rstate,
                       "no closed bar held" if bars else "the cache returned no bars")
    try:
        if target.interval == "1d":
            closes, day = [], _dt.date.fromisoformat(held_l[:10]) + _dt.timedelta(days=1)
            while day <= now.date() + _dt.timedelta(days=1):
                c = daily_close(target.symbol, day, clock)
                if c is not None and held_c < c <= now:
                    closes.append(c)
                day += _dt.timedelta(days=1)
        else:
            closes = bs.bar_closes(target.symbol, target.interval, held_c, now, clock)
    except bs.SchedulerMisuse as exc:
        return Reading(target, NO_CLOCK, held_c, held_l, None, rstate, str(exc))
    if closes:
        return Reading(target, DUE, held_c, held_l, closes[-1], rstate,
                       f"{len(closes)} bar(s) closed since {held_l}")
    return Reading(target, HELD, held_c, held_l, None, rstate, "")


# ---------------------------------------------------------------- the runner

def _registry_rows(root: str) -> List[dict]:
    path = os.path.join(root, "data", "tester", "registry.jsonl")
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        continue
    try:
        from adaptive_apex.testing.forward_holds import voided
        void = voided(root)
        rows = [r for r in rows if r.get("strategy_id") not in void]
    except Exception:                                       # noqa: BLE001
        pass
    return rows


def _iso(t: Optional[_dt.datetime]) -> Optional[str]:
    return t.astimezone(UTC).isoformat() if t is not None else None


def _refusal(exc, symbol, interval):
    try:
        from adaptive_apex.data_vendors.market_data import vendor_for
        from adaptive_apex.data_vendors.refusal import refusal_from_exception
        return refusal_from_exception(exc, vendor=vendor_for(symbol, interval),
                                      symbol=symbol, interval=interval).as_row()
    except Exception:                                       # noqa: BLE001
        return None


def refresh_due(root: str, now: _dt.datetime, *,
                rows: Optional[Sequence[Mapping]] = None,
                fetch: Optional[Callable] = None,
                memory=None,
                record: bool = True,
                cache_dir=None) -> dict:
    """One tester cycle's refresh: for every leg whose newest closed bar is
    not held, ask the vendor once, through the vendor memory. Never raises;
    the summary rides on the cycle's progress row."""
    now = _aware(now)
    on = now.date().isoformat()
    if fetch is None:
        from adaptive_apex.data_vendors.market_data import get_bars as fetch
    if memory is None:
        from adaptive_apex.data_vendors import fetch_memory as _fm
        memory = _fm.shared(root)
    from adaptive_apex.data_vendors.routing import refusal_key, vendor_for_symbol
    rows = _registry_rows(root) if rows is None else rows
    summary = {"version": VERSION, "at": now.isoformat(), "legs": 0,
               HELD: 0, DUE: 0, NO_CLOCK: 0, EMPTY: 0,
               GOT: 0, NOT_YET: 0, DEFERRED: 0, FAILED: 0, "named": []}
    out_rows: List[dict] = []
    for t in targets(rows):
        summary["legs"] += 1
        spec = t.spec_dict()
        try:
            series = fetch(spec, interval=t.interval, fetched_on=on)
        except Exception as exc:                            # noqa: BLE001
            series = []
            summary["named"].append(f"{t.symbol}@{t.interval}: read "
                                    f"{type(exc).__name__}: {str(exc)[:80]}")
        r = reading(t, series, now, cache_dir=cache_dir)
        summary[r.state] += 1
        if r.state == NO_CLOCK:
            summary["named"].append(f"{t.symbol}@{t.interval}: {r.why}")
        if r.state != DUE:
            continue
        try:
            vendor = vendor_for_symbol(t.symbol, t.interval)
        except Exception:                                   # noqa: BLE001
            vendor = "unrouted"
        key = refusal_key(t.symbol, t.interval, vendor)
        row = {"version": VERSION, "at": now.isoformat(), "symbol": t.symbol,
               "interval": t.interval, "vendor": vendor, "key": key,
               "due_close": _iso(r.due_close), "held_before": r.held_label,
               "held_close_before": _iso(r.held_close), "basis": r.basis,
               "record_state_before": r.record_state}
        dec = memory.decide(key, vendor=vendor, now=now)
        if not dec.ask:
            row.update(outcome=DEFERRED, why=str(getattr(dec, "reason", ""))[:200])
            summary[DEFERRED] += 1
            out_rows.append(row)
            continue
        try:
            fresh = fetch(spec, interval=t.interval, fetched_on=on,
                          refresh=True, observed_at=now.isoformat())
            memory.record_success(key, vendor=vendor, now=now)
        except Exception as exc:                            # noqa: BLE001
            memory.record_failure(key, vendor=vendor, now=now,
                                  refusal=_refusal(exc, t.symbol, t.interval),
                                  exc_type=type(exc).__name__, detail=str(exc)[:160])
            row.update(outcome=FAILED, why=f"{type(exc).__name__}: {str(exc)[:160]}")
            summary[FAILED] += 1
            out_rows.append(row)
            continue
        after = reading(t, fresh, now, cache_dir=cache_dir)
        moved = (after.held_label is not None
                 and (r.held_label is None or after.held_label > r.held_label))
        outcome = GOT if moved else NOT_YET
        summary[outcome] += 1
        bars, _ = held_bars(fresh, t.symbol, t.interval, now, cache_dir)
        closes = []
        from adaptive_apex.runtime import bar_scheduler as bs
        clock = bs.clock_for(t.symbol)
        for label, *_ in (bars[-5:] if clock.kind is not None else []):
            try:
                c = _close_of(t.symbol, t.interval, label, clock)
            except Exception:                               # noqa: BLE001
                c = None
            if c is not None and c <= now:
                closes.append(_iso(c))
        row.update(outcome=outcome, held_after=after.held_label,
                   held_close_after=_iso(after.held_close),
                   record_state_after=after.record_state, closes=closes)
        out_rows.append(row)
    if record and out_rows:
        path = os.path.join(root, RECORD)
        try:
            from adaptive_apex.governance.locked_append import append_line
            os.makedirs(os.path.dirname(path), exist_ok=True)
            for row in out_rows:
                append_line(path, json.dumps(row, ensure_ascii=False))
        except Exception as exc:                            # noqa: BLE001
            summary["record_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
    summary["named"] = summary["named"][:20]
    return summary


# ------------------------------------------------- the by-product, shadow

def sightings(record_rows: Iterable[Mapping]):
    """Each answered ask as a `publication_lag.Sighting` (source: the vendor
    and interval), so the vendor's lag is MEASURED from what the refresher
    already does. The closes are those the vendor returned as held and
    closed at the ask; a deferred or failed ask is not a sighting."""
    from adaptive_apex.runtime.publication_lag import Sighting
    out = []
    for r in record_rows:
        if r.get("outcome") not in (GOT, NOT_YET):
            continue
        try:
            at = _dt.datetime.fromisoformat(r["at"]).astimezone(UTC)
            closes = tuple(_dt.datetime.fromisoformat(c).astimezone(UTC)
                           for c in (r.get("closes") or []))
        except Exception:                                   # noqa: BLE001
            continue
        out.append(Sighting(f"{r.get('vendor')}:{r.get('interval')}",
                            str(r.get("symbol")), str(r.get("interval")), at, closes))
    return out


def lag_summaries(root: str) -> dict:
    """The publication lag per source, from the refresher's own record
    (`publication_lag.summarise`). UNMEASURED with its count until enough
    sightings exist — never a zero."""
    from adaptive_apex.runtime.publication_lag import summarise
    path = os.path.join(root, RECORD)
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    return {k: v.as_dict() for k, v in summarise(sightings(rows)).items()}
