from __future__ import annotations

import csv
from pathlib import Path


def convert_binance_klines_to_apex_csv(input_path: str, output_path: str) -> int:
    input_file = Path(input_path)
    output_file = Path(output_path)

    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_file}")

    output_file.parent.mkdir(parents=True, exist_ok=True)

    rows_written = 0

    with input_file.open("r", encoding="utf-8-sig", newline="") as src, \
        output_file.open("w", encoding="utf-8", newline="") as dst:

        reader = csv.reader(src)
        writer = csv.writer(dst)

        writer.writerow(["ts", "open", "high", "low", "close", "volume"])

        for row in reader:
            if not row:
                continue

            if len(row) != 12:
                raise RuntimeError(f"Expected 12 columns, found {len(row)}: {row[:5]}")

            ts_microseconds = float(row[0])
            ts_seconds = ts_microseconds / 1_000_000.0

            writer.writerow([
                ts_seconds,
                row[1],  # open
                row[2],  # high
                row[3],  # low
                row[4],  # close
                row[5],  # volume
            ])

            rows_written += 1

    return rows_written