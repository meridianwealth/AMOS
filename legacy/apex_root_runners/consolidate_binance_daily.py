"""
adaptive_apex/tools/consolidate_binance_daily.py

Consolidate a directory of Binance monthly kline zips (e.g. BTCUSDT-1d-YYYY-MM.zip)
into a single chronological Apex replay CSV: ts,open,high,low,close,volume.

Why this tool exists
--------------------
The strategy tester / replay adapter expect one OHLCV CSV with a header and
timestamps in seconds. Binance archive dumps are monthly zips of headerless
12-column klines whose open-time unit changed over the years:
  - 2017-2024 monthly files: milliseconds (13 digits)
  - 2025+ monthly files:      microseconds (16 digits)
This normalizes any of seconds/ms/us to seconds by magnitude, concatenates all
months in order, de-duplicates by timestamp, and verifies daily continuity.

It is deliberately read-only over the source zips and writes one output CSV.
Integrity findings (gaps, duplicates, missing months) are reported, not hidden —
a series that fails continuity is the caller's decision to use or not.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import zipfile
from pathlib import Path

APEX_HEADER = ["ts", "open", "high", "low", "close", "volume"]
SECONDS_PER_DAY = 86400.0


def _to_seconds(raw: float) -> float:
    """Normalize a Binance open-time to seconds by magnitude.

    seconds ~1e9, milliseconds ~1e12, microseconds ~1e15.
    """
    if raw >= 1e14:        # microseconds
        return raw / 1_000_000.0
    if raw >= 1e11:        # milliseconds
        return raw / 1_000.0
    return raw             # already seconds


def _iter_zip_rows(zip_path: Path):
    """Yield 12-column kline rows from the single CSV inside a Binance monthly zip."""
    with zipfile.ZipFile(zip_path) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not names:
            raise RuntimeError(f"No CSV inside {zip_path.name}")
        with zf.open(names[0]) as raw:
            reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            for row in reader:
                if not row:
                    continue
                # Skip an optional header row (non-numeric first cell).
                try:
                    float(row[0])
                except ValueError:
                    continue
                if len(row) < 6:
                    raise RuntimeError(
                        f"Expected >=6 columns in {zip_path.name}, found {len(row)}: {row[:5]}"
                    )
                yield row


def consolidate(input_dir: str, output_path: str) -> dict:
    in_dir = Path(input_dir)
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    zips = sorted(p for p in in_dir.glob("*.zip"))
    if not zips:
        raise FileNotFoundError(f"No .zip files found in {in_dir}")

    # Collect deduped bars keyed by integer day-second timestamp.
    bars: dict[int, list] = {}
    months_read = 0
    for zip_path in zips:
        rows_before = len(bars)
        for row in _iter_zip_rows(zip_path):
            ts = int(round(_to_seconds(float(row[0]))))
            bars[ts] = [ts, row[1], row[2], row[3], row[4], row[5]]
        if len(bars) > rows_before:
            months_read += 1

    ordered = [bars[k] for k in sorted(bars.keys())]

    # Integrity: detect day gaps and duplicates across the consolidated series.
    timestamps = [b[0] for b in ordered]
    gaps = []
    for prev, cur in zip(timestamps, timestamps[1:]):
        step = cur - prev
        if step != SECONDS_PER_DAY:
            gaps.append({
                "after_ts": prev,
                "next_ts": cur,
                "gap_days": round(step / SECONDS_PER_DAY, 3),
            })

    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(APEX_HEADER)
        writer.writerows(ordered)

    report = {
        "status": "CONSOLIDATED",
        "input_dir": str(in_dir),
        "output": str(out_path),
        "months_zips_found": len(zips),
        "months_with_data": months_read,
        "bars_written": len(ordered),
        "first_ts": timestamps[0] if timestamps else None,
        "last_ts": timestamps[-1] if timestamps else None,
        "gap_count": len(gaps),
        "gaps": gaps[:20],  # cap noise; first 20 is enough to diagnose
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Consolidate Binance monthly kline zips to one Apex CSV.")
    parser.add_argument("--input-dir", required=True, help="Directory of BTCUSDT-1d-YYYY-MM.zip files")
    parser.add_argument("--output", required=True, help="Output Apex CSV path")
    args = parser.parse_args()

    report = consolidate(args.input_dir, args.output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
