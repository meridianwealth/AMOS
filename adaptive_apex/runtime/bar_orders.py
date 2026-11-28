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
                "polls": self.polls, "resolution": self.resolution, "tif": ORDER_TIF}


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


def send_all_then_poll(requests: Sequence[tuple], adapter, journal, *,
                       clock: Callable[[], float], sleep: Callable[[float], None],
                       client_id_of: Callable[[Intent], str]) -> List[OrderOutcome]:
    """Send every (intent, request) first, then poll the sent ones together.

    The intent is journaled BEFORE its send; an unwritable intent refuses that
    order. A send that raises leaves the order UNKNOWN and it is resolved by
    client id through `submit_resolution`, never re-sent. Polling stops for an
    order at its first terminal answer, and for all at the latest deadline plus
    `submit_resolution.GRACE_SECONDS`."""
    from adaptive_apex.runtime import order_event_log as oel
    outs: List[OrderOutcome] = []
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
        try:
            ack = adapter.submit_order(req)
            oid = (ack or {}).get("order_id")
            journal.append(oel.SUBMIT_ACK, client_order_id=cid, order_id=oid, sender="bar_loop")
            outs.append(OrderOutcome(intent, SENT, cid, oid))
        except Exception as e:                       # the answer is lost: UNKNOWN
            journal.append(oel.SUBMIT_UNKNOWN, client_order_id=cid, sender="bar_loop",
                           error=f"{type(e).__name__}: {str(e)[:120]}")
            outs.append(OrderOutcome(intent, sr.UNKNOWN, cid,
                                     reasons=(f"submit answer lost: {type(e).__name__}",)))
    deadline = max([o.intent.decided.timestamp() + DEADLINE_SECONDS for o in outs] or [0.0])
    stop_at = deadline + sr.GRACE_SECONDS
    empties: Dict[str, int] = {}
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
                if str((st or {}).get("status", "")).upper() in {"FILLED", "CLOSED", "CANCELED",
                                                                  "CANCELLED", "EXPIRED", "REJECTED"}:
                    o.status, o.state = st, str(st.get("status")).upper()
                continue
            finder = getattr(adapter, "find_order_by_client_id", None)
            found, failed = None, finder is None
            if finder is not None:
                try:
                    found = finder(o.client_order_id)
                except Exception:
                    failed = True
            if found is None and not failed:
                empties[o.client_order_id] = empties.get(o.client_order_id, 0) + 1
            res = sr.resolve(found=found, lookup_failed=failed,
                             empty_lookups=empties.get(o.client_order_id, 0), now=clock(),
                             deadline=o.intent.decided.timestamp() + DEADLINE_SECONDS,
                             clock_verified=True)
            o.resolution = res.verdict
            if res.verdict == sr.ADOPT:
                o.state, o.status = SENT, res.venue_status
                o.order_id = (res.venue_status or {}).get("order_id")
            elif res.verdict == sr.ABSENT:
                o.state = sr.ABSENT
        if clock() >= stop_at:
            for o in outs:
                if o.state in (SENT, sr.UNKNOWN):
                    o.reasons = o.reasons + ("unanswered at the deadline plus grace: "
                                             "the live lifecycle's poll owns it from here",)
            break
        sleep(POLL_EVERY_S)
    return outs
