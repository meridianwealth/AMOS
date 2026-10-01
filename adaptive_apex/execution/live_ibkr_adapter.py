from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter, IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import (
    IBKRStateProvider,
    IBKRStateConfig,
)
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase

# interval_minutes -> IBKR's own bar-size string, per its Web API docs
# (verified 2026-07-31, not yet exercised against a live gateway). Only the
# sizes actually needed anywhere in this codebase are mapped; an unmapped
# interval raises rather than silently guessing a nearest bar size.
_IBKR_BAR_SIZES = {
    1: "1min", 5: "5min", 15: "15min", 30: "30min",
    60: "1h", 240: "4h", 1440: "1d",
}


@dataclass
class IBKRBar:
    ts: float
    open: float
    high: float
    low: float
    close: float
    volume: float


class LiveIBKRAdapter(LiveAdapterBase):
    """
    Normalized live wrapper around the existing IBKR market + state pieces.

    Note:
    This is only as complete as the underlying IBKRStateProvider implementation.
    If positions/orders/account methods are still TODO underneath, those gaps
    will still remain here.
    """

    def __init__(
        self,
        market_cfg: IBKRConfig,
        state_cfg: IBKRStateConfig,
        symbol_to_conid: dict[str, str] | None = None,
    ):
        self.market = IBKRAdapter(market_cfg)
        self.state = IBKRStateProvider(state_cfg)
        self.symbol_to_conid = symbol_to_conid or {}

    def connect(self) -> None:
        self.market.tickle()
        if not self.market.is_authenticated():
            raise RuntimeError("IBKR not authenticated")

    def keepalive(self, force: bool = False) -> bool:
        """Keep the IBKR session alive; returns whether it actually tickled.

        The iserver session lapses when idle, and `connect()`'s single
        tickle does not hold it open (STRATEGY_HISTORY.md §32). Call this
        inside any loop that waits — fill polling especially, where a lapse
        between a filled buy and its liquidating sell would strand a real
        position. Cheap when the interval has not elapsed.
        """
        return self.market.keepalive(force=force)

    def is_session_live(self) -> bool:
        """Cheap, non-mutating truth check: is the trading session actually
        authenticated right now? `keepalive()` keeps a live session alive;
        it cannot resurrect a dead one, and this distinguishes the two."""
        return self.market.is_authenticated()

    def get_latest_market_event(self, symbol: str) -> dict:
        conid = self.symbol_to_conid.get(symbol)
        if not conid:
            raise ValueError(f"No IBKR conid configured for symbol={symbol}")

        event = self.market.get_market_event(symbol=symbol, conid=conid)
        quote = event.get("quote", {})
        last = quote.get("last")

        # 2026-09-17 (addendum 291): bid/ask at the TOP LEVEL, which is the
        # contract execution_probe._quote reads — before this they lived only
        # under raw_event.quote and the SGLN dry run refused with
        # NO_TWO_SIDED_QUOTE against a live two-sided book. quote_mode is
        # IBKR field 6509 ("R" real-time, "D" delayed...), so a record can
        # say what its reference quote was.
        raw = event.get("raw_snapshot") or {}
        return {
            "ts": event["ts"],
            "symbol": symbol,
            "venue": "ibkr",
            "liquidity_role": "taker",
            "bid": quote.get("bid"),
            "ask": quote.get("ask"),
            "quote_mode": raw.get("6509"),
            "close": last,
            "close_4h": last,
            "spread_bps": float(event.get("spread_bps", 0.0) or 0.0),
            "slippage_bps": 5.0,
            "fees_bps": 5.0,
            "raw_event": event,
        }

    def get_account_snapshot(self) -> dict:
        state = self.state.get_broker_state()
        return state.get("account", {})

    def get_open_positions(self) -> list[dict]:
        state = self.state.get_broker_state()
        return state.get("positions", [])

    def submit_order(self, order_request: dict) -> dict:
        account_id = self.state.cfg.account_id
        if not account_id:
            raise ValueError("IBKR account_id is required for order submission")

        # 2026-09-17 (addendum 291): the probe submits by SYMBOL, as every
        # caller of this adapter does; resolve it through the same map the
        # quote path uses. Before this, a probe leg raised here and never
        # reached IBKR (safe, and useless).
        conid = order_request.get("conid") or self.symbol_to_conid.get(
            str(order_request.get("symbol", "")))
        if not conid:
            raise ValueError("IBKR order_request requires conid (or a symbol "
                             "present in symbol_to_conid)")

        payload = {
            "orders": [
                {
                    "conid": int(conid),
                    "orderType": order_request.get("order_type", "MKT"),
                    "side": order_request["side"],
                    "quantity": order_request["quantity"],
                    "tif": order_request.get("tif", "DAY"),
                }
            ]
        }

        resp = self.market.place_order(account_id=account_id, order=payload)
        resp = self._resolve_order_confirmations(resp)
        first = resp[0] if isinstance(resp, list) and resp else {}
        order_id = str(first.get("order_id") or first.get("id") or "UNKNOWN")
        out = {
            "order_id": order_id,
            "status": str(first.get("order_status") or first.get("status") or "SUBMITTED"),
            "submitted_ts": str(order_request.get("submitted_ts", "")),
            "filled": False,
            "avg_fill_price": None,
            "fill_ts": "",
            "raw": resp,
        }
        # 2026-09-17 (addendum 291): the probe's contract is `filled` +
        # `avg_fill_price`. Before this, submit returned only an id and a
        # status word, so a FILLED buy read as "did not fill" and the probe
        # would have stopped with a real position open and no sell. Poll the
        # order's own status for a bounded time; a MKT order in a live book
        # fills in seconds, and an unfilled one is reported as such - never
        # assumed either way.
        # Opt-in: only a caller that asked (the probe) waits; every other
        # caller keeps the immediate acknowledgement it was built against.
        if order_id != "UNKNOWN" and order_request.get("await_fill"):
            out.update(self._await_fill(order_id, wait_s=float(
                order_request.get("fill_wait_s", 20.0))))
        return out

    def _await_fill(self, order_id: str, wait_s: float = 20.0) -> dict:
        """Poll GET /iserver/account/order/status/{id}, falling back to the
        account's order list, until the order reports Filled or the wait
        elapses. Prices come back as strings in the listing's quote unit
        (GBX for LSE), which is what the probe expects."""
        import time as _time
        deadline = _time.time() + wait_s
        last: dict = {}
        while True:
            row = self._order_status_row(order_id)
            if row:
                last = row
                status = str(row.get("order_status") or row.get("status") or "")
                px = (row.get("average_price") or row.get("avgPrice")
                      or row.get("avg_price"))
                try:
                    px = float(str(px).replace(",", "")) if px not in (None, "") else None
                except ValueError:
                    px = None
                if status.lower() == "filled" and px:
                    return {"filled": True, "avg_fill_price": px, "status": status,
                            "fill_ts": str(row.get("last_execution_time_r")
                                           or row.get("lastExecutionTime_r")
                                           or row.get("lastExecutionTime") or "")}
                if status.lower() in ("cancelled", "inactive", "rejected"):
                    return {"filled": False, "avg_fill_price": None, "status": status}
            if _time.time() >= deadline:
                return {"filled": False, "avg_fill_price": None,
                        "status": str(last.get("order_status") or last.get("status")
                                      or "UNFILLED_AFTER_WAIT")}
            _time.sleep(1.0)

    def _lookup_order(self, order_id: str) -> tuple:
        """`(row, outcome)` where outcome is `found`, `absent` or
        `lookup_failed: <reason>`.

        `Y01 CP-ORDSTATUS` (2026-10-01, addendum 473). **The three states the
        row names are only distinguishable if the failure is not thrown away**,
        and `_order_status_row` used to throw it away: a bare
        `except Exception: pass` made a timed-out request return `{}`, the
        same value as a successful request that found nothing. Nothing
        downstream could recover that, which is why `get_order_status` could
        not tell never-existed from lookup-failed however it was written.

        A 404 is the venue ANSWERING — it is `absent`, not a failure. Any other
        non-200, and any exception, is `lookup_failed` and carries its reason.
        """
        sess = self.state.s
        try:
            r = sess.get(
                self.state._url(f"/v1/api/iserver/account/order/status/{order_id}"),
                timeout=self.state.cfg.timeout_s)
        except Exception as exc:                  # noqa: BLE001 — reported, not swallowed
            return {}, f"lookup_failed: {type(exc).__name__}: {str(exc)[:120]}"
        if r.status_code == 200:
            try:
                j = r.json()
            except Exception as exc:              # noqa: BLE001
                return {}, f"lookup_failed: unparseable body: {type(exc).__name__}"
            if isinstance(j, dict) and j:
                return j, "found"
        elif r.status_code != 404:
            return {}, f"lookup_failed: HTTP {r.status_code}"

        try:
            open_orders = self.list_open_orders()
        except Exception as exc:                  # noqa: BLE001
            return {}, (f"lookup_failed: open-order list unavailable: "
                        f"{type(exc).__name__}")
        for o in open_orders:
            oid = str(o.get("orderId") or o.get("order_id") or o.get("id") or "")
            if oid == str(order_id):
                return o, "found"
        return {}, "absent"

    def _order_status_row(self, order_id: str) -> dict:
        """The row alone, empty when it cannot be had.

        Kept EXACTLY as it behaved before `Y01`: `_await_fill` polls this in a
        loop and must keep polling through a transient failure, so collapsing
        `absent` and `lookup_failed` to `{}` is correct HERE and wrong in
        `get_order_status`. The distinction lives in `_lookup_order`.
        """
        row, _outcome = self._lookup_order(order_id)
        return row

    def _resolve_order_confirmations(self, resp, max_replies: int = 5):
        """IBKR's place-order response can come back as one or more
        confirmation questions (each item carrying `id`/`message` rather
        than `order_id`) instead of an immediate acknowledgement - e.g. a
        first-time order or a risk/size warning. Each must be answered via
        `/iserver/reply/{id}` before the order is actually working. Not
        handling this silently stalls every real order behind an
        unconfirmed question; bounded (max_replies) so a malformed loop of
        questions cannot hang here indefinitely.
        """
        items = resp if isinstance(resp, list) else [resp]
        for _ in range(max_replies):
            pending = [item for item in items
                       if isinstance(item, dict) and item.get("id") and "order_id" not in item
                       and "orderId" not in item]
            if not pending:
                return items
            for item in pending:
                items = self.market.reply(reply_id=str(item["id"]), confirmed=True)
                if not isinstance(items, list):
                    items = [items]
        raise RuntimeError(
            f"IBKR order confirmation did not resolve after {max_replies} replies - "
            "possible malformed or unbounded confirmation loop"
        )

    def get_ohlc_bars(self, symbol: str, interval_minutes: int) -> list:
        conid = self.symbol_to_conid.get(symbol)
        if not conid:
            raise ValueError(f"No IBKR conid configured for symbol={symbol}")

        bar_size = _IBKR_BAR_SIZES.get(interval_minutes)
        if bar_size is None:
            raise ValueError(
                f"Unsupported interval_minutes={interval_minutes} for IBKR - "
                f"no mapped bar size (supported: {sorted(_IBKR_BAR_SIZES)})"
            )

        payload = self.market.history(conid=conid, bar=bar_size)
        rows = payload.get("data") if isinstance(payload, dict) else None
        if not rows:
            raise RuntimeError(f"IBKR history returned no rows for {symbol}")

        bars = []
        for row in rows:
            bars.append(IBKRBar(
                ts=float(row["t"]),
                open=float(row["o"]),
                high=float(row["h"]),
                low=float(row["l"]),
                close=float(row["c"]),
                volume=float(row["v"]),
            ))
        return bars

    def smoke_test(self) -> None:
        """Cheap connectivity+auth check - the same tickle/auth-status calls
        `connect()` makes, exposed as its own method so it can be run before
        a real backtest/order without the side effect of a full connect
        (mirrors EodhdAdapter.smoke_test's role)."""
        self.market.tickle()
        if not self.market.is_authenticated():
            raise RuntimeError("IBKR not authenticated")

    #: Statuses after which an IBKR order will never trade again. Lower-cased
    #: at the comparison because the venue is not consistent about case.
    TERMINAL_ORDER_STATUSES = frozenset({
        "filled", "cancelled", "apicancelled", "inactive", "rejected",
    })

    def get_order_status(self, order_id: str) -> dict:
        """`Y01 CP-ORDSTATUS` (2026-10-01, addendum 473) — THREE
        DISTINGUISHABLE STATES, where there was one.

        ~~Searched `list_open_orders()` only, so a FILLED or CANCELLED order
        could never be found and always returned UNKNOWN.~~

        `lifecycle` is the field to branch on, and it answers the question a
        caller actually has — should I retry?

              live           the venue holds it and it may still trade
              terminal       it will never trade again; `status` says which
              never_existed  the venue ANSWERED and has no such order
              lookup_failed  the question could not be asked; `reason` says why

        **`never_existed` and `lookup_failed` are the pair that used to be the
        same value**, and they call for opposite actions: the first means stop
        and look upstream, the second means ask again. `status` keeps the old
        string shape for any caller reading it, and is `NOT_FOUND` or
        `LOOKUP_FAILED` rather than `UNKNOWN` so a stale consumer fails loudly
        instead of silently treating a terminal order as missing.
        """
        row, outcome = self._lookup_order(order_id)
        if outcome == "found":
            status = str(row.get("order_status") or row.get("status") or "").strip()
            out = dict(row)
            out["order_id"] = str(order_id)
            out["status"] = status or "UNKNOWN"
            out["lifecycle"] = (
                "terminal" if status.lower() in self.TERMINAL_ORDER_STATUSES
                else "live" if status else "unknown")
            return out
        if outcome == "absent":
            return {"order_id": str(order_id), "status": "NOT_FOUND",
                    "lifecycle": "never_existed",
                    "reason": "the venue answered and holds no such order"}
        return {"order_id": str(order_id), "status": "LOOKUP_FAILED",
                "lifecycle": "lookup_failed", "reason": outcome}

    def cancel_order(self, order_id: str) -> dict:
        return self.state.cancel_order(str(order_id))

    def list_open_orders(self, symbol: str | None = None) -> list[dict]:
        state = self.state.get_broker_state()
        orders = state.get("orders", [])
        if symbol is None:
            return orders
        return [o for o in orders if str(o.get("symbol")) == str(symbol)]