"""
adaptive_apex/research/bar_io.py

Shared persistence for Bar lists in JSONL format.
Used by any research script that reads or writes cached OHLCV bars.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from adaptive_apex.research.bar_data import Bar


def save_bars(bars: list[Bar], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for bar in bars:
            f.write(json.dumps({
                "ts": bar.ts.isoformat(),
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }) + "\n")


def load_bars(path: Path) -> list[Bar]:
    bars: list[Bar] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            bars.append(Bar(
                ts=datetime.fromisoformat(row["ts"]),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row["volume"]),
            ))
    return bars