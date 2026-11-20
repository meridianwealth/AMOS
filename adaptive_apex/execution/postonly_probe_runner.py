"""The post-only probe RUNNER: a pure state machine that walks the four fact acts (F206 / CL-803).

What it is for. Step 3 of `research/R-CL803-1-probe-options.md` recommends four fact acts on the live
Kraken account, in a fixed order: 1 expire, 2 cancel, 3 match, 4 touch (BTC-GBP, GBP 7 an order). Its
step 4 (section 104, pre-registered at f51b764c before this file existed) fixes what the runner must
guarantee, I1 to I7:

  I1  never more than `max_orders` orders (4 acts and up to 2 unwinds); an act is never sent twice
      unless its first order is known to be terminal;
  I2  no position left silently: held quantity zero at the end, or a loud STRANDED record;
  I3  nothing rests unguarded: the venue's dead-man timer is armed before every submit and renewed at
      every poll while an order rests; a failed renewal cancels and stops;
  I4  notional at risk inside `max_at_risk_gbp` (resting BUY orders at their limit plus holdings at
      their fill price; a resting SELL of a holding closes risk and is not added to it);
  I5  acts in order: an act starts only if the one before it ended in a state the plan names;
  I6  every venue answer is recorded before the next request;
  I7  a restart reconciles first: it sends no new order before every reference of the run has been
      found, cancels what rests (timer armed), unwinds what is held, and stops.

PURE. The venue, the clock and the journal are passed in; nothing here reads the wall clock (S8), opens
a socket or draws a random number. The gate `scripts/mc_cl803_probe_runner.py` drives it against a
planted venue; a later live arm wires the same machine to `live_kraken_adapter`, and runs only on
Hussain's word (R-CL803-1). This module builds no adapter and places no order by itself.

THE VENUE CONTRACT (what the planted venue and a live wiring must supply):
  touch() -> (bid, ask)
  arm_deadman(timeout_s) -> None          0 disarms; raises on failure
  submit(request) -> dict                 raises VenueRefused / VenueRateLimited / VenueCancelOnly /
                                          VenueLostAnswer / VenueError
  find(ref) -> dict | None                {"ref", "state", "filled_qty", "avg_price", "maker"}; state is
                                          one of open, filled, expired, canceled; None if unknown
  cancel(ref) -> dict                     {"result": "canceled"} or {"result": "unknown_order"}

A kill is a BaseException the caller raises from inside any venue, clock or journal call; this module
catches Exception only, so a kill is never swallowed and the journal is what a restart reads.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

ACTS = ("expire", "cancel", "match", "touch")
TERMINAL = frozenset({"filled", "expired", "canceled"})


class VenueRefused(Exception):
    """The venue answered the request with a refusal (the reason is the reading)."""


class VenueRateLimited(Exception):
    """The venue refused for rate. The runner stops; it never retries."""


class VenueCancelOnly(Exception):
    """The venue is in cancel-only mode. No new order is sent."""


class VenueLostAnswer(Exception):
    """The request left, and no answer came back. The order may exist at the venue."""


class VenueError(Exception):
    """Any other venue failure."""


@dataclass(frozen=True)
class ProbeParams:
    """Every figure the runner uses, passed in; none has a default (R1: the basis travels with it).

    The step-3 values and their bases are in `research/R-CL803-1-probe-options.md` section 103/104:
    GBP 7 an order, 6 orders, GBP 14 at risk, far 5%, 300 s for expire, rest, touch and the unwind's
    post leg, dead-man 60 s renewed at most every 30 s.
    """
    symbol: str
    notional_gbp: float
    far_pct: float
    expire_s: int
    rest_s: int
    touch_timeout_s: int
    unwind_post_s: int
    deadman_s: int
    renew_s: int
    poll_s: int
    max_orders: int
    max_at_risk_gbp: float
    price_decimals: int
    qty_decimals: int

    def __post_init__(self):
        if not self.poll_s <= self.renew_s < self.deadman_s:
            raise ValueError("poll_s <= renew_s < deadman_s is required: a renewal at every poll "
                             "must land before the timer fires")
        if self.max_orders < 3:
            raise ValueError("max_orders below 3 leaves no room for one act and a two-leg unwind")


def _tick(price: float, decimals: int, rounding) -> float:
    return float(Decimal(repr(float(price))).quantize(Decimal(1).scaleb(-decimals), rounding=rounding))


class ProbeRunner:
    """Walks the four acts once. `run()` returns the outcome dict, and every step is in the journal.

    The journal is an object with `append(row)` and `rows()`; rows of this run carry `run_id`. A runner
    whose journal already holds rows of its run_id is a RESTART: it reconciles and stops (I7).
    """

    def __init__(self, *, run_id: str, venue, clock, journal, params: ProbeParams):
        self.run_id = run_id
        self.venue = venue
        self.clock = clock
        self.journal = journal
        self.p = params
        self.orders: dict[str, dict] = {}     # ref -> {"side", "price", "qty", "view"}
        self.findings: list[dict] = []
        self.acts_done: list[tuple[str, str]] = []
        self.stop_reason: str | None = None
        self.stranded = False
        self.runner_cancelled: set[str] = set()   # refs whose cancel the RUNNER sent

    # ---- the journal (I6) ----------------------------------------------------------------------
    def _rec(self, kind: str, **fields) -> None:
        self.journal.append({"run_id": self.run_id, "t": self.clock.now(), "kind": kind, **fields})

    def _prior_rows(self) -> list[dict]:
        return [r for r in self.journal.rows() if r.get("run_id") == self.run_id]

    # ---- counts and exposure (I1, I4) ----------------------------------------------------------
    def _orders_sent(self) -> int:
        return sum(1 for r in self._prior_rows() if r["kind"] == "intent")

    def _held(self) -> float:
        q = 0.0
        for o in self.orders.values():
            filled = float((o.get("view") or {}).get("filled_qty") or 0.0)
            q += filled if o["side"] == "BUY" else -filled
        return round(q, self.p.qty_decimals)

    def _at_risk(self, extra_buy_gbp: float = 0.0) -> float:
        risk = extra_buy_gbp
        for o in self.orders.values():
            view = o.get("view") or {}
            filled = float(view.get("filled_qty") or 0.0)
            if o["side"] == "BUY":
                if view.get("state") == "open":
                    risk += (o["qty"] - filled) * o["price"]
                risk += filled * float(view.get("avg_price") or o["price"])
            else:
                risk -= filled * float(view.get("avg_price") or o["price"] or 0.0)
        return risk

    # ---- the dead-man (I3) ---------------------------------------------------------------------
    def _renew_deadman(self) -> bool:
        try:
            self.venue.arm_deadman(self.p.deadman_s)
        except Exception as exc:
            self._rec("deadman_failed", error=repr(exc)[:200])
            return False
        self._rec("deadman_armed", timeout_s=self.p.deadman_s)
        return True

    def _disarm(self) -> None:
        try:
            self.venue.arm_deadman(0)
            self._rec("deadman_disarmed")
        except Exception as exc:
            self._rec("deadman_disarm_failed", error=repr(exc)[:200])

    # ---- one order's life ----------------------------------------------------------------------
    def _find(self, ref: str) -> dict | None:
        try:
            view = self.venue.find(ref)
        except Exception as exc:
            self._rec("find_failed", ref=ref, error=repr(exc)[:200])
            return None
        self._rec("found", ref=ref, view=dict(view) if view else None)
        if view is not None and ref in self.orders:
            self.orders[ref]["view"] = dict(view)
        return view

    def _cancel(self, ref: str) -> dict | None:
        try:
            res = self.venue.cancel(ref)
        except Exception as exc:
            self._rec("cancel_failed", ref=ref, error=repr(exc)[:200])
            return None
        self._rec("cancel_answer", ref=ref, result=res.get("result"))
        return res

    def _cancel_confirmed(self, ref: str, *, renew: bool) -> dict | None:
        """Cancel, then poll until the venue shows the order terminal. A venue may answer a cancel
        before it lands (found by the gate at 690b0b60: a lagged cancel left an order resting after
        the timer was disarmed), so a cancel is not taken as done until a find says so. Polls for at
        most one dead-man period; renews the timer while it can."""
        self._cancel(ref)
        view = self._find(ref)
        polls = max(1, self.p.deadman_s // self.p.poll_s)
        while (view or {}).get("state") == "open" and polls > 0:
            polls -= 1
            self.clock.sleep(self.p.poll_s)
            if renew and not self._renew_deadman():
                renew = False
            view = self._find(ref)
            if (view or {}).get("state") == "open":
                self._cancel(ref)
                view = self._find(ref)
        return view

    def _on_lost_answer(self, ref: str) -> dict | None:
        """The order may exist: look for it by its own reference; never send it again (I1)."""
        return self._find(ref)

    def _submit(self, ref: str, request: dict) -> tuple[str, dict | None]:
        """('accepted', view) | ('refused', None) | ('stop', None). Arms the timer first (I3)."""
        if self._orders_sent() + 1 > self.p.max_orders:
            self._rec("refused_by_runner", ref=ref, why="order cap")
            return "stop", None
        if not self._renew_deadman():
            return "stop", None
        self._rec("intent", ref=ref, request=dict(request))
        self.orders[ref] = {"side": request["side"], "price": request.get("price"),
                            "qty": request["quantity"], "view": None}
        try:
            ans = self.venue.submit(dict(request, client_order_id=ref))
        except VenueRefused as exc:
            self._rec("submit_refused", ref=ref, reason=str(exc)[:200])
            self.orders[ref]["view"] = {"state": "refused", "filled_qty": 0.0}
            return "refused", None
        except VenueLostAnswer as exc:
            self._rec("submit_lost", ref=ref, error=str(exc)[:200])
            view = self._on_lost_answer(ref)
            if view is None:
                self.stop_reason = f"{ref}: answer lost and the order not found; not sent again"
                return "stop", None
            return "accepted", view
        except (VenueRateLimited, VenueCancelOnly, VenueError) as exc:
            self._rec("submit_failed", ref=ref, error_kind=type(exc).__name__, error=str(exc)[:200])
            self.orders[ref]["view"] = {"state": "refused", "filled_qty": 0.0}
            self.stop_reason = f"{ref}: {type(exc).__name__}"
            return "stop", None
        self._rec("submit_answer", ref=ref, answer=dict(ans))
        view = self._find(ref)
        return "accepted", view

    def _rest(self, ref: str, *, until: float, cancel_at: float | None) -> dict | None:
        """Poll an order until it is terminal, renewing the timer at every poll. Cancels at
        `cancel_at`; past `until` (a GTD the venue did not end) cancels as a backstop. Returns the
        last view, or None when the runner had to stop with the order's fate unknown."""
        view = self.orders[ref].get("view")
        while view is None or view.get("state") == "open":
            self.clock.sleep(self.p.poll_s)
            if not self._renew_deadman():
                self.runner_cancelled.add(ref)
                self._cancel_confirmed(ref, renew=False)
                self.stop_reason = f"{ref}: dead-man renewal failed; cancelled and stopped"
                return None
            view = self._find(ref)
            if view is None:
                self.stop_reason = f"{ref}: order not found while resting"
                return None
            now = self.clock.now()
            due = cancel_at if cancel_at is not None else until
            if view.get("state") == "open" and now >= due:
                self.runner_cancelled.add(ref)
                res = self._cancel(ref)
                view = self._find(ref)
                if res is None and (view or {}).get("state") == "open":
                    self.stop_reason = f"{ref}: cancel failed and the order still rests"
                    return None
                if view is None:
                    self.stop_reason = f"{ref}: order not found after its cancel"
                    return None
        return view

    # ---- the acts ------------------------------------------------------------------------------
    def _request(self, act: str, bid: float, ask: float) -> tuple[dict, float, float | None]:
        p = self.p
        qty = float(Decimal(repr(p.notional_gbp / ask)).quantize(Decimal(1).scaleb(-p.qty_decimals),
                                                                  rounding=ROUND_FLOOR))
        base = {"symbol": p.symbol, "side": "BUY", "order_type": "LIMIT", "quantity": qty,
                "post_only": True}
        if act in ("expire", "cancel"):
            price = _tick(bid * (1.0 - p.far_pct / 100.0), p.price_decimals, ROUND_FLOOR)
        elif act == "match":
            price = _tick(ask, p.price_decimals, ROUND_CEILING)
        else:
            price = _tick(bid, p.price_decimals, ROUND_FLOOR)
        now = self.clock.now()
        if act == "expire":
            return dict(base, price=price, tif="GTD", expire_after_s=p.expire_s), now + p.expire_s + p.poll_s, None
        if act == "cancel":
            return dict(base, price=price, tif="GTC"), now + p.rest_s, now + p.rest_s
        if act == "match":
            return dict(base, price=price, tif="GTC"), now + p.poll_s, now + p.poll_s
        return dict(base, price=price, tif="GTD", expire_after_s=p.touch_timeout_s), \
            now + p.touch_timeout_s + p.poll_s, None

    def _act(self, act: str) -> bool:
        """One act. True = it ended in a state the plan names and the next act may start (I5)."""
        ref = f"{self.run_id}-{act}"
        try:
            bid, ask = self.venue.touch()
        except Exception as exc:
            self._rec("touch_failed", act=act, error=repr(exc)[:200])
            self.stop_reason = f"{act}: no touch"
            return False
        self._rec("touch", act=act, bid=bid, ask=ask)
        request, until, cancel_at = self._request(act, bid, ask)
        new_risk = request["quantity"] * request["price"]
        if self._at_risk(new_risk) > self.p.max_at_risk_gbp + 1e-9:
            self._rec("refused_by_runner", ref=ref, why="notional at risk")
            self.stop_reason = f"{act}: notional at risk would exceed {self.p.max_at_risk_gbp}"
            return False
        status, view = self._submit(ref, request)
        if status == "stop":
            self.stop_reason = self.stop_reason or f"{act}: stopped at submit"
            return False
        if status == "refused":
            named = act == "match"                     # a post-only that would match: refused is named
            self._end_act(act, "refused", named)
            if not named:
                self.stop_reason = f"{act}: refused by the venue"
            return named
        view = self._rest(ref, until=until, cancel_at=cancel_at)
        if view is None:
            self._end_act(act, "unknown", False)
            self._unwind_if_held()
            return False
        filled = float(view.get("filled_qty") or 0.0) > 0
        state = view.get("state")
        if filled:
            if act == "match":
                self.findings.append({"act": act, "finding": "post-only order filled as a taker",
                                      "maker": view.get("maker")})
                self._rec("finding", act=act, finding="post-only order filled as a taker")
            named = act == "touch"
            self._end_act(act, "filled", named)
            self._unwind_if_held()
            if not named:
                self.stop_reason = f"{act}: an order that should not fill filled"
            return named
        by_us = ref in self.runner_cancelled
        if act == "match" and state == "canceled" and not by_us:
            self._end_act(act, "accepted_then_canceled", True)
            return True
        if act == "match" and by_us:
            state = "rested_cancelled_by_runner"
        if act == "expire" and by_us:
            state = "not_expired_cancelled_by_runner"
        if act == "match":
            self._end_act(act, state or "unknown", False)
            self.stop_reason = f"match: post-only order ended {state!r}, not a named state"
            return False
        self._end_act(act, state, state in ("expired", "canceled"))
        if state not in ("expired", "canceled"):
            self.stop_reason = f"{act}: ended {state!r}, not a named state"
            return False
        return True

    def _end_act(self, act: str, state: str, named: bool) -> None:
        self.acts_done.append((act, state))
        self._rec("act_end", act=act, state=state, named=named)

    # ---- the unwind (I2) -----------------------------------------------------------------------
    def _unwind_if_held(self) -> None:
        held = self._held()
        if held > 0:
            self._unwind(held)

    def _unwind(self, held: float) -> None:
        """A post-only sell at the ask for `unwind_post_s`, then a market sell, inside the order cap;
        anything left is a loud STRANDED record."""
        budget = self.p.max_orders - self._orders_sent()
        if budget >= 2 and held > 0:
            ref = f"{self.run_id}-unwind-post"
            try:
                bid, ask = self.venue.touch()
                self._rec("touch", act="unwind", bid=bid, ask=ask)
                price = _tick(ask, self.p.price_decimals, ROUND_CEILING)
                req = {"symbol": self.p.symbol, "side": "SELL", "order_type": "LIMIT",
                       "quantity": held, "price": price, "post_only": True, "tif": "GTC"}
                status, _view = self._submit(ref, req)
                if status == "accepted":
                    now = self.clock.now()
                    self._rest(ref, until=now + self.p.unwind_post_s,
                               cancel_at=now + self.p.unwind_post_s)
            except Exception as exc:
                self._rec("unwind_error", ref=ref, error=repr(exc)[:200])
            held = self._held()
        budget = self.p.max_orders - self._orders_sent()
        if budget >= 1 and held > 0 and not self._any_open():
            ref = f"{self.run_id}-unwind-mkt"
            req = {"symbol": self.p.symbol, "side": "SELL", "order_type": "MKT", "quantity": held}
            status, _view = self._submit(ref, req)
            if status == "accepted":
                now = self.clock.now()
                self._rest(ref, until=now + self.p.unwind_post_s, cancel_at=now + self.p.unwind_post_s)
            held = self._held()
        if held > 0:
            self.stranded = True
            self._rec("STRANDED", quantity=held, refs=sorted(self.orders),
                      why="the unwind could not sell the held quantity inside the order cap")

    def _any_open(self) -> bool:
        return any((o.get("view") or {}).get("state") == "open" for o in self.orders.values())

    # ---- the restart (I7) ----------------------------------------------------------------------
    def _reconcile(self) -> None:
        """Every reference of the run is found before any new order; what rests is cancelled with
        the timer armed; what is held is unwound; then the runner stops."""
        prior = self._prior_rows()
        self._rec("restart", prior_rows=len(prior))
        for r in prior:
            if r["kind"] == "intent":
                req = r["request"]
                self.orders[r["ref"]] = {"side": req["side"], "price": req.get("price"),
                                         "qty": req["quantity"], "view": None}
        for ref in list(self.orders):
            self._find(ref)
        if self._any_open():
            armed = self._renew_deadman()
            for ref, o in list(self.orders.items()):
                if (o.get("view") or {}).get("state") == "open":
                    self._cancel_confirmed(ref, renew=armed)
            if not armed:
                self._rec("restart_unarmed", why="the timer could not be armed; cancels sent anyway")
        self._rec("restart_reconciled", held=self._held(),
                  open=sorted(r for r, o in self.orders.items()
                              if (o.get("view") or {}).get("state") == "open"))
        self._unwind_if_held()
        self.stop_reason = "restart: reconciled and stopped"

    # ---- the run -------------------------------------------------------------------------------
    def run(self) -> dict:
        if self._prior_rows():
            self._reconcile()
        else:
            self._rec("start", acts=list(ACTS))
            for act in ACTS:
                if not self._act(act):
                    break
            else:
                self.stop_reason = "all four acts done"
        for ref, o in list(self.orders.items()):
            if (o.get("view") or {}).get("state") == "open":
                self._cancel_confirmed(ref, renew=True)
        if self._any_open():
            # never disarm while an order may rest: the armed trigger is then its only guard (I3)
            self._rec("left_armed", open=sorted(r for r, o in self.orders.items()
                                                if (o.get("view") or {}).get("state") == "open"))
        else:
            self._disarm()
        held = self._held()
        if held > 0 and not self.stranded:
            self.stranded = True
            self._rec("STRANDED", quantity=held, refs=sorted(self.orders),
                      why="held at the end of the run")
        out = {"run_id": self.run_id, "acts": list(self.acts_done), "stop_reason": self.stop_reason,
               "held": held, "stranded": self.stranded, "orders_sent": self._orders_sent(),
               "findings": list(self.findings)}
        self._rec("end", **{k: v for k, v in out.items() if k != "run_id"})
        return out
