"""
adaptive_apex/run_regime_backtest.py

Equity-curve backtest for long/cash allocation strategies (regime models).

Fetches daily bars from Binance, runs the registered allocation model through
the EquityCurveTester, and prints the return-per-maxDD vs buy-and-hold report.

This is the right tool for v3 (EMA-200 regime) and v4 (SMA-50 regime).
NOT for trade-by-trade strategies — use run_strategy_tester for those.

Usage:
    python -m adaptive_apex.run_regime_backtest --strategy ema_regime_v3 --symbol ETH-USD
    python -m adaptive_apex.run_regime_backtest --strategy ema_regime_v3 --symbol BTC-USD --since 2020-01-01
    python -m adaptive_apex.run_regime_backtest --strategy ema_regime_v3 --symbol ETH-USD --refresh
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from adaptive_apex.alpha.registry import get_strategy_class, list_available_strategies
from adaptive_apex.config import load_yaml, get_cost_config
from adaptive_apex.connectors.binance_adapter import BinanceAdapter
from adaptive_apex.research.bar_data import Bar
from adaptive_apex.strategy_testing.equity_curve_tester import EquityCurveTester, Kc3Result


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "markets" / "regime"

INTERVAL_MS = {"1d": 86_400_000}


# ── Data fetch ────────────────────────────────────────────────────────────────

def _bars_path(symbol: str) -> Path:
    safe = symbol.replace("-", "_")
    return DATA_DIR / f"{safe}_BINANCE_1d.jsonl"


def _save_bars(bars: list[Bar], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for b in bars:
            f.write(json.dumps({
                "ts": b.ts.isoformat(),
                "open": b.open,
                "high": b.high,
                "low": b.low,
                "close": b.close,
                "volume": b.volume,
            }) + "\n")


def _load_bars(path: Path) -> list[Bar]:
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


def _fetch_binance_daily(
    symbol: str,
    since_dt: datetime,
    rate_limit_s: float = 0.3,
    max_pages: int = 50,
) -> list[Bar]:
    adapter = BinanceAdapter()
    interval_ms = INTERVAL_MS["1d"]
    start_ms = int(since_dt.timestamp() * 1000)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    all_bars: list[Bar] = []

    for page in range(1, max_pages + 1):
        if start_ms >= now_ms:
            break
        start_human = datetime.fromtimestamp(start_ms / 1000.0, tz=timezone.utc).date()
        print(f"  Page {page}: from {start_human}...")
        rows = adapter.fetch_klines(symbol=symbol, interval="1d", start_time_ms=start_ms, limit=1000)
        if not rows:
            break
        page_bars = [
            Bar(ts=r["ts"], open=r["open"], high=r["high"], low=r["low"],
                close=r["close"], volume=r["volume"])
            for r in rows
        ]
        all_bars.extend(page_bars)
        print(f"    +{len(page_bars)} bars  (newest: {page_bars[-1].ts.date()})")
        last_ms = int(rows[-1]["ts"].timestamp() * 1000)
        start_ms = last_ms + interval_ms
        if len(page_bars) < 1000:
            break
        time.sleep(rate_limit_s)

    seen: set[datetime] = set()
    deduped = []
    for b in all_bars:
        if b.ts not in seen:
            seen.add(b.ts)
            deduped.append(b)
    deduped.sort(key=lambda b: b.ts)
    return deduped


def get_bars(symbol: str, refresh: bool, since_dt: datetime) -> list[Bar]:
    path = _bars_path(symbol)
    if refresh or not path.exists():
        print(f"Fetching {symbol} daily bars from Binance (from {since_dt.date()})...")
        bars = _fetch_binance_daily(symbol, since_dt)
        _save_bars(bars, path)
        print(f"  Saved {len(bars)} bars to {path}")
    else:
        bars = _load_bars(path)
        print(f"  Loaded {len(bars)} bars from {path}")
    return bars


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Equity-curve backtest for long/cash allocation strategies."
    )
    parser.add_argument(
        "--strategy", type=str, default="ema_regime_v3",
        help=f"Allocation strategy to evaluate. Available: {list_available_strategies()}",
    )
    parser.add_argument(
        "--symbol", type=str, default="ETH-USD",
        help="Asset symbol (e.g. ETH-USD, BTC-USD). ETH is the clean validator for v3.",
    )
    parser.add_argument(
        "--since", type=str, default=None,
        help="ISO date (YYYY-MM-DD) to fetch from. Default: 5 years ago.",
    )
    parser.add_argument(
        "--refresh", action="store_true",
        help="Force re-fetch from Binance even if cached data exists.",
    )
    parser.add_argument(
        "--capital", type=float, default=None,
        help="Starting capital in USD (e.g. 1000). Shows dollar profit, exposure, and cost figures.",
    )
    parser.add_argument(
        "--kc3", action="store_true",
        help="Run KC3 path-luck check: remove best crash-avoidance episode and re-evaluate.",
    )
    args = parser.parse_args()

    cost_cfg = get_cost_config(load_yaml("config/system.yaml"))
    round_trip_cost_bps = cost_cfg["round_trip_cost_bps"]
    print(f"Round-trip cost: {round_trip_cost_bps:.1f} bps (from config)")

    StrategyClass = get_strategy_class(args.strategy)
    model = StrategyClass()

    if args.since:
        since_dt = datetime.strptime(args.since, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    else:
        since_dt = datetime.now(timezone.utc) - timedelta(days=5 * 365)

    bars = get_bars(args.symbol, args.refresh, since_dt)
    print(f"\nBars loaded: {len(bars)}  "
          f"({bars[0].ts.date()} -> {bars[-1].ts.date()})")

    tester = EquityCurveTester(
        model=model,
        round_trip_cost_bps=round_trip_cost_bps,
        symbol=args.symbol,
    )
    result = tester.run(bars)
    print()
    print(result.format_report(capital=args.capital))

    if args.kc3:
        print()
        print("Running KC3 check...")
        kc3 = tester.kc3_check(bars)
        print()
        print(kc3.format_report())


if __name__ == "__main__":
    main()
