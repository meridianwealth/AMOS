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

[Dated amendment, 2026-11-11, F134 / CL-534 (session A7;
`research/R-CL534-queued-carry.md`). **THE GAP:** a sub-day twin stepped with
a delay (CL-523) leaves `pending` None and carries its orders in
`pending_orders`, so every order it carried across a tester cycle was graded
by nothing: the stale rule on a queue, a due order left waiting and an order
that disappeared were all invisible. **WHAT THIS ADDS:** every carried queued
order is ONE token with exactly one verdict (process mining's token replay,
Rozinat and van der Aalst 2008: a token neither consumed nor remaining is the
defect). Dropped with the queue: EXPIRED_STALE, WRONG_EXPIRY or, where the
stale rule should have fired and the order still filled or waited,
MISSED_STALE. Still queued: CARRIED_ON while its `due_at` is after the close of
the resuming row's last bar, else STUCK. Popped: FRESH_CONSUMED when it filled
on the FIRST processed bar whose close reaches `due_at` (or the position owed
no fill), MISTIMED on any other bar, VANISHED with no fill. A one-bar
`pending` carried into the first delayed row is the same token, due at its
decision bar's close plus that row's `fill_rule.delay_s`. The due bar is placed
from the close instants and dates the CALLER hands in, never through the
engine's helpers: an oracle written from the same code fails with it (Knight
and Leveson 1986). **LIMITS, STATED.** Fill attribution needs the trade rows
(`fills`, keyed by strategy and decision bar, from telemetry); without them a
popped token is graded by the resuming row's trade COUNT, which cannot say
which token vanished, so every owed token of that boundary reads VANISHED
when the count falls short. The close instants are
`intraday_session.close_instant`'s, the same owner the runner uses, so an
error in that owner moves both and is invisible here. A sub-day series' dates
are read from the forward stage's consumed-bars record, the bars the engine
was handed, never from a cache file that 4h and 8h series are resampled
from.]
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
#: CL-534: a queued order still waiting, correctly (its due instant is after
#: the close of the last bar processed).
CARRIED_ON = "CARRIED_ON"
#: CL-534: a queued order still waiting although a processed bar's close
#: reached its due instant.
STUCK = "STUCK"
#: CL-534: a queued order filled on a bar other than the first processed bar
#: whose close reached its due instant (early or late).
MISTIMED = "MISTIMED"
VERDICTS = (FRESH_CONSUMED, EXPIRED_STALE, MISSED_STALE, WRONG_EXPIRY,
            VANISHED, UNVERIFIABLE, CARRIED_ON, STUCK, MISTIMED)
#: The verdicts that are a defect of the engine, never of the store.
VIOLATIONS = (MISSED_STALE, WRONG_EXPIRY, VANISHED, STUCK, MISTIMED)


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
    #: CL-534: the queued order this event is (None: a one-bar carry). A
    #: converted one-bar decision carries no `due_at`, only `due_after_s`.
    order: Optional[Mapping] = None
    #: CL-534: the order is still in the resuming row's queue.
    still_queued: Optional[bool] = None
    #: CL-534: popped, and the position at its pop would move (a fill owed).
    owes_fill: Optional[bool] = None
    #: CL-534: the carried tokens of this boundary popped and owed a fill.
    fills_owed: Optional[int] = None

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
            if not a.get("last_date") or not b.get("last_date"):
                continue
            if _is_queue_boundary(a, b):
                out.extend(_queue_events(sid, a, b))
                continue
            if a.get("pending") is None:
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


def _is_queue_boundary(a: Mapping, b: Mapping) -> bool:
    """CL-534: the decision row carried a queue, or the resuming row was
    written by the delayed path (it carries the `pending_orders` key), which
    is where a one-bar `pending` becomes a queued order."""
    if a.get("pending_orders"):
        return True
    return a.get("pending") is not None and "pending_orders" in b


def _token_key(o: Mapping) -> tuple:
    """One decision per bar per strategy, so the decision bar and what it
    asked for identify a queued order across rows."""
    v = o.get("side") if "side" in o else o.get("target")
    return (o.get("decision_bar"), v)


