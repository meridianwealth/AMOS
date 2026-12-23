"""THE OPERATOR DOOR, as a command (F28 / CL-1085; R-CL1085-1 part E, E1; R-CL809-3's H3 planner).
RULED: R-CL1085-1, ledger addendum 1911 ("okay accepted").

    py -3.14 scripts/operator_flatten.py flatten --venue kraken --symbol BTC-USD \
        --operator NAME --reason TEXT [--quantity Q] [--execute]
    py -3.14 scripts/operator_flatten.py validate-stop --venue kraken --symbol BTC-USD \
        --quantity Q --stop-price P

THE GAP, NAMED (R3). The H3 planner (`runtime/operator_flatten.py`) had no command: a quarantined
or halted live position had no route out but a person trading at the venue's website, unrecorded.
And the A3 switch (`config/live_stops.yaml`) needs a journaled validate-only send of the stop
order before it may be turned on, which nothing could make.

WHAT IT DOES. A SEPARATE command, never a file the running bot reads (E2 is unreachable under a
global kill, the very state H3 requires):
  * refuses unless the money path's live root is this checkout (F105), the kill switch reads
    ENGAGED for the venue and instrument, and the venue's ACCOUNT LOCK is free (no live loop
    runs; CL-122), which it holds for the whole act;
  * writes the ONE order journal (CL-524), so every act is attributable (RTS 6 Art 12(3));
  * plans through `operator_flatten.plan_operator_flatten`: journal first, a reduce-only SELL
    sized from the VENUE's own position, never more than it holds;
  * over a resting order on the symbol (the protective stop holds the balance: Kraken K7), runs
    E3's sequence (`exit_plan.plan_strategy_exit`): CANCEL, CONFIRM from the venue, then SELL;
  * without `--execute` it prints the plan and sends NOTHING.
`validate-stop` sends the class's stop order with `validate` set (Kraken parses it and places
nothing), journals the answer, and prints the journal row to cite as `validated_by` (A3).

WHAT IT DOES NOT. It never turns a switch on: that edit is Hussain's act (A3). A validate-only
send proves the venue parses the fields, not that a stop holds the balance, triggers or fills.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import exit_plan, live_stops, operator_flatten  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402

#: How long the door waits for the venue to confirm a cancel before it stops without selling.
#: Chosen a priori: the bot's own 10 s submit deadline (`submit_resolution.DEADLINE_SECONDS`)
#: three times over; past it nothing is sold over an order that may still rest.
CONFIRM_WAIT_S = 30.0
CONFIRM_POLL_S = 1.0
_ENDED = frozenset({"CANCELLED", "CANCELED", "EXPIRED", "REJECTED"})


def run_door(*, adapter, journal, symbol: str, venue: str, operator: str, reason: str,
             kill_engaged: bool, requested_quantity: Optional[float] = None, execute: bool,
             router=None, session=None, clock: Callable[[], float] = time.time,
             sleep: Callable[[float], None] = time.sleep) -> dict:
    """The door's act, given its adapter and journal. Pure of the estate's paths, so a test
    drives it with fakes. Returns what it planned and what it did."""
    positions = {str(p.get("symbol")): float(p.get("quantity", 0.0) or 0.0)
                 for p in (adapter.get_open_positions() or [])}
    plan = operator_flatten.plan_operator_flatten(
        kill_engaged=kill_engaged, operator=operator, reason=reason, symbol=symbol,
        venue_positions=positions, requested_quantity=requested_quantity)
    out: Dict = {"symbol": symbol, "venue": venue, "refused": list(plan.refused),
                 "plan": [s.kind for s in plan.steps], "resting": [], "done": [],
                 "executed": bool(execute)}
    if not plan.ok:
        return out
    resting = [o for o in (adapter.list_open_orders(symbol) or [])]
    out["resting"] = [str(o.get("order_id")) for o in resting]
    if not execute:
        return out
    step_journal, step_sell = plan.steps
    if not journal.append(oel.DECISION, event="operator_flatten", symbol=symbol, venue=venue,
                          quantity=step_sell.quantity, **step_journal.detail):
        out["refused"].append("the door's journal row could not be written: nothing was sent")
        return out
    # E3 over every resting order: cancel, then wait for the venue's confirmation
    for o in resting:
        oid = str(o.get("order_id"))
        acts = exit_plan.plan_strategy_exit(stop_state=exit_plan.RESTING, quantity=0.0,
                                            stop_client_order_id=oid)
        assert [a.kind for a in acts] == [exit_plan.CANCEL_STOP]
        journal.append(oel.CANCEL_REQUEST, venue_order_id=oid, symbol=symbol, path="OPERATOR",
                       reason=f"operator door ({operator}): cancel, confirm, then sell")
        try:
            adapter.cancel_order(oid)
        except Exception as exc:  # noqa: BLE001 - it may have filled first: confirmed below
            journal.append(oel.CANCEL_RESULT, venue_order_id=oid, path="OPERATOR",
                           outcome="REFUSED", reason=str(exc)[:160])
        deadline = clock() + CONFIRM_WAIT_S
        confirmed = None
        while clock() <= deadline:
            st = adapter.get_order_status(oid) or {}
            status = str(st.get("status") or "").upper()
            if status in _ENDED or status in ("FILLED", "CLOSED"):
                confirmed = status
                break
            sleep(CONFIRM_POLL_S)
        journal.append(oel.CANCEL_RESULT, venue_order_id=oid, path="OPERATOR",
                       outcome=confirmed or "UNCONFIRMED")
        if confirmed is None:
            out["refused"].append(f"the venue did not confirm the cancel of {oid} within "
                                  f"{CONFIRM_WAIT_S} s: nothing was sold over it")
            return out
        out["done"].append(f"cancel {oid}: {confirmed}")
    # the venue's position again: a stop that FILLED while we cancelled already sold
    positions = {str(p.get("symbol")): float(p.get("quantity", 0.0) or 0.0)
                 for p in (adapter.get_open_positions() or [])}
    qty = min(float(step_sell.quantity), positions.get(symbol, 0.0))
    if not (qty > 0):
        out["done"].append("the venue holds no position now: nothing to sell")
        return out
    if router is None:
        from adaptive_apex.execution.live_order_router import LiveOrderRouter
        router = LiveOrderRouter()
    req = router.build_exit_order(symbol, venue, qty, f"operator door: {reason}", session=session)
    from adaptive_apex.execution.venue_errors import venue_client_order_id
    cid = venue_client_order_id(f"OPERATOR|{symbol}|{operator}|{clock()}")
    req["client_order_id"] = cid
    if not journal.append(oel.SUBMIT_INTENT, client_order_id=cid, symbol=symbol, venue=venue,
                          quantity=qty, path="OPERATOR", side="SELL", operator=operator,
                          reason=reason):
        out["refused"].append("the sell's intent could not be journaled: nothing was sent")
        return out
    resp = adapter.submit_order(req)
    journal.append(oel.SUBMIT_ACK, client_order_id=cid, symbol=symbol, path="OPERATOR",
                   venue_order_id=str(resp.get("order_id")), status=str(resp.get("status")))
    out["done"].append(f"sell {qty} {symbol}: {resp.get('order_id')} {resp.get('status')}")
    return out


def validate_stop(*, adapter, journal, symbol: str, venue: str, quantity: float,
                  stop_price: float, clock: Callable[[], float] = time.time) -> dict:
    """A3's validate-only send of the class's stop order. Places nothing."""
    cls = live_stops.class_of(symbol, venue)
    from adaptive_apex.execution.venue_errors import venue_client_order_id
    cid = venue_client_order_id(f"VALIDATE-STOP|{symbol}|{clock()}")
    req = live_stops.stop_order_request(asset_class=cls, symbol=symbol, venue=venue,
                                        quantity=quantity, stop_price=stop_price,
                                        client_order_id=cid)
    req["validate"] = True
    resp = adapter.submit_order(req)
    ok = str(resp.get("status")) == "VALIDATED_NOT_SUBMITTED"
    journal.append(oel.VENUE_GUARD, event="stop_validate", client_order_id=cid, symbol=symbol,
                   venue=venue, asset_class=cls, validated=ok,
                   payload=resp.get("validated_payload"), status=str(resp.get("status")))
    return {"client_order_id": cid, "validated": ok, "status": resp.get("status"),
            "cite_as_validated_by": f"order journal VENUE_GUARD stop_validate {cid}"}


def _kill_engaged(venue: str, symbol: str) -> bool:
    """True only when the switch is READ and reads engaged; unreadable is not engaged."""
    from adaptive_apex.runtime import kill_switch as ks, money_path
    r = ks.order_reading(money_path.paths("live").kill_switch, venue=venue, instrument=symbol)
    return r.get("enabled") is False and not r.get("fail_closed") and r.get("status") != "UNREAD"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("flatten")
    f.add_argument("--venue", required=True)
    f.add_argument("--symbol", required=True)
    f.add_argument("--operator", required=True)
    f.add_argument("--reason", required=True)
    f.add_argument("--quantity", type=float)
    f.add_argument("--execute", action="store_true")
    v = sub.add_parser("validate-stop")
    v.add_argument("--venue", required=True)
    v.add_argument("--symbol", required=True)
    v.add_argument("--quantity", type=float, required=True)
    v.add_argument("--stop-price", type=float, required=True)
    a = ap.parse_args(argv)

    from datetime import datetime, timezone
    from adaptive_apex.execution.live_factory import build_configured_adapter
    from adaptive_apex.runtime import account_lock, money_path
    gate = money_path.live_root_verdict()
    if not gate.get("ok"):
        print(f"REFUSED: F105: {gate.get('reason')}")
        return 2
    lock = account_lock.AccountLock(a.venue, lock_dir=str(money_path.paths("live").lock_dir))
    try:
        lock.acquire(started=datetime.now(timezone.utc).isoformat(), entry_point="operator_flatten")
    except account_lock.AccountLockHeld as exc:
        print(f"REFUSED: a live runner holds the {a.venue} account lock (E1: the door runs with "
              f"no live loop alive): {exc}")
        return 2
    try:
        journal = oel.OrderEventLog(str(money_path.paths("live").journal), clock=time.time,
                                    run_id=f"operator-{a.cmd}-{int(time.time())}")
        adapter = build_configured_adapter(a.venue, {})
        adapter.connect()
        if a.cmd == "validate-stop":
            res = validate_stop(adapter=adapter, journal=journal, symbol=a.symbol, venue=a.venue,
                                quantity=a.quantity, stop_price=a.stop_price)
        else:
            from adaptive_apex.execution import order_session
            res = run_door(adapter=adapter, journal=journal, symbol=a.symbol, venue=a.venue,
                           operator=a.operator, reason=a.reason,
                           kill_engaged=_kill_engaged(a.venue, a.symbol),
                           requested_quantity=a.quantity, execute=a.execute,
                           session=order_session.resolve(a.symbol, a.venue,
                                                         datetime.now(timezone.utc)))
        print(json.dumps(res, indent=2, default=str))
        return 0 if not res.get("refused") else 1
    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
