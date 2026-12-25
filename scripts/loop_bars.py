"""THE LIVE BAR LOOP, in SHADOW: each held sub-day strategy decided on its
EXECUTING BROKER's own bars, at its bar close plus that feed's measured lag.

    py -3.14 scripts/loop_bars.py                  # one pass (the release inventory's form)
    py -3.14 scripts/loop_bars.py --continuous     # standing, under daemon_manager

F153 / CL-629. R-CL629-1 (ledger addendum 1129): a live decision reads the
bars of the broker that executes it, and the live bar loop's due time and its
delay bound derive from that feed's MEASURED publication lag; a venue whose
lag is unmeasured stays on the tester's hourly cycle. R-CL521-1 (addendum
1063) rules the shape: one scheduler in one process, a registered member of
`scripts/daemon_manager.py`'s LOOPS, bar modules due at bar close plus lag,
and every tick's scheduled, started and ended time recorded.

What it does, per wake:
1. Reads the HOLDERS: every sub-day strategy in the T1 registry, one per leg,
   whose venue has a broker reader (`adaptive_apex/runtime/broker_bars.py`).
   A daily strategy is not a holder here: R-CL629-1 leaves daily strategies,
   judged records and live mode unchanged.
2. Asks `adaptive_apex/runtime/bar_scheduler.py` `due` what is due, with each
   source's MEASURED lag (`LAG_RECORDS`). An unmeasured source waits with its
   reason and is never read as zero.
3. For each firing, reads the broker's closed bars, re-asking every
   `bar_scheduler.RETRY_BACKOFF_S` until the bar shows, up to the firing's
   give-up instant, when it records MISSING. It decides with the SAME
   registered family rule the twin and the judge use
   (`t0_parity._rule_signals`) on the broker's series.
4. Appends one TickRecord row per decision to `bar_scheduler.TICK_STORE`, with
   the venue, the decision and the broker's close. That store is what
   `bar_scheduler.scheduler_bound` derives the delay bound from.

5. Hands each decision change to the ORDER module
   (`adaptive_apex/runtime/bar_orders.py`, CL-521's time-in-force RULED in the
   note under addendum 1065: a marketable IOC with a 10 s deadline). The
   registered loop runs in SHADOW: every intent is recorded HELD and nothing is
   sent; only `--live`, the operator's act, sends, through the live root, the
   venue account lock and the one order journal (ledger addendum 1155).

What it does NOT do: touch the tester's cadence, read EODHD, or step the
paper twin, the parity check or the promotion decision, which stay on the
tester's cycle and write per bar (R-CL521-1 (viii), F132).
The wall clock is read here, in the runner, and handed to the pure functions
as `now` (the determinism rule).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.runtime import bar_scheduler as bs  # noqa: E402
from adaptive_apex.runtime import broker_bars as bb  # noqa: E402
from adaptive_apex.runtime import publication_lag as pl  # noqa: E402

UTC = _dt.timezone.utc
VERSION = "bar-loop-1"
MODULE = "shadow_decision"

#: Each broker source's MEASURED publication lag, read from its own record.
#: R1, derived from data: kraken_ohlc, 35 closed 1m XBTUSD bars (addendum
#: 1127, the venue's last row dropped); ibkr_history, 45 closed 1m EURUSD bars
#: on 2026-11-11 16:52-17:37Z under the STRICT closed rule (a bar is closed once
#: the venue shows a later one): median 11.05 s, p90 upper 14.78 s. The earlier
#: 15:02-15:47Z record (median 3.60 s) used the loose rule and understated the
#: lag; it is kept as history and read by nothing. Each is one pair, one bar
#: size and one session; a source missing here or unreadable is UNMEASURED
#: and its holders wait.
LAG_RECORDS = {
    "kraken_ohlc": "artifacts/f131_publication_lag/kraken_ohlc_2026-11-11.json",
    "ibkr_history": "artifacts/f153_publication_lag/ibkr_history_eurusd_2026-11-11_strict.json",
}
REGISTRY = ("data", "tester", "registry.jsonl")
STATE = ("data", "loop_state", "bar_loop_state.json")
#: A heartbeat row is written at least this often while nothing is due, so a
#: silent store means a dead loop, never an idle one. R1: a priori, the
#: watcher's hourly read.
HEARTBEAT_S = 3600.0
#: F268 / CL-1260: the daily fx cache the live sender converts the GBP pilot by;
#: None = the money path's live root's `data/cache` (a world sets its own).
CACHE_DIR: Optional[Path] = None


def lag_summaries(root: Path) -> Dict[str, Optional[pl.LagSummary]]:
    out: Dict[str, Optional[pl.LagSummary]] = {}
    for source, rel in LAG_RECORDS.items():
        p = root / rel
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
            out[source] = pl.summary_from_record({"sources": rec.get("summary") or {}}, source)
        except (OSError, ValueError):
            out[source] = None
    return out


def holders_from(rows: Sequence[Mapping]) -> Tuple[List[bs.Holder], List[Tuple[str, str]]]:
    """(holders, skipped with reason) from T1 registry rows."""
    from adaptive_apex.testing.asset_access import legs_of
    hs, skipped = [], []
    for r in rows:
        interval = r.get("interval") or "1d"
        if interval == "1d":
            continue
        for inst in legs_of(dict(r)):
            venue = bb.venue_for(inst)
            if venue not in bb.READERS:
                skipped.append((str(r.get("strategy_id")), f"{inst}: no broker bar reader for {venue!r}"))
                continue
            hs.append(bs.Holder(f"{r['strategy_id']}|{inst}", inst, interval, bb.SOURCE[venue]))
    return hs, skipped


def decide(row: Mapping, read: bb.BarRead) -> Tuple[Optional[int], str]:
    """The registered family rule's position on the broker's newest closed bar,
    or (None, why). Never a guess: a short series or a station spec refuses."""
    from adaptive_apex.testing.averaged_position import forward_params
    from adaptive_apex.testing.t0_parity import _rule_signals
    import scripts.run_specifications as rs
    if len(read.bars) <= rs.WARMUP:
        return None, f"{len(read.bars)} broker bars, the rule warms up over {rs.WARMUP}"
    series = [(b.close_at.strftime("%Y-%m-%dT%H:%M:%SZ"), b.close) for b in read.bars]
    try:
        sig = _rule_signals(str(row["family"]), forward_params(dict(row)), series)
    except Exception as e:                          # recorded, never silent
        return None, f"rule refused: {type(e).__name__}: {str(e)[:160]}"
    v = sig.get(series[-1][0])
    return (None, "no signal on the newest bar") if v is None else (int(v), "")


def tick_row(holder: bs.Holder, venue: str, firing: bs.Firing, started, ended,
             decided, attempts: int, decision, why: str, close) -> dict:
    rec = bs.TickRecord(MODULE, holder.strategy_id, firing.due_at, started, ended,
                        bar_close=firing.bar_close, decided=decided, attempts=attempts)
    row = rec.as_dict()
    row.update({"venue": venue, "symbol": holder.symbol, "interval": holder.interval,
                "source": holder.source, "decision": decision, "broker_close": close,
                "why": why or None, "collapsed": firing.collapsed,
                "version": VERSION, "order": None})
    return row


def run_firing(firing: bs.Firing, row: Mapping, fetch, clock: Callable[[], _dt.datetime],
               sleep: Callable[[float], None]) -> dict:
    """Read until the firing's bar shows (or give up), decide, and return the
    tick row. `clock` and `sleep` are injected so a test drives them."""
    h = firing.holder
    venue = bb.venue_for(h.symbol)
    started = clock()
    attempt, read, why = 0, None, ""
    while True:
        attempt += 1
        try:
            r = bb.read_bars(h.symbol, h.interval, clock(), fetch)
            if r.newest is not None and r.newest.close_at >= firing.bar_close:
                read = r
                break
            why = f"bar {firing.bar_close.isoformat()} not yet shown"
        except bb.BrokerBarsUnavailable as e:
            why = e.reason
        nxt = bs.retry_at(firing.due_at, attempt, firing.give_up_at)
        if nxt is None:
            ended = clock()
            return tick_row(h, venue, firing, started, ended, None, attempt, None,
                            f"MISSING: {why}", None)
        sleep(max(0.0, (nxt - clock()).total_seconds()))
    decision, dwhy = decide(row, read)
    decided = clock()
    return tick_row(h, venue, firing, started, decided, decided if decision is not None else None,
                    attempt, decision, dwhy, read.newest.close)


def order_step(root: Path, decisions: Sequence[dict], state: dict, *, live_act: bool,
               t2_status: Mapping, kill_switch: Optional[Mapping],
               live_root_verdict: Optional[Mapping], send=None,
               save_ahead: Optional[Callable[[dict], None]] = None,
               book: Optional[Callable] = None) -> List[dict]:
    """The ORDER module's turn (`adaptive_apex/runtime/bar_orders.py`): every
    decision change becomes an intent, every intent passes the preflight or is
    HELD with its reasons. Only a passed intent reaches `send`, which takes
    the (intent, notional) list; the shadow loop passes no `send`."""
    from adaptive_apex.runtime import bar_orders as bo
    held = {k: int(v) for k, v in (state.get("position") or {}).items()}
    # F268 batch 2 (CL-1188, CL-1180, CL-1249; research/R-F268-bar-loop-position.md):
    # under --live the position follows the VENUE's fills, never the decision;
    # an exit sells the quantity the entry filled; an order whose answer is not
    # in holds its strategy's next order; the pending mark is saved BEFORE the
    # send (`save_ahead`). The shadow loop (no send) is unchanged.
    live = bool(live_act) and send is not None
    pending = dict(state.get("pending") or {})
    qty = {k: float(v) for k, v in (state.get("live_qty") or {}).items() if v is not None}
    out = []
    passed = []
    entering: Dict[str, float] = {}
    for it in bo.intents(decisions, held):
        # F204 / CL-796: a callable is read per intent (its scopes); a mapping
        # is one reading for every intent, as the shadow tests pass it
        ks = kill_switch(it) if callable(kill_switch) else kill_switch
        pf = bo.preflight(it, live_act=live_act, t2_status=t2_status,
                          kill_switch=ks, live_root=live_root_verdict)
        reasons = list(pf.reasons)
        exit_qty = None
        if live and it.strategy_id in pending:
            reasons.append(f"CL-1249: an earlier order (client id {pending[it.strategy_id]}) "
                           "has no answer on record; no new order until it is resolved")
        if live and it.kind == bo.EXIT:
            exit_qty = qty.get(it.strategy_id)
            if not exit_qty or exit_qty <= 0:
                reasons.append("CL-1180: no filled quantity is on record to sell")
        sid = it.strategy_id.split("|", 1)[0]
        _notional = (((t2_status.get("status") or {}).get(sid) or {}).get("dry_order") or {}).get("notional_gbp")
        if live and it.kind == bo.ENTRY and not reasons:
            # F268 / CL-1187, CL-1168: the live pilot book both senders read;
            # this pass's earlier entries count against the caps too
            if book is None:
                book = _pilot_book(root)
            why = book(sid, _notional, dict(entering))
            if why:
                reasons.append(why)
        ok = not reasons
        row = {"module": "order", "strategy_id": it.strategy_id, "venue": it.venue,
               "symbol": it.symbol, "kind": it.kind, "bar_close": it.bar_close.isoformat(),
               "scheduled": it.decided.isoformat(), "started": it.decided.isoformat(),
               "ended": it.decided.isoformat(), "tif": bo.ORDER_TIF,
               "state": bo.HELD if not ok else "PREFLIGHT_PASSED",
               "reasons": reasons, "version": VERSION}
        out.append(row)
        if ok and send is not None:
            dry = ((t2_status.get("status") or {}).get(sid) or {}).get("dry_order") or {}
            # an ENTRY stays (intent, notional); an EXIT adds the filled quantity (CL-1180)
            passed.append((it, dry.get("notional_gbp")) if exit_qty is None
                          else (it, dry.get("notional_gbp"), exit_qty))
            if live and it.kind == bo.ENTRY:
                entering[sid] = float(dry.get("notional_gbp") or 0.0)
        if not live:
            # the SHADOW position follows the DECISION, so the next intent is a
            # change from what the strategy decided, not from what it never held
            held[it.strategy_id] = 1 if it.kind == bo.ENTRY else 0
    if passed:
        if live:
            for it, *_ in passed:                         # CL-1249: write-ahead
                pending[it.strategy_id] = _bar_client_id(it)
            state["pending"] = pending
            if save_ahead is not None:
                save_ahead(state)
        results = list(send(passed) or [])
        for r in results:
            out.append(dict(r, module="order_result", version=VERSION))
        if live:
            by_sid = {str(r.get("strategy_id")): r for r in results if r.get("strategy_id")}
            for i, (it, *_) in enumerate(passed):
                r = by_sid.get(it.strategy_id)
                if r is None and i < len(results) and not results[i].get("strategy_id"):
                    r = results[i]
                _book(it, r or {}, held, qty, pending, bo)
    if live:
        state["pending"] = pending
        state["live_qty"] = qty
    state["position"] = held
    return out


def _pending_on_record(root: Path, pending: Mapping) -> dict:
    """CL-1249, at the start of a live pass: the pending marks saved before a
    send, read against the ONE order journal. A mark whose client id has no
    SUBMIT_INTENT was never sent (a death before the write-ahead intent) and
    is dropped; one the venue REFUSED or that was proven ABSENT is dropped;
    every other mark stays, so a bar already sent is never sent again on a
    restart. An unreadable journal keeps every mark (fail-closed)."""
    try:
        from adaptive_apex.runtime import money_path, order_event_log as oel
        rows = oel.read(str(money_path.paths("live", root=root).journal)).rows
    except Exception:                                  # noqa: BLE001
        return dict(pending)
    intents = {r.get("client_order_id") for r in rows if r.get("kind") == oel.SUBMIT_INTENT}
    over = {r.get("client_order_id") for r in rows
            if r.get("kind") in (oel.SUBMIT_REFUSED, oel.RESOLVED_ABSENT)}
    return {k: cid for k, cid in pending.items() if cid in intents and cid not in over}


def _pilot_book(root: Path) -> Callable:
    """F268 / CL-1187, CL-1168: the live pilot book check for one ENTRY
    (`adaptive_apex/runtime/pilot_book.py`) on the ONE order journal under
    `root` and the ruled envelope beside T2's. An unreadable journal or
    envelope holds every entry: never an uncapped send."""
    def check(strategy_id: str, notional_gbp, also_open: Mapping) -> Optional[str]:
        from adaptive_apex.runtime import money_path, order_event_log as oel, pilot_book as pb
        try:
            rows = oel.read(str(money_path.paths("live", root=root).journal)).rows
            caps = pb.envelope_caps(Path(root) / "data" / "tester" / "t2_envelope_v1.json")
        except Exception as e:                       # noqa: BLE001
            return f"CL-1168: the pilot book cannot be read, so no entry is sent: {type(e).__name__}: {str(e)[:120]}"
        n = float(notional_gbp) if notional_gbp else float(caps["pilot_notional_gbp"])
        return pb.refusal(rows, strategy_id, caps=caps, notional_gbp=n, also_open=also_open)
    return check


def _apply_reconciled(state: dict, results: Mapping) -> None:
    """F268 / CL-1497: `bar_orders.reconcile_pending`'s answers into the live
    book at the start of a live pass. A mark never sent is dropped; an order
    that ENDED (filled, cancelled, refused, absent) is booked by `_book`, as
    the pass that sent it would have, and its mark dropped; every other mark
    (SENT, UNKNOWN, no answer) stays and holds its strategy. An ended order
    whose side is not on record is dropped only if nothing filled; with a fill
    it stays held, since the book cannot say which way it moved."""
    from types import SimpleNamespace
    from adaptive_apex.runtime import bar_orders as bo
    pending = dict(state.get("pending") or {})
    held = {k: int(v) for k, v in (state.get("position") or {}).items()}
    qty = {k: float(v) for k, v in (state.get("live_qty") or {}).items() if v is not None}
    for key, r in (results or {}).items():
        if key not in pending or r.get("client_order_id") not in (None, pending[key]):
            continue                                 # a mark this answer is not about
        st = str(r.get("state") or "").upper()
        if st == bo.NEVER_SENT:
            pending.pop(key, None)
            continue
        if st not in _ENDED:
            continue
        side = str(r.get("side") or "").upper()
        kind = bo.ENTRY if side == "BUY" else bo.EXIT if side == "SELL" else None
        if kind is None:
            try:
                f = float(r.get("filled_quantity") or 0.0)
            except (TypeError, ValueError):
                f = 1.0                              # unreadable: treat as filled, keep held
            if f <= _QTY_EPS:
                pending.pop(key, None)
            continue
        _book(SimpleNamespace(kind=kind, strategy_id=key), r, held, qty, pending, bo)
    state["pending"] = pending
    state["position"] = held
    state["live_qty"] = qty


#: The venue answered and the order will never trade again (CL-1188).
_ENDED = frozenset({"FILLED", "CLOSED", "CANCELED", "CANCELLED", "EXPIRED", "REJECTED",
                    "REFUSED", "ABSENT"})
#: A fill at or below this many base units is nothing left (R1: chosen a
#: priori, far below any venue's lot; it absorbs float residue only).
_QTY_EPS = 1e-12


def _book(it, r: Mapping, held: dict, qty: dict, pending: dict, bo) -> None:
    """One sent order's answer into the live position (CL-1188, CL-1180): an
    ENTRY holds only what filled; an EXIT clears only what filled; an order
    whose answer is not in stays pending and moves nothing."""
    state = str(r.get("state") or "").upper()
    if state not in _ENDED:                        # SENT, UNKNOWN, a lost row
        return
    pending.pop(it.strategy_id, None)
    try:
        f = float(r.get("filled_quantity") or 0.0)
    except (TypeError, ValueError):
        f = 0.0
    key = it.strategy_id
    if it.kind == bo.ENTRY:
        if f > _QTY_EPS:
            held[key] = 1
            qty[key] = qty.get(key, 0.0) + f
        elif state == "FILLED":                    # the venue's word, no quantity read
            held[key] = 1
    else:
        if f > _QTY_EPS:
            left = qty.get(key, 0.0) - f
            if left > _QTY_EPS:
                qty[key] = left                    # a part-filled exit keeps the rest
            else:
                qty.pop(key, None)
                held[key] = 0
        elif state == "FILLED":
            qty.pop(key, None)
            held[key] = 0


def _append(path: Path, rows: Sequence[dict]) -> None:
    if not rows:
        return
    from adaptive_apex.governance.live_root import stamp_row
    from adaptive_apex.governance.locked_append import append_line
    path.parent.mkdir(parents=True, exist_ok=True)
    for r in rows:
        # CL-244: every row names the release (or commit) that wrote it
        append_line(path, json.dumps(stamp_row(r), sort_keys=True))


def _load_state(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(p: Path, state: dict) -> None:
    from adaptive_apex.runtime.durable_replace import write_texts
    p.parent.mkdir(parents=True, exist_ok=True)
    write_texts([(p, json.dumps(state, sort_keys=True, indent=1))])


def _t2_status(root: Path) -> dict:
    try:
        return json.loads(root.joinpath("data", "tester", "t2_status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _kill_switch(root: Path):
    """The kill-switch reading for ONE intent, as a function of the intent.

    F204 / CL-796 and CL-886 (session A9, 2026-11-19;
    `research/R-CL796-kill-scope-consumers.md`): the reading is
    `kill_switch.order_reading` over the GLOBAL switch under THIS loop's
    `root` (`money_path.paths("live", root).kill_switch`, never the cwd's
    `data/`) and the intent's VENUE, INSTRUMENT and STRATEGY switches beside
    it, taken when each intent is preflighted (ARCH-06 section 29: the
    switch is re-read on every decision). Before, one GLOBAL reading from
    the process's cwd was taken per pass and the scopes were never read.
    Any error reading it holds that intent, as before."""
    def reading(intent) -> dict:
        try:
            from adaptive_apex.runtime import kill_switch as _ks, money_path
            return _ks.order_reading(money_path.paths("live", root=root).kill_switch,
                                     venue=intent.venue, instrument=intent.symbol,
                                     strategy_id=intent.strategy_id)
        except Exception as e:                   # an unread switch holds every order
            return {"enabled": False, "status": "UNREAD",
                    "reason": f"{type(e).__name__}: {e}"[:160]}
    return reading


def _live_root_verdict(root: Path) -> Optional[dict]:
    try:
        from adaptive_apex.runtime import money_path
        return money_path.live_root_verdict()
    except Exception as e:
        return {"ok": False, "reason": f"{type(e).__name__}: {e}"[:160]}


def one_pass(root: Path, now: _dt.datetime, fetch, clock, sleep, *,
             live_act: bool = False, send=None, closes: Optional[dict] = None,
             reconcile=None) -> dict:
    """One wake: what was due, what it decided, and when to wake next."""
    reg = root.joinpath(*REGISTRY)
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    rows = _jr.rows(reg)
    # F03 (CL-40's ruling, addendum 665, "void them"): a ruled-void strategy is
    # out of the forward book, here as in `scripts/t1_paper_run.py`
    from adaptive_apex.testing.forward_holds import voided as _voided
    _void = _voided(str(root))
    rows = [r for r in rows if r.get("strategy_id") not in _void]
    by_id = {str(r.get("strategy_id")): r for r in rows}
    holders, skipped = holders_from(rows)
    state_p = root.joinpath(*STATE)
    state = _load_state(state_p)
    last_bar = {k: _dt.datetime.fromisoformat(v) for k, v in (state.get("last_bar") or {}).items()}
    reading = bs.due(holders, now, last_bar, lag_summaries(root))
    if live_act and send is not None and state.get("pending"):
        if reconcile is not None:
            # CL-1497: each mark is reconciled (journal, then the venue) and
            # what ended is booked; an unanswered mark still holds
            try:
                _apply_reconciled(state, reconcile(dict(state["pending"])))
            except Exception:                          # noqa: BLE001  every mark stays
                pass
        else:
            state["pending"] = _pending_on_record(root, state["pending"])
    out_rows = []
    missed = dict(state.get("missed") or {})
    for f in reading.firings:
        sid = f.holder.strategy_id.split("|", 1)[0]
        row_f = run_firing(f, by_id[sid], fetch, clock, sleep)
        out_rows.append(row_f)
        # the bar was ATTEMPTED; whether it was OBSERVED is its own cursor
        last_bar[f.holder.strategy_id] = f.bar_close
        if row_f.get("decision") is None and str(row_f.get("why", "")).startswith("MISSING"):
            # CL-1191: the give-up IS the end of the action window, so the
            # missed bar is not re-fired on a stale read; it is recorded as
            # an EXPIRED opportunity, apart from the decided bars
            missed[f.holder.strategy_id] = f.bar_close.isoformat()
            out_rows.append({"module": "expired_opportunity", "strategy_id": f.holder.strategy_id,
                             "venue": row_f.get("venue"), "symbol": f.holder.symbol,
                             "bar_close": f.bar_close.isoformat(),
                             "scheduled": row_f.get("scheduled"), "started": row_f.get("started"),
                             "ended": row_f.get("ended"), "why": row_f.get("why"),
                             "version": VERSION})
        elif row_f.get("decision") is not None:
            state.setdefault("last_observed", {})[f.holder.strategy_id] = f.bar_close.isoformat()
    state["missed"] = missed
    decided_rows = [r for r in out_rows if r.get("module") == MODULE]
    if closes is not None:
        closes.update({r["strategy_id"]: r.get("broker_close") for r in decided_rows})
    if decided_rows:
        out_rows.extend(order_step(root, decided_rows, state, live_act=live_act,
                                   t2_status=_t2_status(root), kill_switch=_kill_switch(root),
                                   live_root_verdict=_live_root_verdict(root), send=send,
                                   save_ahead=lambda st: _save_state(state_p, dict(
                                       st, last_bar={k: v.isoformat()
                                                     for k, v in last_bar.items()}))))
    last_beat = state.get("heartbeat_at")
    beat_due = (last_beat is None or
                (now - _dt.datetime.fromisoformat(last_beat)).total_seconds() >= HEARTBEAT_S)
    if not out_rows and beat_due:
        out_rows.append({"module": "heartbeat", "strategy_id": "-", "venue": None,
                         "scheduled": now.isoformat(), "started": now.isoformat(),
                         "ended": now.isoformat(), "holders": len(holders),
                         "waiting": [list(w) for w in reading.waiting],
                         "skipped": [list(s) for s in skipped], "version": VERSION})
        state["heartbeat_at"] = now.isoformat()
    _append(root.joinpath(*bs.TICK_STORE), out_rows)
    state["last_bar"] = {k: v.isoformat() for k, v in last_bar.items()}
    _save_state(state_p, state)
    return {"holders": len(holders), "fired": len(reading.firings),
            "waiting": list(reading.waiting), "skipped": skipped,
            "next_due_at": None if reading.next_due_at is None else reading.next_due_at.isoformat()}


def _bar_client_id(it) -> str:
    """The venue client id of one bar-loop order: the 32-hex digest of its
    AMOS1 tag and bar close. The tag carries the strategy id VERBATIM, the
    part of the holder key before `|` (CL-680: it stripped the hyphens, so the
    tag named SBG0238, a strategy that does not exist)."""
    from adaptive_apex.contracts.order_tagging import make_client_order_id
    from adaptive_apex.execution.venue_errors import venue_client_order_id
    tag = make_client_order_id(strategy_id=it.strategy_id.split("|", 1)[0],
                               signal_at_compact=it.bar_close.strftime("%Y%m%dT%H%M%S"))
    return venue_client_order_id(f"{tag}|{it.bar_close.isoformat()}")


def _live_sender(decisions_close: Callable[[str], Optional[float]], clock_epoch=time.time):
    """The `--live` send: per venue, the money-path live root (F105), the
    venue account lock (CL-122), the ONE order journal (CL-524), the adapter
    from the live factory and the order's session resolved at sending
    (CL-479); then `bar_orders.send_all_then_poll`, IOC as ruled. Quantity is
    T2's own pilot notional over the broker close the decision read; the
    adapters' own caps stay in force."""
    def send(passed):
        from adaptive_apex.execution import order_session
        from adaptive_apex.execution.live_factory import (  # F268 / CL-1117: the system config's section
            build_configured_adapter as build_live_adapter)
        from adaptive_apex.runtime import account_lock, bar_orders as bo, money_path
        from adaptive_apex.runtime import order_event_log as oel
        rows = []
        gate = money_path.live_root_verdict()
        if not gate.get("ok"):
            return [{"state": "REFUSED", "reasons": [f"F105: {gate.get('reason')}"]}]
        by_venue: Dict[str, list] = {}
        for it, notional, *rest in passed:
            # F268 / CL-1180: an EXIT carries the quantity its entry filled
            by_venue.setdefault(it.venue, []).append((it, notional, rest[0] if rest else None))
        for venue, items in by_venue.items():
            lock = account_lock.AccountLock(venue, lock_dir=str(money_path.paths("live").lock_dir))
            try:
                lock.acquire(started=_dt.datetime.now(UTC).isoformat(), entry_point="loop_bars")
            except account_lock.AccountLockHeld as exc:
                rows += [{"strategy_id": it.strategy_id, "state": "REFUSED",
                          "reasons": [str(exc)[:200]]} for it, *_ in items]
                continue
            try:
                journal = oel.OrderEventLog(str(money_path.paths("live").journal),
                                            clock=clock_epoch, run_id="bar-loop")
                adapter = build_live_adapter(venue, {})
                adapter.connect()
                reqs = []
                cash_px: Dict[int, Optional[float]] = {}    # CL-1260: per request, the cash's own currency
                for it, notional, exit_qty in items:
                    px = decisions_close(it.strategy_id)
                    if exit_qty:
                        # CL-1180: an exit sells what the entry FILLED, never pilot / price
                        sess = order_session.resolve(it.symbol, venue, _dt.datetime.now(UTC))
                        reqs.append((it, bo.order_request(it, float(exit_qty), sess)))
                        continue
                    if not notional or not px:
                        rows.append({"strategy_id": it.strategy_id, "state": "REFUSED",
                                     "reasons": ["no T2 pilot notional or no broker close to size by"]})
                        continue
                    # ~~bo.order_request(it, float(notional) / float(px), sess)~~ F268 / CL-1260
                    # (research/R-F268-pilot-quantity.md): T2's GBP pilot in the listing's
                    # currency and the venue's price unit, rounded to its declared increment
                    from adaptive_apex.execution.venue_symbol import venue_symbol
                    from adaptive_apex.runtime.pilot_quantity import pilot_quantity
                    try:
                        _vs = venue_symbol(it.symbol, venue)
                    except Exception:                    # noqa: BLE001  order_request refuses it by name
                        _vs = it.symbol
                    _cache = CACHE_DIR if CACHE_DIR is not None else (
                        Path(getattr(money_path.paths("live"), "root", "") or ".") / "data" / "cache")
                    _pq = pilot_quantity(instrument=it.symbol, venue=venue, notional_gbp=notional,
                                         price=px, decision_day=it.decided.date().isoformat(),
                                         cache_dir=_cache, adapter=adapter, vsym=_vs)
                    if _pq.refused:
                        rows.append({"strategy_id": it.strategy_id, "state": "REFUSED",
                                     "reasons": [_pq.refused]})
                        continue
                    sess = order_session.resolve(it.symbol, venue, _dt.datetime.now(UTC))
                    _req = bo.order_request(it, float(_pq.quantity), sess)
                    _req["sizing"] = _pq.record
                    cash_px[id(_req)] = _pq.cash_price
                    reqs.append((it, _req))
                # F268 / CL-1501 (research/R-F268-account-cash.md): T-R9 on the
                # BOOK for this venue's ENTRIES, the account's cash read once and
                # drawn down in send order; an exit is never held by cash.
                from adaptive_apex.runtime.account_cash import entry_refusals
                _entries = [(str(i), r.get("symbol"), float(r.get("quantity") or 0.0),
                             float(cash_px.get(id(r)) or 0.0))
                            for i, (it, r) in enumerate(reqs) if it.kind == bo.ENTRY]
                _no = entry_refusals(adapter, venue, _entries)
                kept = []
                for i, (it, r) in enumerate(reqs):
                    if str(i) in _no:
                        rows.append({"strategy_id": it.strategy_id, "state": "REFUSED",
                                     "reasons": [_no[str(i)]]})
                    else:
                        kept.append((it, r))
                reqs = kept

                outs = bo.send_all_then_poll(reqs, adapter, journal, clock=clock_epoch,
                                             sleep=time.sleep, client_id_of=_bar_client_id)
                rows += [o.as_dict() for o in outs]
            except Exception as e:                   # recorded, never silent
                rows += [{"strategy_id": it.strategy_id, "state": "REFUSED",
                          "reasons": [f"{type(e).__name__}: {str(e)[:160]}"]} for it, *_ in items]
            finally:
                lock.release()
        return rows
    return send


