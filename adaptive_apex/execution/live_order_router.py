from __future__ import annotations


class LiveOrderRouter:
    """
    Translates strategy intents into normalized adapter order requests.

    Broker-specific payload quirks should be handled in the adapter wrapper,
    not here.
    """

    def build_entry_order(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        intent: dict,
    ) -> dict:
        return {
            "symbol": symbol,
            "venue": venue,
            "side": "BUY",
            "quantity": float(quantity),
            "order_type": "MKT",
            "intent": intent,
        }

    def build_exit_order(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        reason: str,
    ) -> dict:
        return {
            "symbol": symbol,
            "venue": venue,
            "side": "SELL",
            "quantity": float(quantity),
            "order_type": "MKT",
            "exit_reason": reason,
        }