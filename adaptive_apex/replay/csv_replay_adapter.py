from __future__ import annotations

import csv
from pathlib import Path
from dataclasses import dataclass

from adaptive_apex.series.provenance import load_and_verify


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

    PROVENANCE IS MANDATORY (R-TB-1, 2026-08-14)
    ---------------------------------------------
    **A CSV without a `.provenance.json` sidecar cannot be replayed.** The
    sidecar declares the bar interval, the timestamp unit and the timestamp
    convention; the constructor cross-checks the declared interval against the
    file's own spacing and refuses on mismatch. Nothing is defaulted and
    nothing is inferred from the filename — `data/btc_1m_march.csv` is 4-hour
    bars whose "1m" means one month, and a filename parser would be wrong by
    240x.

    This is what lets the replay path STATE a resolution its source supports,
    which is the first of §35's two conjuncts for constructing observations at
    all. Before it, the path had no resolution to state and so mapped one
    series into two named ones — the R-BV-1 fabrication.
    """

    def __init__(
        self,
        csv_path: str,
        symbol: str | None = None,
        venue: str | None = None,
    ):
        self.csv_path = Path(csv_path)

        if not self.csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.csv_path}")

        # Raises ProvenanceAbsent / ProvenanceMalformed / ResolutionMismatch /
        # ResolutionUnverifiable. Every one of them is a refusal to replay a
        # file that cannot say what it is.
        self.provenance, self.verification = load_and_verify(self.csv_path)

        # The sidecar declares the instrument; explicit arguments still win,
        # because a caller may legitimately replay one venue's bars priced
        # against another's schedule and that is a stated choice rather than
        # a silent one.
        self.symbol = symbol or self.provenance.symbol
        self.venue = venue or self.provenance.venue

    @property
    def resolution(self) -> str:
        """The verified resolution of this source. Derived from the checked
        interval, never declared separately, so it cannot disagree with it."""
        return self.provenance.resolution

    @property
    def field_suffix(self) -> str:
        return self.provenance.field_suffix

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