def _live_reconciler(clock_epoch=time.time):
    """F268 / CL-1497: the `--live` reconcile of the pending marks at the start
    of a pass. The journal answers first, with no venue asked
    (`bar_orders.reconcile_pending` with no adapter); a mark it leaves open is
    asked of its venue under that venue's account lock (CL-122), on the ONE
    order journal, with a run id of its own so each pass's empty lookup
    counts once. A venue whose lock is held or whose adapter fails is asked
    nothing this pass: its marks stay."""
    def reconcile(marks):
        from adaptive_apex.execution.live_factory import (  # F268 / CL-1117: the system config's section
            build_configured_adapter as build_live_adapter)
        from adaptive_apex.runtime import account_lock, bar_orders as bo, money_path
        from adaptive_apex.runtime import order_event_log as oel
        from adaptive_apex.runtime import submit_resolution as sr
        if not money_path.live_root_verdict().get("ok"):
            return {}
        path = str(money_path.paths("live").journal)
        rows = oel.read(path).rows
        run_id = f"bar-loop-reconcile-{int(clock_epoch())}"
        out = bo.reconcile_pending(marks, rows, None, None, run_id=run_id, now=clock_epoch())
        venue_of = {str(r.get("client_order_id")): r.get("venue") for r in rows
                    if r.get("kind") == oel.SUBMIT_INTENT}
        by_venue: Dict[str, dict] = {}
        for k, cid in marks.items():
            if (out.get(k) or {}).get("state") in (bo.SENT, sr.UNKNOWN) and venue_of.get(str(cid)):
                by_venue.setdefault(venue_of[str(cid)], {})[k] = cid
        for venue, sub in by_venue.items():
            lock = account_lock.AccountLock(venue, lock_dir=str(money_path.paths("live").lock_dir))
            try:
                lock.acquire(started=_dt.datetime.now(UTC).isoformat(), entry_point="loop_bars")
            except account_lock.AccountLockHeld:
                continue
            try:
                journal = oel.OrderEventLog(path, clock=clock_epoch, run_id=run_id)
                adapter = build_live_adapter(venue, {})
                adapter.connect()
                out.update(bo.reconcile_pending(sub, oel.read(path).rows, adapter, journal,
                                                run_id=run_id, now=clock_epoch()))
            except Exception:                        # noqa: BLE001  the marks stay
                pass
            finally:
                lock.release()
        return out
    return reconcile


