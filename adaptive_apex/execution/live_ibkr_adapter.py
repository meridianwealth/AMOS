from __future__ import annotations

from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter, IBKRConfig
from adaptive_apex.connectors.ibkr_state_provider import (
    IBKRStateProvider,
    IBKRStateConfig,
)
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase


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
        self.market.heartbeat()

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
            "liquidity_role": "maker_like",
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
                    "conid": conid,
                    "orderType": order_request.get("order_type", "MKT"),
                    "side": order_request["side"],
                    "quantity": order_request["quantity"],
                    "tif": order_request.get("tif", "DAY"),
                }
            ]
        }

        resp = self.market.place_order(account_id=account_id, order=payload)
        first = resp[0] if isinstance(resp, list) and resp else {}

        return {
            "order_id": str(first.get("order_id") or first.get("id") or "UNKNOWN"),
            "status": str(first.get("order_status") or first.get("status") or "SUBMITTED"),
            "submitted_ts": str(order_request.get("submitted_ts", "")),
            "raw": resp,
        }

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