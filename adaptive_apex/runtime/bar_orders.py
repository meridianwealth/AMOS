"""The ORDER module of the live bar loop: R-CL521-1 (iii) and (vi), CL-521's
time-in-force as ruled.

F153 / CL-521. Hussain RULED the time-in-force of a live sub-day order
(ledger note under addendum 1065, "recommendation taken"): a MARKETABLE IOC
with Kraken's engine deadline at 10 s, nothing ever resting on the book, a
part fill held at what filled (R-F28-1). Option 2 (a DAY limit) is not chosen;
it reopens for EURUSD only on a paper-account log of real resting fills and a
re-run of `scripts/mc_cl521_tif.py`.

What this module does, pure but for the injected adapter, journal and clock:

* `intents` — from the bar loop's shadow decisions and the positions held, the
  orders a decision change implies: a 0 -> 1 is an entry, a 1 -> 0 an exit,
  anything else nothing. A decision the loop could not take (None) moves
  nothing.
* `preflight` — the gate every order passes BEFORE any adapter request
  (R-CL521-1 (iii), ARCH-06 section 23's sequence): the operator's live act
  (the loop runs in shadow unless started with `--live`, as T2's `--live` is
  "the operator's act, never the loop's"), the T2 gate's own verdict for the
  strategy (`READY_AWAITING_LIVE_FLAG` in the T2 status, the gate and the
  sign-off both passed), the kill switch's settled reading, and the
  money-path live-root verdict (F105). Any one failing HOLDS the intent with
  its reason; a held intent is recorded, never sent.
* `order_request` — the router's request with `tif` IOC (and Kraken's
  `deadline_epoch` at decision plus `submit_resolution.DEADLINE_SECONDS`).
* `send_all_then_poll` — every due order is SENT first, then all are polled
  together, each poll a bounded call, only while an order is unanswered and
  never past the deadline plus grace; the intent is journaled BEFORE the send
  (CL-70); a submit whose answer is lost goes to `submit_resolution` by
  client id, never re-sent (R-CL521-1 (iii)).

Not here: the fill-to-position bookkeeping (the live lifecycle's, R-F28-1),
and T2 `--live` for SUB-DAY strategies, which is retired in
`scripts/t2_live_run.py` (R-CL521-1 (vi)); T2 `--live` for daily strategies
is unchanged (R-CL629-1).
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Sequence

from adaptive_apex.runtime import submit_resolution as sr

VERSION = "bar-orders-1"
ORDER_TIF = "IOC"                       # RULED, CL-521 (note under addendum 1065)
DEADLINE_SECONDS = sr.DEADLINE_SECONDS  # 10 s, the same constant the live bot sends
T2_READY = "READY_AWAITING_LIVE_FLAG"
#: Each poll asks every unanswered order once, this often, until the deadline
#: plus grace. R1: chosen a priori, a quarter of the deadline: seconds-scale
#: polling only while an order is in flight (R-CL521-1 (iii)).
POLL_EVERY_S = 2.5

ENTRY, EXIT = "ENTRY", "EXIT"
HELD = "HELD"
SENT = "SENT"


@dataclass(frozen=True)
class Intent:
    strategy_id: str
    symbol: str
    venue: str
    kind: str
    decided: _dt.datetime
    bar_close: _dt.datetime


@dataclass(frozen=True)
class Preflight:
    ok: bool
    reasons: tuple = ()


@dataclass
class OrderOutcome:
    intent: Intent
    state: str
    client_order_id: Optional[str] = None
    order_id: Optional[str] = None
    status: Optional[dict] = None
    reasons: tuple = ()
    polls: int = 0
    resolution: Optional[str] = None

    def as_dict(self) -> dict:
        return {"strategy_id": self.intent.strategy_id, "symbol": self.intent.symbol,
                "venue": self.intent.venue, "kind": self.intent.kind,
                "state": self.state, "client_order_id": self.client_order_id,
                "order_id": self.order_id, "reasons": list(self.reasons),
                "polls": self.polls, "resolution": self.resolution, "tif": ORDER_TIF,
                # F268 / CL-1188: what the venue says FILLED, for the position
                "filled_quantity": (self.status or {}).get("filled_quantity")}


def intents(decisions: Sequence[Mapping], held: Mapping[str, int]) -> List[Intent]:
    """Decision rows (the bar loop's tick rows) against the positions held."""
    out = []
    for d in decisions:
        target = d.get("decision")
        if target is None or d.get("module") != "shadow_decision":
            continue
        key = str(d["strategy_id"])
        now = int(held.get(key, 0))
        if int(target) == now:
            continue
        out.append(Intent(key, str(d["symbol"]), str(d["venue"]),
                          ENTRY if int(target) > now else EXIT,
                          _dt.datetime.fromisoformat(str(d["decided"])),
                          _dt.datetime.fromisoformat(str(d["bar_close"]))))
    return out


def preflight(intent: Intent, *, live_act: bool, t2_status: Mapping,
              kill_switch: Optional[Mapping], live_root: Optional[Mapping],
              stop_switch=None) -> Preflight:
    """Every gate, every reason; ok only when none fails. Reads no clock.

    F28 / CL-1085 (R-CL1085-1 A3 + A1 and F1, ledger addendum 1911): a LIVE ENTRY also needs the
    bar loop's live stop switch ON (`stop_switch`, a `live_stops.Switch`; None reads
    `config/live_stops.yaml`, OFF by default) and the strategy's own stop rule, its T2 record's
    `stop_bps`. An exit reduces risk and is never held by it."""
    why = []
    if not live_act:
        why.append("SHADOW: the loop was not started with --live (the operator's act)")
    sid = intent.strategy_id.split("|", 1)[0]
    st = (t2_status.get("status") or {}).get(sid) if isinstance(t2_status, Mapping) else None
    state = st.get("state") if isinstance(st, Mapping) else None
    if state != T2_READY:
        why.append(f"T2 gate: {sid} reads {state!r}, not {T2_READY}")
    if not isinstance(kill_switch, Mapping) or kill_switch.get("enabled") is not True:
        why.append(f"kill switch: {(kill_switch or {}).get('status', 'UNREAD')}: "
                   f"{str((kill_switch or {}).get('reason', ''))[:120]}")
    if not isinstance(live_root, Mapping) or not live_root.get("ok"):
        why.append(f"F105 live root: {(live_root or {}).get('reason', 'UNREAD')}")
    if live_act and intent.kind == ENTRY:
        from adaptive_apex.runtime import live_stops
        ok, reason = live_stops.entry_gate(
            live_stops.BAR_LOOP, st.get("stop_bps") if isinstance(st, Mapping) else None,
            switch=stop_switch)
        if not ok:
            why.append(f"live stop: {reason}")
    return Preflight(not why, tuple(why))


def order_request(intent: Intent, quantity: float, session, *, router=None) -> dict:
    """The router's request for `intent`: IOC, and Kraken's engine deadline
    measured from the DECISION instant (the order cannot outlive the decision
    by more than the deadline)."""
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    from adaptive_apex.execution.venue_symbol import venue_symbol
    router = router or LiveOrderRouter()
    # F268 / CL-1166: the venue's name for the instrument (`BTC-USD.CC` ->
    # `BTC-USD`); VenueSymbolAbsent refuses the order by name
    vsym = venue_symbol(intent.symbol, intent.venue)
    if intent.kind == ENTRY:
        req = router.build_entry_order(vsym, intent.venue, quantity,
                                       intent={"strategy_id": intent.strategy_id,
                                               "stage": "bar-loop", "bar_close":
                                               intent.bar_close.isoformat()},
                                       session=session, tif=ORDER_TIF)
    else:
        req = router.build_exit_order(vsym, intent.venue, quantity,
                                      "bar-loop decision", session=session, tif=ORDER_TIF)
    req["deadline_epoch"] = intent.decided.timestamp() + DEADLINE_SECONDS
    return req


#: F268 / CL-1190: the venues whose order payload CARRIES the engine deadline
#: (`live_kraken_adapter` sends `deadline` from `deadline_epoch`; the IBKR
#: payload has no deadline field, R-CL536's A-row on the 2.41.0 spec). Only
#: for these is "past the deadline and the lookup is empty" a proof of absence.
#: A fact read from the adapters' payload code, not a chosen figure.
DEADLINE_VENUES = frozenset({"kraken"})
#: The venue's own words for an order that will never trade again.
TERMINAL_STATUSES = frozenset({"FILLED", "CLOSED", "CANCELED", "CANCELLED", "EXPIRED", "REJECTED"})
#: CL-1256: the IBKR adapter's `lifecycle` for "the venue answered: no such order".
NEVER_EXISTED = "never_existed"
REFUSED = "REFUSED"


def _note(journal, kind, **kw) -> bool:
    """A journal row written AFTER the send: best effort. An order that exists
    is never turned into a refusal by a failed write (T2's rule); the caller
    records that the row was lost."""
    try:
        journal.append(kind, **kw)
        return True
    except Exception:                                # noqa: BLE001
        return False


def send_all_then_poll(requests: Sequence[tuple], adapter, journal, *,
                       clock: Callable[[], float], sleep: Callable[[float], None],
                       client_id_of: Callable[[Intent], str],
                       clock_verified: bool = False) -> List[OrderOutcome]:
    """Send every (intent, request) first, then poll the sent ones together.

    The intent is journaled BEFORE its send; an unwritable intent refuses that
    order. Polling stops for an order at its first terminal answer, and for
    all at the latest deadline plus `submit_resolution.GRACE_SECONDS`.

    F268 batch 1 (CL-1189, CL-1190, CL-1256, CL-1257, CL-1335) — each answer's
    meaning is its OWNER's, never restated here
    (`research/R-F268-bar-order-lifecycle.md`):

    * a send that raises is classed by `venue_errors.refusal_of` (as T2 and the
      live bot do): PERMANENT or TRANSIENT is the venue's decision, journaled
      SUBMIT_REFUSED and never looked for; anything else leaves the order
      UNKNOWN (SUBMIT_UNKNOWN), resolved by client id, never re-sent;
    * an ACK that carries no venue order id is not an answer: it is journaled
      SUBMIT_UNKNOWN and resolved by client id like a lost answer (CL-1189);
    * absence is `submit_resolution.resolve`'s, on ITS conditions: the deadline
      only for a venue whose payload carried it (`DEADLINE_VENUES`), the clock
      only as verified by the caller (`clock_verified`, default False), and the
      empty lookups of one call counted as ONE tick, its own "separate ticks"
      (CL-1190; T2 counts runs the same way, `t2_unknown_orders`);
    * a status read whose `lifecycle` is `never_existed` is recorded
      (ORDER_STATUS NOT_FOUND) and the order goes to the client-id lookup,
      never straight to ABSENT (CL-1256); `lookup_failed` stays "not an answer";
    * every answer reached after the send is journaled — ORDER_STATUS for a
      terminal status, RESOLVED_ADOPTED / RESOLVED_ABSENT for a resolution,
      LOOKUP for each client-id lookup — so a restart or a reconciler can
      replay it (CL-1257)."""
    from adaptive_apex.execution.venue_errors import RejectionClass, refusal_of
    from adaptive_apex.runtime import order_event_log as oel
    outs: List[OrderOutcome] = []
    deadline_of: Dict[str, Optional[float]] = {}
    for intent, req in requests:
        cid = client_id_of(intent)
        req = dict(req, client_order_id=cid)
        try:
            # CL-538: the strategy rides on the intent, verbatim, so a venue
            # fill echoing `cid` finds it (`venue_telemetry.read_journal_index`).
            journal.append(oel.SUBMIT_INTENT, client_order_id=cid, symbol=intent.symbol,
                           strategy_id=intent.strategy_id.split("|", 1)[0],
                           venue=intent.venue, sender="bar_loop", tif=ORDER_TIF,
                           bar_close=intent.bar_close.isoformat(), side=req.get("side"),
                           # F268 / CL-1260: the size, and every figure it stands on
                           quantity=req.get("quantity"), sizing=req.get("sizing"))
        except Exception as e:                       # write-ahead or not at all
            outs.append(OrderOutcome(intent, "REFUSED", cid,
                                     reasons=(f"intent unwritable: {type(e).__name__}",)))
            continue
        keys = dict(client_order_id=cid, symbol=intent.symbol, venue=intent.venue,
                    strategy_id=intent.strategy_id.split("|", 1)[0], sender="bar_loop")
        deadline_of[cid] = (req.get("deadline_epoch")
                            if str(intent.venue).lower() in DEADLINE_VENUES else None)
        try:
            ack = adapter.submit_order(req)
        except Exception as e:
            ref = refusal_of(e)
            if ref.rejection_class in (RejectionClass.PERMANENT, RejectionClass.TRANSIENT):
                # CL-1335: the venue DECIDED; nothing exists to look for
                ok = _note(journal, oel.SUBMIT_REFUSED, rejection_class=ref.rejection_class.value,
                           reason=ref.detail, **keys)
                outs.append(OrderOutcome(intent, REFUSED, cid, reasons=(
                    f"venue refused ({ref.rejection_class.value}): {ref.detail[:120]}",)
                    + (() if ok else ("SUBMIT_REFUSED not journaled",))))
                continue
            journal.append(oel.SUBMIT_UNKNOWN, client_order_id=cid, sender="bar_loop",
                           rejection_class=ref.rejection_class.value,
                           error=f"{type(e).__name__}: {str(e)[:120]}")
            outs.append(OrderOutcome(intent, sr.UNKNOWN, cid,
                                     reasons=(f"submit answer lost: {type(e).__name__}",)))
            continue
        oid = (ack or {}).get("order_id")
        if oid in (None, "", "UNKNOWN"):
            # CL-1189: an acknowledgement with no venue id cannot be polled;
            # it is resolved by client id, as a lost answer is
            ok = _note(journal, oel.SUBMIT_UNKNOWN, client_order_id=cid, sender="bar_loop",
                       error="acknowledged without a venue order id")
            outs.append(OrderOutcome(intent, sr.UNKNOWN, cid, reasons=(
                "acknowledged without a venue order id: resolved by client id",)
                + (() if ok else ("SUBMIT_UNKNOWN not journaled",))))
            continue
        _note(journal, oel.SUBMIT_ACK, client_order_id=cid, order_id=oid, sender="bar_loop")
        outs.append(OrderOutcome(intent, SENT, cid, oid))
    deadline = max([o.intent.decided.timestamp() + DEADLINE_SECONDS for o in outs] or [0.0])
    stop_at = deadline + sr.GRACE_SECONDS
    # CL-1190: one call is ONE tick; its empty lookups count once
    empty_this_run: Dict[str, bool] = {}

    def _keys(o):
        return dict(client_order_id=o.client_order_id, symbol=o.intent.symbol,
                    venue=o.intent.venue, strategy_id=o.intent.strategy_id.split("|", 1)[0],
                    sender="bar_loop")

    while True:
        open_ = [o for o in outs if o.state in (SENT, sr.UNKNOWN)]
        if not open_:
            break
        for o in open_:
            o.polls += 1
            if o.state == SENT:
                try:
                    st = adapter.get_order_status(o.order_id)
                except Exception:                    # a failed read is not an answer
                    continue
                word = str((st or {}).get("status", "")).upper()
                if word in TERMINAL_STATUSES:
                    o.status, o.state = st, word
                    if not _note(journal, oel.ORDER_STATUS, venue_order_id=str(o.order_id),
                                 status=word, filled_quantity=(st or {}).get("filled_quantity"),
                                 **_keys(o)):
                        o.reasons += ("terminal ORDER_STATUS not journaled",)
                elif str((st or {}).get("lifecycle", "")) == NEVER_EXISTED:
                    # CL-1256: the venue's answer is recorded, then asked by
                    # client id; never ABSENT on this alone
                    _note(journal, oel.ORDER_STATUS, venue_order_id=str(o.order_id),
                          status=word or "NOT_FOUND", lifecycle=NEVER_EXISTED, **_keys(o))
                    o.status, o.state = st, sr.UNKNOWN
                    o.reasons += (f"venue answered no such order {o.order_id}: "
                                  "resolved by client id",)
                continue
            finder = getattr(adapter, "find_order_by_client_id", None)
            found, failed = None, finder is None
            if finder is not None:
                try:
                    found = finder(o.client_order_id)
                except Exception:
                    failed = True
            if found is None and not failed:
                empty_this_run[o.client_order_id] = True
            empties = 1 if empty_this_run.get(o.client_order_id) else 0
            _note(journal, oel.LOOKUP, outcome=("found" if found is not None else
                                                "failed" if failed else "empty"),
                  empty_runs=empties, run_id=getattr(journal, "run_id", None),
                  venue_order_id=(str(found.get("order_id")) if isinstance(found, Mapping)
                                  and found.get("order_id") else None), **_keys(o))
            res = sr.resolve(found=found, lookup_failed=failed, empty_lookups=empties,
                             now=clock(), deadline=deadline_of.get(o.client_order_id),
                             clock_verified=bool(clock_verified))
            o.resolution = res.verdict
            if res.verdict == sr.ADOPT:
                o.state, o.status = SENT, res.venue_status
                o.order_id = (res.venue_status or {}).get("order_id")
                if not _note(journal, oel.RESOLVED_ADOPTED, venue_order_id=str(o.order_id),
                             reason=res.basis, **_keys(o)):
                    o.reasons += ("RESOLVED_ADOPTED not journaled",)
            elif res.verdict == sr.ABSENT:
                o.state = sr.ABSENT
                if not _note(journal, oel.RESOLVED_ABSENT, reason=res.basis, **_keys(o)):
                    o.reasons += ("RESOLVED_ABSENT not journaled",)
        if clock() >= stop_at:
            for o in outs:
                if o.state in (SENT, sr.UNKNOWN):
                    o.reasons = o.reasons + ("unanswered at the deadline plus grace: "
                                             "the live lifecycle's poll owns it from here",)
            break
        sleep(POLL_EVERY_S)
    return outs


#: CL-1497: the sender the bar loop writes on every journal row.
SENDER = "bar_loop"
#: CL-1497: a mark whose client id has no SUBMIT_INTENT on record.
NEVER_SENT = "NEVER_SENT"


def reconcile_pending(marks: Mapping[str, str], rows: Sequence[dict], adapter, journal, *,
                      run_id: str, now: Optional[float],
                      clock_verified: bool = False) -> Dict[str, dict]:
    """F268 / CL-1497: every pending mark of the bar loop (`{holder key: client
    id}`, written before its send, CL-1249) read against the ONE order journal
    at the start of a live pass, and, where the journal cannot answer, asked
    of the venue. Returns `{holder key: {"state", "side", "filled_quantity",
    "venue_order_id", "reason"}}`; the caller books what ended
    (`scripts/loop_bars.py` `_apply_reconciled`). Before this, a mark was
    dropped only on never-sent, REFUSED or RESOLVED_ABSENT, nothing asked the
    venue again across runs, and an order the journal showed ended was never
    booked, so the strategy was held for good
    (`research/R-CL1497-bar-pending-reconcile.md`).

    In order, the first that answers:
      * no SUBMIT_INTENT for the client id: NEVER_SENT (died before the
        write-ahead intent);
      * SUBMIT_REFUSED: REFUSED; RESOLVED_ABSENT: ABSENT;
      * a terminal ORDER_STATUS on record (a crash after the poll, before the
        state save): that status and its filled quantity, nothing asked;
      * a venue order id on record (SUBMIT_ACK, RESOLVED_ADOPTED): ONE status
        read by that id; a terminal answer is journaled ORDER_STATUS and
        returned, anything else (open, a failed read, `never_existed`) is SENT
        and keeps the mark;
      * otherwise the intent is unanswered: ONE lookup by client id through
        `t2_unknown_orders.resolve_one` with this sender, CL-536's resolver,
        whose verdict is never restated here: its LOOKUP rows carry this
        pass's `run_id`, so empty lookups count once per PASS (its "separate
        ticks"); ADOPT of an order the venue already ended is journaled
        ORDER_STATUS and returned with its fill; UNKNOWN keeps the mark.

    `adapter` None asks nothing: only the journal's own answers. The journal's
    intent rows carry no engine deadline, so absence here is the confirmation
    count's, never the deadline's (slower to ABSENT, never faster). Pure of
    the clock (`now` is the caller's) and of any state file."""
    from adaptive_apex.runtime import order_event_log as oel
    from adaptive_apex.runtime import t2_unknown_orders as tuo
    by_cid: Dict[str, list] = {}
    for r in rows:
        if r.get("client_order_id"):
            by_cid.setdefault(str(r.get("client_order_id")), []).append(r)
    unanswered = {str(p.get("client_order_id")): p for p in tuo.pending(list(rows), sender=SENDER)}
    out: Dict[str, dict] = {}
    for key, cid in marks.items():
        cid = str(cid)
        mine = by_cid.get(cid, [])
        intent = next((r for r in mine if r.get("kind") == oel.SUBMIT_INTENT), None)
        side = str((intent or {}).get("side") or "").upper() or None

        def res(state, reason, **kw):
            return dict(state=state, client_order_id=cid, side=side, reason=reason, **kw)
        if intent is None:
            out[key] = res(NEVER_SENT, "no SUBMIT_INTENT on record: never sent")
            continue
        kinds = {r.get("kind") for r in mine}
        if oel.SUBMIT_REFUSED in kinds:
            out[key] = res(REFUSED, "the venue refused it (SUBMIT_REFUSED on record)")
            continue
        if oel.RESOLVED_ABSENT in kinds:
            out[key] = res(sr.ABSENT, "proven absent (RESOLVED_ABSENT on record)")
            continue
        done = next((r for r in reversed(mine) if r.get("kind") == oel.ORDER_STATUS
                     and str(r.get("status") or "").upper() in TERMINAL_STATUSES), None)
        if done is not None:
            out[key] = res(str(done.get("status")).upper(), "ended on record (ORDER_STATUS)",
                           filled_quantity=done.get("filled_quantity"),
                           venue_order_id=done.get("venue_order_id"))
            continue
        keys = dict(client_order_id=cid, symbol=intent.get("symbol"), venue=intent.get("venue"),
                    strategy_id=intent.get("strategy_id"), sender=SENDER)
        oid = next((str(r.get("order_id") or r.get("venue_order_id")) for r in reversed(mine)
                    if r.get("kind") in (oel.SUBMIT_ACK, oel.RESOLVED_ADOPTED)
                    and (r.get("order_id") or r.get("venue_order_id"))), None)
        if adapter is None:
            out[key] = res(SENT if oid else sr.UNKNOWN, "no venue to ask this pass",
                           venue_order_id=oid)
            continue
        if oid is not None:
            try:
                st = adapter.get_order_status(oid) or {}
            except Exception as e:                   # noqa: BLE001  a failed read is not an answer
                out[key] = res(SENT, f"status read failed: {type(e).__name__}", venue_order_id=oid)
                continue
            word = str(st.get("status") or "").upper()
            if word in TERMINAL_STATUSES:
                ok = _note(journal, oel.ORDER_STATUS, venue_order_id=oid, status=word,
                           filled_quantity=st.get("filled_quantity"), **keys)
                out[key] = res(word, f"venue order {oid} ended {word}"
                               + ("" if ok else "; ORDER_STATUS not journaled"),
                               filled_quantity=st.get("filled_quantity"), venue_order_id=oid)
            else:
                out[key] = res(SENT, f"venue order {oid} not ended ({word or 'no status'}"
                               + (", the venue answered no such order" if
                                  st.get("lifecycle") == NEVER_EXISTED else "") + ")",
                               venue_order_id=oid)
            continue
        p = unanswered.get(cid)
        if p is None:
            out[key] = res(sr.UNKNOWN, "answered on record without a venue order id")
            continue
        o = tuo.resolve_one(p, finder=getattr(adapter, "find_order_by_client_id", None),
                            journal=journal, run_id=run_id, now=now,
                            clock_verified=clock_verified, sender=SENDER)
        if o.holds:
            out[key] = res(sr.UNKNOWN, o.basis)
        elif o.verdict == sr.ABSENT:
            out[key] = res(sr.ABSENT, o.basis, venue_order_id=o.venue_order_id)
        else:
            found = o.found or {}
            word = str(found.get("status") or "").upper()
            if word in TERMINAL_STATUSES:
                ok = _note(journal, oel.ORDER_STATUS, venue_order_id=o.venue_order_id,
                           status=word, filled_quantity=found.get("filled_quantity"), **keys)
                out[key] = res(word, o.basis + ("" if ok else "; ORDER_STATUS not journaled"),
                               filled_quantity=found.get("filled_quantity"),
                               venue_order_id=o.venue_order_id)
            else:
                out[key] = res(SENT, o.basis, venue_order_id=o.venue_order_id)
    return out