def _http_fetch():
    import warnings
    import requests
    warnings.filterwarnings("ignore", message="Unverified HTTPS request")
    s = requests.Session()
    s.verify = False                 # the local IBKR gateway's self-signed certificate

    def fetch(url, params):
        r = s.get(url, params=params, timeout=15, headers={"User-Agent": "amos-bar-loop"})
        r.raise_for_status()
        return r.json()
    return fetch


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--continuous", action="store_true",
                    help="stand and wake at each due time; without it, one pass")
    ap.add_argument("--max-sleep-s", type=float, default=300.0)
    ap.add_argument("--live", action="store_true",
                    help="the operator's act: send orders that pass every preflight "
                         "(never in the registered loop, which runs in shadow)")
    ap.add_argument("--root", default=None)
    a = ap.parse_args(argv)
    # --root is taken as given (a scratch estate); only without it is the live
    # tree resolved, because live_root maps a worktree onto the live tree
    if a.root:
        root = Path(a.root)
    else:
        from adaptive_apex.governance.live_root import live_root
        root = Path(live_root())
    fetch = _http_fetch()
    clock = lambda: _dt.datetime.now(UTC)          # the runner's clock, handed down
    while True:
        closes: Dict[str, float] = {}
        send = _live_sender(lambda sid: closes.get(sid)) if a.live else None
        res = one_pass(root, clock(), fetch, clock, time.sleep, live_act=a.live,
                       send=send, closes=closes,
                       reconcile=_live_reconciler() if a.live else None)
        print(json.dumps({"at": clock().isoformat(), **{k: res[k] for k in ("holders", "fired", "next_due_at")}}),
              flush=True)
        if not a.continuous:
            return 0
        wait = a.max_sleep_s
        if res["next_due_at"]:
            wait = min(wait, max(1.0, (_dt.datetime.fromisoformat(res["next_due_at"]) - clock()).total_seconds()))
        time.sleep(wait)


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("bar_loop", __file__)
    sys.exit(main())
