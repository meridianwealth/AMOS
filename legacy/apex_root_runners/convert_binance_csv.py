from __future__ import annotations

import argparse

from adaptive_apex.replay.binance_kline_converter import (
    convert_binance_klines_to_apex_csv,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert Binance kline CSV to Apex replay CSV.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    rows = convert_binance_klines_to_apex_csv(
        input_path=args.input,
        output_path=args.output,
    )

    print({
        "status": "CONVERTED",
        "rows": rows,
        "output": args.output,
    })


if __name__ == "__main__":
    main()