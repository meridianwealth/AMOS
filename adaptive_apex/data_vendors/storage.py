"""
CSV storage layer for canonical market data.

Two files per (vendor, symbol) — `<symbol>_bars.csv` and
`<symbol>_actions.csv` — rather than one shape, because `CanonicalBar` (a
daily record) and `CorporateAction` (a dated event) are genuinely distinct
things; forcing them into one row would leave two empty columns on every
non-action day. Deliberately separate from the existing `data/*.csv`
convention (`BTCUSDT_1d_full.csv` etc.) — that convention has no
adjusted-close/corporate-action concept and is wired specifically to
`CSVReplayAdapter`'s single-symbol Kraken replay path.

Every write: to a `.tmp` file first, `os.replace` (atomic on POSIX and
Windows) into place only on success, then reloaded and compared field-by-
field against what was intended — a store that "didn't error" is not
treated as equivalent to "the data now on disk matches." A crash or
exception mid-write never touches the real target path, since the
temp-then-replace sequence only replaces it at the very end.

Re-running a fetch/store cycle merges by date (bars) or (ex_date,
action_type) (actions): existing rows for keys not present in the new
batch are kept untouched, and rows for keys that are present are replaced —
so a partial re-fetch never deletes what it didn't mention, and a full
re-run is a no-op beyond a wasted rewrite. Overwriting an existing bar's
close with a wildly different new value is not silent: it raises unless
the caller explicitly acknowledges it, since a bad partial re-fetch
silently clobbering verified-good data is exactly the failure mode this
guards against.

**DORMANT (F103 / CL-807 (b), session A9, 2026-12-03).** Nothing in
`adaptive_apex/`, `scripts/` or `tools/` imports this module; its one live
importer is `tests/test_data_vendor_storage.py` (and the archived
`legacy/one_shot_scripts/eodhd_infra_validation.py`). Its `tmp + os.replace`
is NOT declared safe here: R-CL61 §4 measured `os.replace` failing 1,302 of
1,315 times on this machine under concurrent readers, and this writer takes
no pair lock and no retry. A first caller must not inherit it silently:
`governance/cache_reader_census.dormant_importers` lists every importer
outside the allowed ones and `tests/test_cl807_cache_pair_and_staleness.py`
fails on any. Waking it is a build that routes its writes through
`runtime/durable_replace` first, never an import.
"""

from __future__ import annotations

import csv
import os
from datetime import datetime
from pathlib import Path

from .base import CanonicalBar, CorporateAction
from .exceptions import DataVendorError

DEFAULT_OVERWRITE_ANOMALY_THRESHOLD = 0.5  # 50% day-close change on overwrite


class StorageIntegrityError(DataVendorError):
    """Write-then-read-back verification failed, or an overwrite looked
    anomalous enough to require explicit acknowledgement."""


BAR_FIELDS = ["date", "open", "high", "low", "close", "adjusted_close", "volume"]
ACTION_FIELDS = ["ex_date", "action_type", "split_factor", "dividend_amount"]


def bars_path(root: Path, vendor: str, symbol: str) -> Path:
    return root / vendor / f"{symbol}_bars.csv"


def actions_path(root: Path, vendor: str, symbol: str) -> Path:
    return root / vendor / f"{symbol}_actions.csv"


def _bar_to_row(bar: CanonicalBar) -> dict:
    return {
        "date": bar.date.isoformat(),
        "open": bar.open,
        "high": bar.high,
        "low": bar.low,
        "close": bar.close,
        "adjusted_close": bar.adjusted_close,
        "volume": bar.volume,
    }


def _row_to_bar(row: dict, symbol: str, vendor: str) -> CanonicalBar:
    return CanonicalBar(
        symbol=symbol,
        date=datetime.strptime(row["date"], "%Y-%m-%d").date(),
        open=float(row["open"]),
        high=float(row["high"]),
        low=float(row["low"]),
        close=float(row["close"]),
        adjusted_close=float(row["adjusted_close"]),
        volume=float(row["volume"]),
        source_vendor=vendor,
    )


