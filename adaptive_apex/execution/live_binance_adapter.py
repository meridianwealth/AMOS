from __future__ import annotations

from adaptive_apex.connectors.binance_adapter import BinanceAdapter
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase


class LiveBinanceAdapter(LiveAdapterBase):
    """
    Normalized Binance live wrapper.

    Current codepack status:
    - market data available
    - live execution/state not yet wired
    """

    def __init__(self, adapter: BinanceAdapter | None = None):
        self.adapter = adapter or BinanceAdapter()

    def connect(self) -> None:
        return None

    def get_latest_market_event(self, symbol: str) -> dict:
        event = self.adapter.get_market_event(symbol)
        quote = event.get("quote", {})
        bid = quote.get("bid")
        ask = quote.get("ask")
        mid = quote.get("mid")

        spread_bps = 0.0
        if bid and ask and mid:
            spread_bps = ((ask - bid) / mid) * 10000.0

        return {
            "ts": event["ts"],
            "symbol": symbol,
            "venue": "binance",
            "liquidity_role": "maker_like",
            "close": quote.get("last"),
            "close_4h": quote.get("last"),
            "spread_bps": float(spread_bps),
            "slippage_bps": 5.0,
            "fees_bps": 10.0,
            "raw_event": event,
        }

    def get_account_snapshot(self) -> dict:
        raise NotImplementedError("Binance live account snapshot not wired yet")

    def get_open_positions(self) -> list[dict]:
        raise NotImplementedError("Binance live positions not wired yet")

    def submit_order(self, order_request: dict) -> dict:
        raise NotImplementedError("Binance live order submission not wired yet")

    def get_order_status(self, order_id: str) -> dict:
        raise NotImplementedError("Binance live order status not wired yet")

    def cancel_order(self, order_id: str) -> dict:
        raise NotImplementedError("Binance live order cancel not wired yet")

    def list_open_orders(self, symbol: str | None = None) -> list[dict]:
        raise NotImplementedError("Binance live open orders not wired yet")