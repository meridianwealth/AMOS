from __future__ import annotations

import time

from adaptive_apex.runtime.live_position_state import LivePositionState


class LiveLifecycleManager:
    def __init__(self, position: LivePositionState):
        self.position = position

    def on_entry_submitted(self, order_id: str) -> None:
        if not self.position.is_flat:
            raise RuntimeError(
                f"Cannot submit entry while state={self.position.state}"
            )

        self.position.entry_order_id = order_id
        self.position.set_state("ENTRY_SUBMITTED")

    def on_entry_filled(
        self,
        quantity: float,
        entry_price: float,
        entry_ts: float | None = None,
        stop_bps: float | None = None,
        target_bps: float | None = None,
        max_hold_seconds: float | None = None,
    ) -> None:
        if self.position.state != "ENTRY_SUBMITTED":
            raise RuntimeError(
                f"Cannot mark entry filled while state={self.position.state}"
            )

        if quantity <= 0:
            raise ValueError("Filled entry quantity must be positive")

        if entry_price <= 0:
            raise ValueError("Entry price must be positive")

        ts = entry_ts if entry_ts is not None else time.time()

        self.position.quantity = quantity
        self.position.entry_price = entry_price
        self.position.entry_ts = ts
        self.position.max_hold_seconds = max_hold_seconds

        if stop_bps is not None:
            self.position.stop_price = entry_price * (1.0 - stop_bps / 10_000.0)

        if target_bps is not None:
            self.position.target_price = entry_price * (1.0 + target_bps / 10_000.0)

        self.position.set_state("OPEN")

    def evaluate_exit(
        self,
        current_price: float,
        now_ts: float | None = None,
    ) -> dict | None:
        if self.position.state != "OPEN":
            return None

        if current_price <= 0:
            raise ValueError("Current price must be positive")

        now = now_ts if now_ts is not None else time.time()

        if (
            self.position.stop_price is not None
            and current_price <= self.position.stop_price
        ):
            return self._build_exit_intent("STOP_LOSS", current_price, now)

        if (
            self.position.target_price is not None
            and current_price >= self.position.target_price
        ):
            return self._build_exit_intent("TAKE_PROFIT", current_price, now)

        if (
            self.position.max_hold_seconds is not None
            and self.position.entry_ts is not None
            and now - self.position.entry_ts >= self.position.max_hold_seconds
        ):
            return self._build_exit_intent("TIME_EXIT", current_price, now)

        return None

    def on_exit_submitted(self, order_id: str) -> None:
        if self.position.state != "OPEN":
            raise RuntimeError(
                f"Cannot submit exit while state={self.position.state}"
            )

        self.position.exit_order_id = order_id
        self.position.set_state("EXIT_SUBMITTED")

    def on_exit_filled(self) -> None:
        if self.position.state != "EXIT_SUBMITTED":
            raise RuntimeError(
                f"Cannot close position while state={self.position.state}"
            )

        self.position.quantity = 0.0
        self.position.set_state("CLOSED")

    def mark_error(self, reason: str) -> None:
        self.position.last_error = reason
        self.position.set_state("ERROR")

    def _build_exit_intent(
        self,
        reason: str,
        current_price: float,
        now_ts: float,
    ) -> dict:
        return {
            "action": "EXIT",
            "symbol": self.position.symbol,
            "reason": reason,
            "quantity": self.position.quantity,
            "current_price": current_price,
            "ts": now_ts,
            "entry_price": self.position.entry_price,
            "entry_ts": self.position.entry_ts,
        }