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

def load_trusted_bars(path: Path):
    """Bars a fitting run may consume, and the record of what was withheld.

    R-TB-4: *"Bars beyond it are declared incomplete and must not be consumed:
    excluded from replay windows and from fitting, with the exclusion visible
    rather than silent."* `load_bars` above reads the whole file and is
    correct for that job — verification and inspection both need every bar,
    and the spacing cross-check in particular MUST see the incomplete tail
    because its spacing is perfectly valid.

    **The exclusion is RETURNED, not applied silently.** A caller receives
    `(bars, exclusion)` and cannot obtain the bars without also receiving the
    record, so "bars were dropped" is impossible to miss by not looking.

    Returning a tuple rather than a shorter list is the whole point: a fitting
    run that called `load_bars` and got 1237 back where the file holds 1238
    would have no way to tell a deliberate exclusion from a truncated file.
    """
    from adaptive_apex.series.provenance import load_provenance, trusted_prefix

    provenance = load_provenance(path)
    return trusted_prefix(
        load_bars(path), provenance,
        reason="incomplete tail declared by the series' own sidecar")
