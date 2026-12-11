from __future__ import annotations

import math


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
    def _apply_tif(order: dict, tif) -> dict:
        """F153 / CL-521 (RULED, ledger note under addendum 1065): a caller may
        name the order's time-in-force, which the venue adapter sends; a live
        sub-day order is a marketable IOC. An explicit tif never overrides a
        market-on-open session: that order exists only for the auction."""
        if tif is None:
            return order
        if order.get("tif") == "OPG":
            raise ValueError(f"tif {tif!r} refused: the session is market-on-open "
                             f"({order.get('session_reason')})")
        order["tif"] = str(tif)
        return order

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

    @staticmethod
    def _quantity(quantity) -> float:
        """F286 / CL-1357: an order size is a finite, positive number. A NaN
        live price became a NaN size that every local check passed to the
        venue (`volume: 'nan'`); the router is where both T2 and the bar loop
        build their orders, so it refuses here, before any payload."""
        try:
            q = float(quantity)
        except (TypeError, ValueError):
            raise ValueError(f"order quantity {quantity!r} is not a number")
        if not math.isfinite(q) or q <= 0.0:
            raise ValueError(
                f"order quantity {quantity!r} is not a finite positive number; "
                "nothing was built")
        return q

    def build_entry_order(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        intent: dict,
        *,
        session,
        tif=None,
    ) -> dict:
        return self._apply_tif(self._apply_session({
            "symbol": symbol,
            "venue": venue,
            "side": "BUY",
            "quantity": self._quantity(quantity),
            "order_type": "MKT",
            "intent": intent,
        }, session), tif)

    def build_exit_order(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        reason: str,
        *,
        session,
        tif=None,
    ) -> dict:
        return self._apply_tif(self._apply_session({
            "symbol": symbol,
            "venue": venue,
            "side": "SELL",
            "quantity": self._quantity(quantity),
            "order_type": "MKT",
            "exit_reason": reason,
        }, session), tif)