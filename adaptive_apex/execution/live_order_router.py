from __future__ import annotations


class LiveOrderRouter:
    """
    Translates strategy intents into normalized adapter order requests.

    Broker-specific payload quirks should be handled in the adapter wrapper,
    not here.

    CL-479: every order carries the SESSION it belongs to, resolved by the
    caller through `execution/order_session.resolve` at the moment of sending
    (the caller owns the clock). The session is a required keyword: an order
    with no session is the broker-held fill nobody chose. A REFUSED session
    raises here, so it can never reach a venue.
    """

    @staticmethod
    def _apply_session(order: dict, session) -> dict:
        from adaptive_apex.execution.order_session import REFUSED
        if session is None or not hasattr(session, "fields"):
            raise ValueError("an order needs its session "
                             "(execution/order_session.resolve), CL-479")
        if session.session == REFUSED:
            raise ValueError(f"order session REFUSED: {session.reason}")
        order.update(session.fields())
        return order

    def build_entry_order(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        intent: dict,
        *,
        session,
    ) -> dict:
        return self._apply_session({
            "symbol": symbol,
            "venue": venue,
            "side": "BUY",
            "quantity": float(quantity),
            "order_type": "MKT",
            "intent": intent,
        }, session)

    def build_exit_order(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        reason: str,
        *,
        session,
    ) -> dict:
        return self._apply_session({
            "symbol": symbol,
            "venue": venue,
            "side": "SELL",
            "quantity": float(quantity),
            "order_type": "MKT",
            "exit_reason": reason,
        }, session)