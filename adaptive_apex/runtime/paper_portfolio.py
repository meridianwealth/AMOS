from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Lot:
    quantity: float
    price: float
    ts: str


class PaperPortfolio:
    """
    FIFO long-only paper portfolio.

    Owns:
    - buy fill accounting
    - sell fill accounting
    - realized PnL
    - per-symbol inventory lots

    Does not own:
    - trade permissioning
    - lifecycle decisions
    - open-position operational state
    """

    def __init__(self):
        self._lots: dict[str, list[Lot]] = {}
        self._realized_pnl: float = 0.0
        self._realized_trades: list[dict] = []

    def on_buy_fill(self, symbol: str, quantity: float, price: float, ts: str) -> None:
        if quantity <= 0:
            raise ValueError("Buy quantity must be positive.")
        if price <= 0:
            raise ValueError("Buy price must be positive.")

        self._lots.setdefault(symbol, []).append(
            Lot(quantity=float(quantity), price=float(price), ts=str(ts))
        )

    def on_sell_fill(
        self,
        symbol: str,
        quantity: float,
        price: float,
        ts: str,
    ) -> dict:
        if quantity <= 0:
            raise ValueError("Sell quantity must be positive.")
        if price <= 0:
            raise ValueError("Sell price must be positive.")

        open_qty = self.open_quantity(symbol)
        if quantity > open_qty + 1e-12:
            raise ValueError(
                f"Cannot sell {quantity} units of {symbol}; only {open_qty} open."
            )

        remaining = float(quantity)
        lots = self._lots.get(symbol, [])

        matched_qty = 0.0
        matched_cost = 0.0
        realized_pnl = 0.0
        entry_ts_first: Optional[str] = None

        while remaining > 1e-12 and lots:
            lot = lots[0]
            take_qty = min(remaining, lot.quantity)

            if entry_ts_first is None:
                entry_ts_first = lot.ts

            matched_qty += take_qty
            matched_cost += take_qty * lot.price
            realized_pnl += take_qty * (float(price) - lot.price)

            lot.quantity -= take_qty
            remaining -= take_qty

            if lot.quantity <= 1e-12:
                lots.pop(0)

        if not lots:
            self._lots.pop(symbol, None)

        avg_entry_price = matched_cost / matched_qty if matched_qty > 0 else 0.0
        pnl_bps = (
            ((float(price) / avg_entry_price) - 1.0) * 10000.0
            if avg_entry_price > 0
            else 0.0
        )

        realized_trade = {
            "symbol": symbol,
            "entry_ts": entry_ts_first,
            "exit_ts": str(ts),
            "quantity": matched_qty,
            "avg_entry_price": avg_entry_price,
            "exit_price": float(price),
            "realized_pnl_quote": realized_pnl,
            "realized_pnl_bps": pnl_bps,
        }

        self._realized_pnl += realized_pnl
        self._realized_trades.append(realized_trade)
        return realized_trade

    def open_quantity(self, symbol: str) -> float:
        return sum(lot.quantity for lot in self._lots.get(symbol, []))

    def average_entry_price(self, symbol: str) -> Optional[float]:
        lots = self._lots.get(symbol, [])
        if not lots:
            return None

        total_qty = sum(lot.quantity for lot in lots)
        if total_qty <= 0:
            return None

        total_cost = sum(lot.quantity * lot.price for lot in lots)
        return total_cost / total_qty

    def has_open_position(self, symbol: str) -> bool:
        return self.open_quantity(symbol) > 1e-12

    def realized_pnl(self) -> float:
        return self._realized_pnl

    def realized_trades(self) -> list[dict]:
        return list(self._realized_trades)

    def snapshot(self) -> dict:
        positions = {}
        for symbol, lots in self._lots.items():
            qty = sum(lot.quantity for lot in lots)
            if qty <= 1e-12:
                continue
            avg_px = sum(lot.quantity * lot.price for lot in lots) / qty
            positions[symbol] = {
                "quantity": qty,
                "avg_entry_price": avg_px,
                "lots": [
                    {
                        "quantity": lot.quantity,
                        "price": lot.price,
                        "ts": lot.ts,
                    }
                    for lot in lots
                ],
            }

        return {
            "open_positions": positions,
            "realized_pnl_quote": self._realized_pnl,
            "realized_trade_count": len(self._realized_trades),
        }