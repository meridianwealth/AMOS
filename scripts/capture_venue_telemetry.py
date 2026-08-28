"""Capture fills from the connected venues into the Phase 6 seam. Read-only.

Usage:
    python scripts/capture_venue_telemetry.py --captured-on 2026-08-28

Attempts Kraken (TradesHistory) and IBKR (local gateway) with the estate's
own credential names; a venue that cannot be reached is REPORTED, not
retried into. Attributed fills become `kind: REAL` telemetry; unattributed
fills are HELD as evidence. Credentials are never printed.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.connectors.venue_telemetry import (   # noqa: E402
    VenueTelemetryMisuse, attribute_fill, fetch_ibkr_fills,
    fetch_kraken_fills, fill_to_telemetry_row, hold_unattributed)

REPO = pathlib.Path(__file__).resolve().parents[1]
TELEMETRY = REPO / "data" / "forward" / "telemetry.jsonl"
HOLDING = REPO / "data" / "forward" / "fills_unattributed.jsonl"


def _load_env() -> None:
    env = REPO / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--captured-on", required=True)
    args = ap.parse_args()
    _load_env()

    all_fills = []
    report = []

    key, secret = os.environ.get("KRAKEN_API_KEY"), os.environ.get("KRAKEN_API_SECRET")
    if key and secret:
        try:
            fills = fetch_kraken_fills(api_key=key, api_secret=secret)
            all_fills.extend(fills)
            report.append(f"kraken: {len(fills)} fill(s) read")
        except Exception as exc:
            report.append(f"kraken: unreachable — {type(exc).__name__}: "
                          f"{str(exc)[:120]}")
    else:
        report.append("kraken: no credentials in environment "
                      "(KRAKEN_API_KEY / KRAKEN_API_SECRET)")

    try:
        from adaptive_apex.connectors.ibkr_state_provider import (
            IBKRStateConfig, IBKRStateProvider)
        gateway = os.environ.get("IBKR_GATEWAY_URL", "https://localhost:5000")
        provider = IBKRStateProvider(IBKRStateConfig(gateway_url=gateway))
        fills = fetch_ibkr_fills(provider)
        all_fills.extend(fills)
        report.append(f"ibkr: {len(fills)} fill(s) read")
    except Exception as exc:
        report.append(f"ibkr: unreachable — {type(exc).__name__}: "
                      f"{str(exc)[:120]} (is the local gateway running?)")

    all_fills = [attribute_fill(f) for f in all_fills]
    attributed = [f for f in all_fills if f.strategy_id]
    telemetry_written = 0
    with TELEMETRY.open("a", encoding="utf-8") as fh:
        for fill in attributed:
            row = fill_to_telemetry_row(
                fill, telemetry_id=f"REAL-{fill.venue}-{fill.fill_id}")
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            telemetry_written += 1
    held = hold_unattributed(HOLDING, all_fills, captured_on=args.captured_on)

    print("venue telemetry capture (read-only)")
    for line in report:
        print(f"  {line}")
    print(f"  fills total        {len(all_fills)}")
    print(f"  -> telemetry REAL  {telemetry_written} (attributed)")
    print(f"  -> held            {held} (no strategy attribution; order "
          "tagging arrives with the deployment spec)")
    if all_fills and not attributed:
        print("  NOTE: every fill is historical and unattributed — nothing "
              "the loop has spawned has traded yet, so holding them all is "
              "the correct outcome, not a failure.")


if __name__ == "__main__":
    main()