def _carried_orders(a: Mapping, b: Mapping) -> List[dict]:
    """The tokens `a` carries into `b`: its queue, or its one-bar `pending`
    as the delayed path converts it (due at its bar's close plus the delay
    the resuming row records)."""
    if a.get("pending_orders"):
        return [dict(o) for o in a["pending_orders"]]
    p = a.get("pending")
    delay = (b.get("fill_rule") or {}).get("delay_s")
    o = {"decision_bar": a["last_date"], "due_after_s": delay, "converted": True}
    if p in ("enter", "exit"):
        o["side"] = p
    elif isinstance(p, str):
        o["target"] = {"enter": 1.0, "exit": 0.0}.get(p)
    else:
        o["target"] = float(p)
    return [o]


def _queue_events(sid: str, a: Mapping, b: Mapping) -> List[CarryEvent]:
    """One event per token carried across the boundary a -> b (CL-534). The
    position is walked over the popped tokens in queue order, so whether a
    popped token owed a fill is read from the rows, never from the engine."""
    carried = _carried_orders(a, b)
    expired = b.get("pending_expired")
    remaining = {_token_key(o) for o in (b.get("pending_orders") or [])}
    if "side" in carried[0]:
        pos: object = bool(a.get("held"))
    elif a.get("target") is not None:
        pos = float(a["target"])
    else:
        pos = 1.0 if a.get("held") else 0.0
    marks = []
    for o in carried:
        queued = (not expired) and _token_key(o) in remaining
        owes = None
        if not expired and not queued:
            if "side" in o:
                owes = (o["side"] == "enter") != bool(pos)
                if owes:
                    pos = o["side"] == "enter"
            else:
                tgt = o.get("target")
                owes = tgt is not None and float(tgt) != float(pos)
                if tgt is not None:
                    pos = float(tgt)
        marks.append((o, queued, owes))
    owed = sum(1 for _, _, w in marks if w)
    be = b.get("bar_equity")
    return [CarryEvent(
        strategy_id=sid, decided_after=a["last_date"],
        pending=(o.get("side") if "side" in o else o.get("target")),
        held_before=bool(a.get("held")),
        resumed_first=(be[0][0] if be else None),
        resumed_last=b["last_date"], resumed_bars=b.get("bars_this_step"),
        trades=b.get("trades_this_step"), expired=expired,
        order=o, still_queued=q, owes_fill=w, fills_owed=owed)
        for o, q, w in marks]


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


def _utc(s: str) -> Optional[_dt.datetime]:
    """An ISO instant as the queue records it ('...Z'), read here and not
    through the engine's own parser."""
    try:
        t = _dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=_dt.timezone.utc)


def _due(o: Mapping, close_at: Mapping[str, _dt.datetime]) -> Optional[_dt.datetime]:
    if o.get("due_at"):
        return _utc(o["due_at"])
    t, s = close_at.get(o.get("decision_bar")), o.get("due_after_s")
    if t is None or s is None:
        return None
    return t + _dt.timedelta(seconds=float(s))


def _judge_queued(e: CarryEvent, dates: List[str],
                  close_at: Optional[Mapping[str, _dt.datetime]],
                  fills: Optional[Mapping[tuple, Sequence[str]]]) -> str:
    """CL-534: one verdict for one carried queued order (the token rule in the
    module's dated amendment)."""
    if e.expired and e.expired.get("last_in_series") is False:
        return EXPIRED_STALE
    if not dates:
        return UNVERIFIABLE
    first = first_bar(e, dates)
    if e.decided_after not in dates:
        stale = True
    elif first is None:
        return UNVERIFIABLE
    else:
        i = dates.index(e.decided_after)
        stale = not (i + 1 < len(dates) and dates[i + 1] == first)
    if e.expired:
        return EXPIRED_STALE if stale else WRONG_EXPIRY
    o = e.order or {}
    got = None
    if fills is not None:
        got = list(fills.get((e.strategy_id, o.get("decision_bar")), ()))
    if stale:
        if e.still_queued or not e.owes_fill:
            return MISSED_STALE
        if got is not None:
            return MISSED_STALE if got else VANISHED
        return MISSED_STALE if (e.trades or 0) >= (e.fills_owed or 0) else VANISHED
    if not close_at:
        return UNVERIFIABLE
    due = _due(o, close_at)
    processed = [d for d in dates if e.decided_after < d <= e.resumed_last]
    if due is None or any(d not in close_at for d in processed):
        return UNVERIFIABLE
    expected = next((d for d in processed if close_at[d] >= due), None)
    if e.still_queued:
        return CARRIED_ON if expected is None else STUCK
    if expected is None:
        return MISTIMED                    # popped before any close reached its due instant
    if not e.owes_fill:
        return FRESH_CONSUMED
    if got is not None:
        if not got:
            return VANISHED
        return FRESH_CONSUMED if got[0] == expected else MISTIMED
    return FRESH_CONSUMED if (e.trades or 0) >= (e.fills_owed or 0) else VANISHED


