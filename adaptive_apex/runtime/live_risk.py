from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LiveRiskDecision:
    allowed: bool
    reason: str


class LiveRiskManager:
    def __init__(
        self,
        live_enabled: bool = False,
        max_position_size: float = 1.0,
        max_open_orders: int = 1,
        max_daily_loss_quote: float = 50.0,
        kill_switch: bool = False,
    ):
        self.live_enabled = bool(live_enabled)
        self.max_position_size = float(max_position_size)
        self.max_open_orders = int(max_open_orders)
        self.max_daily_loss_quote = float(max_daily_loss_quote)
        self.kill_switch = bool(kill_switch)

    def pre_submit_check(
        self,
        requested_quantity: float,
        open_order_count: int,
        daily_realized_pnl_quote: float,
        has_open_position: bool,
    ) -> LiveRiskDecision:
        if not self.live_enabled:
            return LiveRiskDecision(False, "LIVE_DISABLED")

        if self.kill_switch:
            return LiveRiskDecision(False, "KILL_SWITCH_ACTIVE")

        if has_open_position:
            return LiveRiskDecision(False, "POSITION_ALREADY_OPEN")

        if requested_quantity > self.max_position_size:
            return LiveRiskDecision(False, "POSITION_SIZE_TOO_LARGE")

        if open_order_count >= self.max_open_orders:
            return LiveRiskDecision(False, "TOO_MANY_OPEN_ORDERS")

        if daily_realized_pnl_quote <= -abs(self.max_daily_loss_quote):
            return LiveRiskDecision(False, "DAILY_LOSS_LIMIT_HIT")

        return LiveRiskDecision(True, "OK")