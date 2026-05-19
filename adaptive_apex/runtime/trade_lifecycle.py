from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional


@dataclass(frozen=True)
class ExitDecision:
    exit: bool
    reason: str
    observed_price: float
    stop_price: Optional[float]
    target_price: Optional[float]
    horizon_expired: bool


class TradeLifecycleManager:
    """
    Long-only lifecycle logic for an open paper position.

    Owns:
    - stop-loss decision
    - take-profit decision
    - time-exit decision

    Does not own:
    - fill simulation
    - portfolio accounting
    - persistence
    """

    def __init__(self, price_field_priority: tuple[str, ...] = ("close_4h", "close")):
        self.price_field_priority = price_field_priority

    def evaluate_exit(self, position: Any, market_event: dict) -> dict:
        """
        Returns:
            {
                "exit": bool,
                "reason": str,
                "observed_price": float,
                "stop_price": float | None,
                "target_price": float | None,
                "horizon_expired": bool,
            }
        """
        observed_price = self._extract_price(market_event)
        stop_price = self._stop_price(position.entry_price, position.stop_bps)
        target_price = self._target_price(position.entry_price, position.target_bps)
        horizon_expired = self._is_horizon_expired(
            entry_ts=position.entry_ts,
            event_ts=market_event.get("ts"),
            horizon_days=position.horizon_days,
        )

        if observed_price <= stop_price:
            decision = ExitDecision(
                exit=True,
                reason="STOP_LOSS",
                observed_price=observed_price,
                stop_price=stop_price,
                target_price=target_price,
                horizon_expired=horizon_expired,
            )
            return decision.__dict__

        if observed_price >= target_price:
            decision = ExitDecision(
                exit=True,
                reason="TAKE_PROFIT",
                observed_price=observed_price,
                stop_price=stop_price,
                target_price=target_price,
                horizon_expired=horizon_expired,
            )
            return decision.__dict__

        if horizon_expired:
            decision = ExitDecision(
                exit=True,
                reason="TIME_EXIT",
                observed_price=observed_price,
                stop_price=stop_price,
                target_price=target_price,
                horizon_expired=horizon_expired,
            )
            return decision.__dict__

        decision = ExitDecision(
            exit=False,
            reason="HOLD",
            observed_price=observed_price,
            stop_price=stop_price,
            target_price=target_price,
            horizon_expired=horizon_expired,
        )
        return decision.__dict__

    def _extract_price(self, market_event: dict) -> float:
        for field in self.price_field_priority:
            value = market_event.get(field)
            if value is not None:
                return float(value)
        raise KeyError(
            f"Market event missing price fields. Checked: {self.price_field_priority}"
        )

    @staticmethod
    def _stop_price(entry_price: float, stop_bps: float) -> float:
        return float(entry_price) * (1.0 - float(stop_bps) / 10000.0)

    @staticmethod
    def _target_price(entry_price: float, target_bps: float) -> float:
        return float(entry_price) * (1.0 + float(target_bps) / 10000.0)

    def _is_horizon_expired(
        self,
        entry_ts: Optional[str],
        event_ts: Optional[str],
        horizon_days: int,
    ) -> bool:
        if not entry_ts or not event_ts:
            return False
        if horizon_days <= 0:
            return False

        entry_dt = self._parse_ts(entry_ts)
        event_dt = self._parse_ts(event_ts)
        delta_days = (event_dt - entry_dt).total_seconds() / 86400.0
        return delta_days >= float(horizon_days)

    @staticmethod
    def _parse_ts(ts: str) -> datetime:
        """
        Handles ISO timestamps like:
        - 2026-04-19T08:00:00Z
        - 2026-04-19T08:00:00+00:00
        - 2026-04-19T08:00:00
        """
        ts = ts.strip()
        if ts.endswith("Z"):
            ts = ts[:-1] + "+00:00"

        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt