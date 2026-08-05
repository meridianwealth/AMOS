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

        return {
            "ts": event["ts"],
            "symbol": symbol,
            "venue": "ibkr",
            "liquidity_role": "taker",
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

        conid = order_request.get("conid")
        if not conid:
            raise ValueError("IBKR order_request requires conid")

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

        return {
            "order_id": str(first.get("order_id") or first.get("id") or "UNKNOWN"),
            "status": str(first.get("order_status") or first.get("status") or "SUBMITTED"),
            "submitted_ts": str(order_request.get("submitted_ts", "")),
            "raw": resp,
        }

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

    def get_order_status(self, order_id: str) -> dict:
        orders = self.list_open_orders()
        for order in orders:
            oid = str(order.get("order_id") or order.get("id") or "")
            if oid == str(order_id):
                return order
        return {"order_id": str(order_id), "status": "UNKNOWN"}

    def cancel_order(self, order_id: str) -> dict:
        return self.state.cancel_order(str(order_id))

    def list_open_orders(self, symbol: str | None = None) -> list[dict]:
        state = self.state.get_broker_state()
        orders = state.get("orders", [])
        if symbol is None:
            return orders
        return [o for o in orders if str(o.get("symbol")) == str(symbol)]