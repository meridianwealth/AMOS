from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


VALID_STATES = {
    "FLAT",
    "ENTRY_SUBMITTED",
    "OPEN",
    "EXIT_SUBMITTED",
    "CLOSED",
    "ERROR",
}


@dataclass
class LivePositionState:
    symbol: str
    state: str = "FLAT"

    entry_order_id: str | None = None
    exit_order_id: str | None = None

    quantity: float = 0.0
    entry_price: float | None = None
    entry_ts: float | None = None

    stop_price: float | None = None
    target_price: float | None = None
    max_hold_seconds: float | None = None

    last_error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def set_state(self, new_state: str) -> None:
        if new_state not in VALID_STATES:
            raise ValueError(f"Invalid live position state: {new_state}")
        self.state = new_state

    @property
    def is_flat(self) -> bool:
        return self.state in {"FLAT", "CLOSED"}

    @property
    def is_open(self) -> bool:
        return self.state == "OPEN"

    @property
    def exit_pending(self) -> bool:
        return self.state == "EXIT_SUBMITTED"