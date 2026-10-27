"""What happened to each paper decision CARRIED across a call boundary — CL-412 (F106).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `G14 CP-PENDING-EXPIRY` (addendum
439, `t1_paper._carried_is_stale`) drops a decision carried into a call unless
the first bar processed is the IMMEDIATELY NEXT bar of the SERIES. The only
live-store check on it was a tripwire,
`tests/test_pending_expiry.py`, that asserted no pending decision had ever
sat before a gap of more than a day between successive STATE rows. On
2026-10-26 it fired on S-BG-7669 (`exit` decided after 2026-10-14, next row
2026-10-19) and stayed red, because the ledger is append-only. Its docstring
read a failure as "the guard above is what stopped it". Both readings were
wrong, measured 2026-10-27 against the cached series:

  * the gap was between tester CYCLES, not between BARS — the next row
    processed 2026-10-15, 10-16, 10-18 and 10-19, and 10-15 is the bar after
    10-14 in `CHFSGD_FOREX_daily.csv`, so the decision was fresh;
  * the guard did NOT fire (no `pending_expired`), and was right not to: the
    exit filled once, on 10-15.

So the tripwire alarmed on a correct event and named the wrong cause. A
calendar gap between state rows is the guard's own documented non-cause:
"a day-based rule would wrongly admit an 8-hour strategy resuming a day
later ... and would wrongly reject a daily strategy resuming after a
weekend".

**WHAT THIS DOES.** `carry_events` reads the state ledger into one event per
decision carried across a call (a row with `pending`, and the next row that
ADVANCED `last_date`). `judge` gives each event exactly one verdict, against
the series dates the engine would have seen:

  FRESH_CONSUMED   the first bar processed is the series' next bar after the
                   decision, and the guard let it through — correct
  EXPIRED_STALE    the decision bar is absent from the series, or the bar
                   processed first is not its successor, and the guard
                   dropped it — correct
  MISSED_STALE     stale by that rule, and NOT dropped — a guard defect
  WRONG_EXPIRY     fresh by that rule, and dropped — a guard defect
  VANISHED         not dropped, actionable, and no trade booked in the
                   resuming call — the decision disappeared
  UNVERIFIABLE     the series could not be read, or the first bar processed
                   is not recorded and cannot be inferred — said, never
                   passed

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It reads the guard's
DECISION against the guard's own rule on the real series, so a carry across
a long cycle gap is graded rather than alarmed on, and both directions of
error are visible (a missed stale order and a wrongly dropped fresh one).
The old tripwire could see neither. It is store-only and network-free: the
series is passed in by the caller, which reads the vendor cache read-only.

**LIMITS, STATED.** It cannot see the WINDOW the engine was handed, because
the store does not record it. The guard also drops an order when the window
lacks the decision bar even though the bar it would fill on is the true
successor (sound, not complete). With that half of the guard broken, the
order fills at the correct bar and this reader reads FRESH_CONSUMED: right in
substance, and invisible to any store-only reader. MEASURED by the gate's
I8: 17 to 33 healthy expiries of that shape per seed of 300 worlds, against
142 to 179 expiries in all (`scripts/mc_cl412_carried_decisions.py`,
Amendment 1). It applies the
guard's own adjacency rule, so it inherits
the guard's stated blind spot: a series that is ITSELF missing a bar makes
two dates look adjacent (`t1_paper.step_paper`'s comment; HC-DQ-3 owns
calendar completeness). The series it is given is the cache as it is NOW,
not the window the engine was handed at the time, so a vendor restatement
that added or removed a date between the two can move a verdict. Rows
written before `bar_equity` existed record no first bar, and the first bar
is then inferred only when the resuming row advanced exactly one series bar.
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

FRESH_CONSUMED = "FRESH_CONSUMED"
EXPIRED_STALE = "EXPIRED_STALE"
MISSED_STALE = "MISSED_STALE"
WRONG_EXPIRY = "WRONG_EXPIRY"
VANISHED = "VANISHED"
UNVERIFIABLE = "UNVERIFIABLE"
VERDICTS = (FRESH_CONSUMED, EXPIRED_STALE, MISSED_STALE, WRONG_EXPIRY,
            VANISHED, UNVERIFIABLE)
#: The verdicts that are a defect of the engine, never of the store.
VIOLATIONS = (MISSED_STALE, WRONG_EXPIRY, VANISHED)


@dataclass(frozen=True)
class CarryEvent:
    strategy_id: str
    decided_after: str               # the decision row's last_date
    pending: object                  # "enter" / "exit", or a float target
    held_before: bool
    resumed_first: Optional[str]     # first bar the resuming call processed, if recorded
    resumed_last: str                # the resuming row's last_date
    resumed_bars: Optional[int]      # bars_this_step, if recorded
    trades: Optional[int]            # trades_this_step, if recorded
    expired: Optional[dict]          # the resuming row's pending_expired

    @property
    def cycle_gap_days(self) -> Optional[int]:
        """Calendar days between the two STATE rows — a fact about the
        tester's cadence, never the guard's criterion."""
        try:
            return (_dt.date.fromisoformat(self.resumed_last[:10])
                    - _dt.date.fromisoformat(self.decided_after[:10])).days
        except (TypeError, ValueError):
            return None


def carry_events(rows: Iterable[Mapping]) -> List[CarryEvent]:
    """One event per decision carried across a call, in ledger order.

    Rows that repeat a strategy's `last_date` are calls that processed no new
    bar; they carry the decision unchanged and are not boundaries. A repeat
    that records an expiry replaces the row it repeats, so an expiry is never
    lost to the de-duplication."""
    adv: Dict[str, List[Mapping]] = {}
    for r in rows:
        sid = r.get("strategy_id")
        if sid is None:
            continue
        seq = adv.setdefault(sid, [])
        if seq and r.get("last_date") == seq[-1].get("last_date"):
            if r.get("pending_expired") and not seq[-1].get("pending_expired"):
                seq[-1] = r
            continue
        seq.append(r)
    out: List[CarryEvent] = []
    for sid, seq in adv.items():
        for a, b in zip(seq, seq[1:]):
            if a.get("pending") is None or not a.get("last_date") or not b.get("last_date"):
                continue
            be = b.get("bar_equity")
            out.append(CarryEvent(
                strategy_id=sid, decided_after=a["last_date"],
                pending=a["pending"], held_before=bool(a.get("held")),
                resumed_first=(be[0][0] if be else None),
                resumed_last=b["last_date"],
                resumed_bars=b.get("bars_this_step"),
                trades=b.get("trades_this_step"),
                expired=b.get("pending_expired")))
    return out


def _actionable(e: CarryEvent) -> bool:
    """Would the decision move the position if executed? A 0/1 decision
    `enter` while flat or `exit` while held; a float target always may."""
    p = e.pending
    if p == "enter":
        return not e.held_before
    if p == "exit":
        return e.held_before
    return isinstance(p, (int, float))


def first_bar(e: CarryEvent, series_dates: Sequence[str]) -> Optional[str]:
    """The first bar the resuming call processed: recorded, else inferred
    only when the resuming row's last date is the series' next bar after the
    decision (then it processed exactly that one bar)."""
    if e.resumed_first:
        return e.resumed_first
    try:
        i = list(series_dates).index(e.decided_after)
    except ValueError:
        return None
    nxt = series_dates[i + 1] if i + 1 < len(series_dates) else None
    return e.resumed_last if nxt == e.resumed_last else None


def judge(e: CarryEvent, series_dates: Optional[Sequence[str]]) -> str:
    """Exactly one of VERDICTS for one carried decision."""
    if e.expired and e.expired.get("last_in_series") is False:
        # the WINDOW the engine was handed lacked the decision bar, which the
        # guard records at the time; the cache read now may hold it, so the
        # record is the witness here, not the cache
        return EXPIRED_STALE
    if not series_dates:
        return UNVERIFIABLE
    dates = list(series_dates)
    first = first_bar(e, dates)
    if e.decided_after not in dates:
        stale = True                 # the guard's first condition: adjacency cannot be established
    elif first is None:
        return UNVERIFIABLE
    else:
        i = dates.index(e.decided_after)
        stale = not (i + 1 < len(dates) and dates[i + 1] == first)
    if e.expired:
        return EXPIRED_STALE if stale else WRONG_EXPIRY
    if stale:
        return MISSED_STALE
    if _actionable(e) and e.trades is not None and e.trades < 1:
        return VANISHED
    return FRESH_CONSUMED


def leg_instruments(registry_rows: Iterable[Mapping]) -> Dict[str, tuple]:
    """{state key: (instrument, interval)}, keyed exactly as the runner keys
    state (`asset_access.leg_key`)."""
    from adaptive_apex.testing.asset_access import leg_key, legs_of
    out: Dict[str, tuple] = {}
    for s in registry_rows:
        legs = legs_of(s)
        for inst in legs:
            out[leg_key(s["strategy_id"], inst, legs)] = (inst, s.get("interval") or "1d")
    return out


def cached_series_dates(instrument: str, interval: str) -> Optional[List[str]]:
    """The dates of the DAILY series the runner reads for `instrument`, from
    the vendor cache, READ-ONLY and with shared access (never a fetch). The
    symbol is `t0_parity.series_spec`'s where it declares one, else the
    instrument, as `scripts/t1_paper_run.py` resolves it. Any other interval,
    or an unreadable file, is None — UNVERIFIABLE downstream, never a pass."""
    if interval not in ("1d", "daily"):
        return None
    from adaptive_apex.data_vendors.market_data import cache_path
    from adaptive_apex.runtime.durable_replace import read_shared_text
    from adaptive_apex.testing.t0_parity import series_spec
    sym = (series_spec(instrument) or {}).get("symbol") or instrument
    try:
        text = read_shared_text(cache_path(sym, "1d"))
    except OSError:
        return None
    dates = sorted({ln.split(",", 1)[0].strip() for ln in text.splitlines()[1:] if ln.strip()})
    return dates or None


def live_report(repo) -> Optional[dict]:
    """Judge every carried decision in `repo`'s T1 state against the cache.
    None when there is no state on this machine."""
    import json
    from pathlib import Path
    root = Path(repo) / "data" / "tester"
    state, reg = root / "t1_state.jsonl", root / "registry.jsonl"
    if not state.is_file():
        return None
    from adaptive_apex.runtime.durable_replace import read_shared_text

    def _rows(p):
        if not p.is_file():
            return []
        return [json.loads(l) for l in read_shared_text(p).splitlines() if l.strip()]

    legs = leg_instruments(_rows(reg))
    events = carry_events(_rows(state))
    cache: Dict[tuple, Optional[List[str]]] = {}
    verdicts = []
    for e in events:
        key = legs.get(e.strategy_id)
        if key not in cache:
            cache[key] = cached_series_dates(*key) if key else None
        verdicts.append(judge(e, cache[key]))
    return summary(events, verdicts)


def summary(events: Sequence[CarryEvent], verdicts: Sequence[str]) -> dict:
    """Counts per verdict (every verdict present, zeros included), the events
    that crossed a cycle gap of more than a day, and every violation named."""
    counts = {v: 0 for v in VERDICTS}
    for v in verdicts:
        counts[v] += 1
    return {
        "events": len(events),
        "counts": counts,
        "crossed_cycle_gap": sum(1 for e in events if (e.cycle_gap_days or 0) > 1),
        "violations": [(e.strategy_id, e.decided_after, e.resumed_first, v)
                       for e, v in zip(events, verdicts) if v in VIOLATIONS],
    }