def _action_to_row(action: CorporateAction) -> dict:
    return {
        "ex_date": action.ex_date.isoformat(),
        "action_type": action.action_type,
        "split_factor": "" if action.split_factor is None else action.split_factor,
        "dividend_amount": "" if action.dividend_amount is None else action.dividend_amount,
    }


def _row_to_action(row: dict, symbol: str, vendor: str) -> CorporateAction:
    return CorporateAction(
        symbol=symbol,
        ex_date=datetime.strptime(row["ex_date"], "%Y-%m-%d").date(),
        action_type=row["action_type"],
        split_factor=float(row["split_factor"]) if row["split_factor"] else None,
        dividend_amount=float(row["dividend_amount"]) if row["dividend_amount"] else None,
        source_vendor=vendor,
    )


def _atomic_write_rows(path: Path, fieldnames: list, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        with tmp_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)   # atomic on POSIX and Windows
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def _read_rows(path: Path) -> list:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_bars(root: Path, vendor: str, symbol: str) -> list:
    return [
        _row_to_bar(r, symbol, vendor) for r in _read_rows(bars_path(root, vendor, symbol))
    ]


def load_actions(root: Path, vendor: str, symbol: str) -> list:
    return [
        _row_to_action(r, symbol, vendor)
        for r in _read_rows(actions_path(root, vendor, symbol))
    ]


def store_bars(
    root: Path,
    vendor: str,
    symbol: str,
    bars: list,
    allow_overwrite_anomaly: bool = False,
    overwrite_anomaly_threshold: float = DEFAULT_OVERWRITE_ANOMALY_THRESHOLD,
) -> int:
    """Merge-write `bars` into the symbol's bar file, keyed by date.
    Returns the row count on disk after the write, once write-then-read-
    back verification has passed. Raises StorageIntegrityError if the
    reloaded file doesn't match what was written, or if an existing date is
    being overwritten with a close price that differs by more than
    `overwrite_anomaly_threshold` without explicit acknowledgement.
    """
    existing = {b.date: b for b in load_bars(root, vendor, symbol)}

    for bar in bars:
        prior = existing.get(bar.date)
        if (
            prior is not None
            and not allow_overwrite_anomaly
            and prior.close > 0
            and abs(bar.close - prior.close) / prior.close > overwrite_anomaly_threshold
        ):
            raise StorageIntegrityError(
                f"{symbol} {bar.date}: re-fetch close {bar.close} differs from "
                f"stored close {prior.close} by more than "
                f"{overwrite_anomaly_threshold:.0%} — refusing to silently "
                "overwrite verified-good data with a possibly-bad partial "
                "re-fetch. Pass allow_overwrite_anomaly=True to confirm this "
                "is a genuine, reviewed correction."
            )
        existing[bar.date] = bar

    ordered = [existing[d] for d in sorted(existing)]
    _atomic_write_rows(bars_path(root, vendor, symbol), BAR_FIELDS, [_bar_to_row(b) for b in ordered])

    reloaded = load_bars(root, vendor, symbol)
    if reloaded != ordered:
        raise StorageIntegrityError(
            f"{symbol}: write-then-read-back mismatch — wrote {len(ordered)} "
            f"bars, reloaded {len(reloaded)} and they do not match field-by-field"
        )
    return len(ordered)


def store_actions(root: Path, vendor: str, symbol: str, actions: list) -> int:
    """Merge-write `actions`, keyed by (ex_date, action_type) — a split and
    a dividend on the same date are distinct records, not a collision."""
    existing = {(a.ex_date, a.action_type): a for a in load_actions(root, vendor, symbol)}
    for action in actions:
        existing[(action.ex_date, action.action_type)] = action

    ordered = [existing[k] for k in sorted(existing)]
    _atomic_write_rows(
        actions_path(root, vendor, symbol), ACTION_FIELDS, [_action_to_row(a) for a in ordered]
    )

    reloaded = load_actions(root, vendor, symbol)
    if reloaded != ordered:
        raise StorageIntegrityError(
            f"{symbol}: write-then-read-back mismatch for corporate actions — "
            f"wrote {len(ordered)}, reloaded {len(reloaded)} and they do not match"
        )
    return len(ordered)