def judge(e: CarryEvent, series_dates: Optional[Sequence[str]],
          close_at: Optional[Mapping[str, _dt.datetime]] = None,
          fills: Optional[Mapping[tuple, Sequence[str]]] = None) -> str:
    """Exactly one of VERDICTS for one carried decision.

    `close_at` (series stamp -> its bar's close instant, UTC) and `fills`
    ((strategy, decision bar) -> the bars it filled on, from the trade rows)
    are read only for a QUEUED carry (CL-534); a one-bar carry is judged
    exactly as before."""
    if e.order is not None:
        return _judge_queued(e, list(series_dates or []), close_at, fills)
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
    queued_ids = {e.strategy_id for e in events if e.order is not None}
    fills = (fills_from_telemetry(root / "telemetry.jsonl", queued_ids)
             if queued_ids else None)
    consumed = None
    cache: Dict[tuple, Optional[List[str]]] = {}
    closes: Dict[tuple, Optional[Dict[str, _dt.datetime]]] = {}
    verdicts = []
    for e in events:
        key = legs.get(e.strategy_id)
        if key not in cache:
            if key is None:
                cache[key] = None
            elif key[1] in ("1d", "daily"):
                cache[key] = cached_series_dates(*key)
            else:
                if consumed is None:
                    consumed = _rows(root / "consumed_bars.jsonl")
                cache[key] = consumed_series_dates(consumed, _symbol(key[0]), key[1])
        if e.order is not None and key not in closes:
            closes[key] = (close_instants(_symbol(key[0]), key[1], cache[key])
                           if key and cache[key] else None)
        verdicts.append(judge(e, cache[key], close_at=closes.get(key), fills=fills))
    return summary(events, verdicts)


def _symbol(instrument: str) -> str:
    from adaptive_apex.testing.t0_parity import series_spec
    return (series_spec(instrument) or {}).get("symbol") or instrument


def consumed_series_dates(rows: Iterable[Mapping], symbol: str,
                          interval: str) -> Optional[List[str]]:
    """CL-534: a SUB-DAY series' dates as the forward stage was handed them —
    each consumed bar and the bar before it, from the consumed-bars record
    (`holder_restatement.STORE_CONSUMED`, keyed `symbol|interval`). A 4h or 8h
    series is resampled from the 1h file, so its dates are not any cache
    file's; this record is the one place they are written. None when the
    record holds nothing for the series (UNVERIFIABLE downstream)."""
    key = f"{symbol}|{interval}"
    out = set()
    for r in rows:
        if r.get("series") == key:
            out.update(x for x in (r.get("date"), r.get("prev_date")) if x)
    return sorted(out) or None


def close_instants(symbol: str, interval: str,
                   dates: Sequence[str]) -> Optional[Dict[str, _dt.datetime]]:
    """CL-534: each stamp's close instant from its one owner,
    `intraday_session.close_instant` — the owner the runner reads too, which
    is a stated limit (an error there moves both). None for an interval that
    owner does not time."""
    from adaptive_apex.research import intraday_session as isn
    try:
        clock = isn.SessionClock(symbol)
        return {d: isn.close_instant(symbol, interval, d, clock) for d in dates}
    except Exception:                                   # noqa: BLE001
        return None


def fills_from_telemetry(path, strategy_ids) -> Optional[Dict[tuple, List[str]]]:
    """CL-534: (strategy, decision bar) -> the bars its orders filled on, from
    the T1 trade rows (`decision_bar` since CL-525; `decided_on` is the FILL
    bar). Only lines naming one of `strategy_ids` are parsed. None when the
    file cannot be read: the reader then falls back to the trade counts."""
    import json
    from pathlib import Path
    from adaptive_apex.runtime.durable_replace import read_shared_text
    p = Path(path)
    if not p.is_file():
        return None
    try:
        text = read_shared_text(p)
    except OSError:
        return None
    ids = set(strategy_ids)
    out: Dict[tuple, List[str]] = {}
    for ln in text.splitlines():
        if '"decision_bar"' not in ln or not any(i in ln for i in ids):
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("strategy_id") in ids and r.get("stage") == "T1" and r.get("decision_bar"):
            out.setdefault((r["strategy_id"], r["decision_bar"]), []).append(r.get("decided_on"))
    return out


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
