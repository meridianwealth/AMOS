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
              kill_switch: Optional[Mapping], live_root: Optional[Mapping]) -> Preflight:
    """Every gate, every reason; ok only when none fails. Reads no clock."""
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
    return Preflight(not why, tuple(why))


def order_request(intent: Intent, quantity: float, session, *, router=None) -> dict:
    """The router's request for `intent`: IOC, and Kraken's engine deadline
    measured from the DECISION instant (the order cannot outlive the decision
    by more than the deadline)."""
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    router = router or LiveOrderRouter()
    if intent.kind == ENTRY:
        req = router.build_entry_order(intent.symbol, intent.venue, quantity,
                                       intent={"strategy_id": intent.strategy_id,
                                               "stage": "bar-loop", "bar_close":
                                               intent.bar_close.isoformat()},
                                       session=session, tif=ORDER_TIF)
    else:
        req = router.build_exit_order(intent.symbol, intent.venue, quantity,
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
                           bar_close=intent.bar_close.isoformat(), side=req.get("side"))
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
