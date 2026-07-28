from __future__ import annotations

import csv
from pathlib import Path
from dataclasses import dataclass


@dataclass
class ReplayMarketEvent:
    symbol: str
    venue: str
    ts: float
    open: float
    high: float
    low: float
    close: float
    volume: float
    price: float


class CSVReplayAdapter:
    """
    Reads historical OHLCV bars from CSV and emits one market event at a time.

    Expected CSV columns:
    ts, open, high, low, close, volume

    Optional columns:
    symbol, venue

    `venue` is the venue whose measured cost schedule the replay is priced
    against, and it must be one the cost registry has a schedule for. It
    defaulted to "replay" — not a venue, and so it fell through FeeEngine to
    the `paper_default` 10bps maker row, pricing every replayed decision at
    20bps round trip against a measured 80. That was R-002 living in the
    backtest path; the default is now Apex's one validated venue.
    """

    def __init__(
        self,
        csv_path: str,
        symbol: str = "BTC-USD",
        venue: str = "kraken",
    ):
        self.csv_path = Path(csv_path)
        self.symbol = symbol
        self.venue = venue

        if not self.csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.csv_path}")

    def iter_market_events(self):
        # utf-8-sig handles BOM issues from Windows/PowerShell
        with self.csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)

            required = {"ts", "open", "high", "low", "close", "volume"}

            # Clean header names (strip whitespace)
            fieldnames = {
                str(name).strip()
                for name in (reader.fieldnames or [])
            }

            missing = required - fieldnames

            if missing:
                raise RuntimeError(
                    f"CSV missing required columns: {sorted(missing)}. "
                    f"Found columns: {sorted(fieldnames)}"
                )

            for row in reader:
                # Clean row keys
                row = {
                    str(k).strip(): v
                    for k, v in row.items()
                }

                symbol = row.get("symbol") or self.symbol
                venue = row.get("venue") or self.venue

                close = float(row["close"])

                yield ReplayMarketEvent(
                    symbol=symbol,
                    venue=venue,
                    ts=float(row["ts"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=close,
                    volume=float(row["volume"]),
                    price=close,
                )