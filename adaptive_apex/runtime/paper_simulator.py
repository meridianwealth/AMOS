from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class SimulatedFill:
    symbol: str
    venue: str
    side: str
    quantity: float
    price: float
    reference_price: float
    execution_bps: float
    ts: str


class PaperBrokerSimulator:
    """
    Pessimistic paper fill simulator.

    Assumptions:
    - Long-only MVP
    - Entry buy fills worse than reference price
    - Exit sell fills worse than reference price
    - fees/spread/slippage are converted into a bps execution haircut
    - output fill price already embeds the execution penalty
    """

    def __init__(
        self,
        price_field_priority: tuple[str, ...] = ("close_4h", "close"),
        default_fees_bps: float = 10.0,
        default_spread_bps: float = 8.0,
        default_slippage_bps: float = 5.0,
        buy_spread_fraction: float = 0.50,
        sell_spread_fraction: float = 0.50,
    ):
        self.price_field_priority = price_field_priority
        self.default_fees_bps = float(default_fees_bps)
        self.default_spread_bps = float(default_spread_bps)
        self.default_slippage_bps = float(default_slippage_bps)
        self.buy_spread_fraction = float(buy_spread_fraction)
        self.sell_spread_fraction = float(sell_spread_fraction)

    def simulate_entry(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        market_event: dict,
    ) -> dict:
        reference_price = self._extract_price(market_event)
        spread_bps = float(market_event.get("spread_bps", self.default_spread_bps))
        fees_bps = float(market_event.get("fees_bps", self.default_fees_bps))
        slippage_bps = float(
            market_event.get("slippage_bps", self.default_slippage_bps)
        )

        execution_bps = (
            self.buy_spread_fraction * spread_bps + fees_bps + slippage_bps
        )
        fill_price = reference_price * (1.0 + execution_bps / 10000.0)

        fill = SimulatedFill(
            symbol=symbol,
            venue=venue,
            side="BUY",
            quantity=float(quantity),
            price=float(fill_price),
            reference_price=float(reference_price),
            execution_bps=float(execution_bps),
            ts=self._extract_ts(market_event),
        )
        return fill.__dict__

    def simulate_exit(
        self,
        symbol: str,
        venue: str,
        quantity: float,
        market_event: dict,
    ) -> dict:
        reference_price = self._extract_price(market_event)
        spread_bps = float(market_event.get("spread_bps", self.default_spread_bps))
        fees_bps = float(market_event.get("fees_bps", self.default_fees_bps))
        slippage_bps = float(
            market_event.get("slippage_bps", self.default_slippage_bps)
        )

        execution_bps = (
            self.sell_spread_fraction * spread_bps + fees_bps + slippage_bps
        )
        fill_price = reference_price * (1.0 - execution_bps / 10000.0)

        fill = SimulatedFill(
            symbol=symbol,
            venue=venue,
            side="SELL",
            quantity=float(quantity),
            price=float(fill_price),
            reference_price=float(reference_price),
            execution_bps=float(execution_bps),
            ts=self._extract_ts(market_event),
        )
        return fill.__dict__

    def _extract_price(self, market_event: dict) -> float:
        for field in self.price_field_priority:
            value = market_event.get(field)
            if value is not None:
                return float(value)
        raise KeyError(
            f"Market event missing price fields. Checked: {self.price_field_priority}"
        )

    @staticmethod
    def _extract_ts(market_event: dict) -> str:
        ts = market_event.get("ts")
        if ts is None:
            raise KeyError(
                "Market event missing required 'ts' field — a fill cannot be "
                "timestamped by reading the wall clock inside the decision path."
            )
        return str(ts)