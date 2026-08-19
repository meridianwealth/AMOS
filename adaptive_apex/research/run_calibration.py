"""
adaptive_apex/research/run_calibration.py

Edge-calibration harness. Measures realized forward outcomes for entries
a given strategy would actually fire over a historical bar history.

Strategy selection via --strategy flag, resolved through the registry
introduced in Phase 4. Calibration calls strategy.forecast() at each
candidate bar; entries = direction=="long" AND gross_edge_bps > 0.

Fetches BTC OHLCV from Binance (BTC/USDT) — Kraken's public OHLC only
serves a rolling 720-bar window per interval and was insufficient for
historical calibration. Binance has deep history (back to 2017) and
proper startTime/endTime pagination.

Tradeoff: BTC/USDT is a proxy for BTC/USD. Acceptable for research;
for production cost modeling against a real venue we'd want venue-native data.

Usage:
    # Default strategy (trend_breakout_v1), cached bars:
    python -m adaptive_apex.research.run_calibration

    # Measure v2:
    python -m adaptive_apex.research.run_calibration --strategy mean_reversion_v2

    # Refresh data, default 2 years back:
    python -m adaptive_apex.research.run_calibration --refresh

    # Refresh, explicit date:
    python -m adaptive_apex.research.run_calibration --refresh --since 2023-01-01
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from adaptive_apex.alpha.registry import get_strategy_class, list_available_strategies
from adaptive_apex.config import load_yaml, get_cost_config
from adaptive_apex.connectors.binance_adapter import BinanceAdapter
from adaptive_apex.research.bar_data import Bar
from adaptive_apex.research.bar_io import load_bars as _bar_io_load_bars, save_bars as _bar_io_save_bars
from adaptive_apex.research.real_calibration_builder import RealCalibrationBuilder
from adaptive_apex.series.provenance import load_provenance
from adaptive_apex.research.calibration_dataset import compute_all_bucket_stats


# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "markets" / "real"
DAILY_PATH = DATA_DIR / "BTCUSDT_BINANCE_1d.jsonl"
H4_PATH = DATA_DIR / "BTCUSDT_BINANCE_4h.jsonl"

ROUND_TRIP_COST_BPS = 80

# H4 bars per day, used to translate strategy.horizon_days to bar count.
H4_BARS_PER_DAY = 6

# Binance interval string -> interval length in milliseconds
INTERVAL_MS = {
    "1m": 60_000,
    "5m": 300_000,
    "15m": 900_000,
    "30m": 1_800_000,
    "1h": 3_600_000,
    "2h": 7_200_000,
    "4h": 14_400_000,
    "6h": 21_600_000,
    "8h": 28_800_000,
    "12h": 43_200_000,
    "1d": 86_400_000,
    "3d": 259_200_000,
    "1w": 604_800_000,
}


# ─────────────────────────────────────────────────────────────────────────────
# Paginated fetch
# ─────────────────────────────────────────────────────────────────────────────

def fetch_binance_history(
    adapter: BinanceAdapter,
    symbol: str,
    interval: str,
    since_dt: datetime,
    rate_limit_seconds: float = 0.3,
    max_pages: int = 50,
) -> list[Bar]:
    """
    Walk Binance klines forward from `since_dt` to present, paginating.
    Returns merged + deduped Bars sorted ascending.
    """
    if interval not in INTERVAL_MS:
        raise ValueError(f"Unsupported interval: {interval}")
    interval_ms = INTERVAL_MS[interval]

    start_ms = int(since_dt.timestamp() * 1000)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

    all_bars: list[Bar] = []

    for page in range(1, max_pages + 1):
        if start_ms >= now_ms:
            break

        start_human = datetime.fromtimestamp(start_ms / 1000.0, tz=timezone.utc).isoformat()
        print(f"  Page {page}: fetching from {start_human}...")

        rows = adapter.fetch_klines(
            symbol=symbol,
            interval=interval,
            start_time_ms=start_ms,
            limit=1000,
        )
        if not rows:
            print("    empty page — stopping.")
            break

        page_bars = [
            Bar(
                ts=row["ts"],
                open=row["open"],
                high=row["high"],
                low=row["low"],
                close=row["close"],
                volume=row["volume"],
            )
            for row in rows
        ]
        all_bars.extend(page_bars)
        print(f"    +{len(page_bars)} bars  (newest: {page_bars[-1].ts.isoformat()})")

        last_open_ms = int(rows[-1]["ts"].timestamp() * 1000)
        next_start_ms = last_open_ms + interval_ms
        if next_start_ms <= start_ms:
            break
        start_ms = next_start_ms

        if len(page_bars) < 1000:
            break  # last page

        time.sleep(rate_limit_seconds)
    else:
        print(f"  hit max_pages={max_pages}; stopping.")

    seen: set[datetime] = set()
    deduped: list[Bar] = []
    for bar in all_bars:
        if bar.ts in seen:
            continue
        seen.add(bar.ts)
        deduped.append(bar)
    deduped.sort(key=lambda b: b.ts)
    return deduped


# ─────────────────────────────────────────────────────────────────────────────
# Persistence (local versions — see audit Issue #23, also lives in bar_io.py)
# ─────────────────────────────────────────────────────────────────────────────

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


def get_bars(
    path: Path,
    interval: str,
    refresh: bool,
    paginate_since: datetime,
) -> list[Bar]:
    if refresh or not path.exists():
        adapter = BinanceAdapter()
        print(f"Fetching {interval} bars from Binance "
              f"(from {paginate_since.date()})...")
        bars = fetch_binance_history(adapter, "BTC-USD", interval, paginate_since)
        save_bars(bars, path)
        print(f"  Saved {len(bars)} bars to {path}")
    else:
        bars = load_bars(path)
        print(f"  Loaded {len(bars)} bars from {path}")
    return bars


# ─────────────────────────────────────────────────────────────────────────────
# Reporting
# ─────────────────────────────────────────────────────────────────────────────

def report_strategy_summary(
    strategy_name: str,
    builder: RealCalibrationBuilder,
) -> None:
    """
    Generic per-run sanity check. Replaces the v1-specific filter
    breakdown — diagnostics about WHY a strategy didn't fire belong
    in that strategy's own diagnose() method, not the shared calibration.
    """
    cand = builder.candidates_after_warmup
    fired = builder.entries_fired
    fire_rate = (fired / cand) if cand > 0 else 0.0

    print("\n" + "=" * 80)
    print("STRATEGY SUMMARY")
    print("=" * 80)
    print(f"Strategy:                          {strategy_name}")
    print(f"Forward horizon:                   {builder.forward_horizon_bars} 4H bars "
          f"({builder.forward_horizon_bars // H4_BARS_PER_DAY} days)")
    print(f"Candidate bars (after warmup):     {cand}")
    print(f"Entries fired by strategy:         {fired}  ({fire_rate:.2%})")


def report_exit_reasons(dataset) -> None:
    reasons: Counter = Counter(row.exit_reason for row in dataset.rows)
    total = sum(reasons.values())
    if total == 0:
        return

    print("\n" + "=" * 80)
    print("EXIT REASON BREAKDOWN")
    print("=" * 80)
    for reason, count in reasons.most_common():
        print(f"  {reason:<20} {count:>5d}  ({count/total:.1%})")
    print(f"  {'TOTAL':<20} {total:>5d}")


def _overall_t_statistic(dataset) -> tuple[float, float, float]:
    """
    Compute mean, SEM, and t-stat across ALL entries (not weighted-average
    across buckets). This is the single significance test for the overall
    strategy. Returns (mean, sem, t).
    """
    returns = [r.forward_return_bps for r in dataset.rows]
    n = len(returns)
    if n < 2:
        return (0.0 if n == 0 else returns[0], 0.0, 0.0)
    mean_r = sum(returns) / n
    var = sum((r - mean_r) ** 2 for r in returns) / (n - 1)
    std = var ** 0.5
    sem = std / (n ** 0.5)
    t = mean_r / sem if sem > 0.0 else 0.0
    return (mean_r, sem, t)


def report_buckets(stats: dict, dataset) -> None:
    print("\n" + "=" * 120)
    print(f"PER-BUCKET REALIZED EDGE  (round_trip_cost = {ROUND_TRIP_COST_BPS:.0f} bps)")
    print("=" * 120)
    if not stats:
        print("NO BUCKETS PRODUCED.")
        return

    sorted_buckets = sorted(stats.items(), key=lambda kv: kv[1]["count"], reverse=True)
    header = (
        f"{'Bucket':<55} {'N':>5} {'avg_ret':>9} {'SEM':>7} {'t':>6} "
        f"{'net':>9} {'e/c':>6} {'hit_T':>7} {'hit_S':>7}"
    )
    print(header)
    print("-" * 120)
    for key, s in sorted_buckets:
        print(
            f"{key:<55} {s['count']:>5d} "
            f"{s['avg_return_bps']:>9.2f} {s['sem_bps']:>7.2f} {s['t_stat']:>6.2f} "
            f"{s['avg_net_return_bps']:>9.2f} "
            f"{s['edge_to_cost']:>6.2f} {s['hit_target_rate']:>7.2%} {s['hit_stop_rate']:>7.2%}"
        )

    print("\n" + "=" * 120)
    print("HEADLINE")
    print("=" * 120)
    n_total = sum(s["count"] for s in stats.values())
    pos_buckets = [(k, s) for k, s in stats.items() if s["avg_net_return_bps"] > 0]
    pos_count = sum(s["count"] for _, s in pos_buckets)

    overall_mean, overall_sem, overall_t = _overall_t_statistic(dataset)
    overall_net = overall_mean - ROUND_TRIP_COST_BPS

    print(f"Total entries:                  {n_total}")
    print(f"Buckets with positive net edge: {len(pos_buckets)} / {len(stats)}")
    print(f"Rows in positive-edge buckets:  {pos_count}  ({pos_count / n_total:.1%} of total)")
    print(f"Overall realized return:        {overall_mean:+.2f} bps gross / {overall_net:+.2f} bps net")
    print(f"Overall SEM / t-statistic:      SEM = {overall_sem:.2f} bps    t = {overall_t:+.2f}")
    print()
    print("Significance heuristic:")
    print("  |t| < 2.0  -> not statistically distinguishable from zero edge")
    print("  |t| >= 2.0 -> conventionally significant at ~5%")
    print("  |t| >= 2.5 -> bar this project uses for 'act on it'")

    if pos_buckets:
        print("\nPositive-edge buckets (sorted by net edge):")
        for k, s in sorted(pos_buckets, key=lambda kv: kv[1]["avg_net_return_bps"], reverse=True):
            print(
                f"  {k}  n={s['count']:<3d}  "
                f"net={s['avg_net_return_bps']:+.2f} bps  "
                f"t={s['t_stat']:+.2f}  "
                f"hit_T={s['hit_target_rate']:.0%}"
            )


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--strategy", type=str, default="trend_breakout_v1",
        help=f"Strategy to measure. Available: {list_available_strategies()}",
    )
    parser.add_argument("--refresh", action="store_true",
                        help="Force re-fetch from Binance even if cached files exist.")
    parser.add_argument("--since", type=str, default=None,
                        help="ISO date (YYYY-MM-DD) to fetch from. Default: 2 years ago.")
    args = parser.parse_args()
# Load the canonical cost assumption from config.
    global ROUND_TRIP_COST_BPS
    cost_cfg = get_cost_config(load_yaml("config/system.yaml"))
    ROUND_TRIP_COST_BPS = cost_cfg["round_trip_cost_bps"]
    print(f"Round-trip cost assumption: {ROUND_TRIP_COST_BPS:.1f} bps (from config)")

    # Resolve and instantiate the strategy.
    StrategyClass = get_strategy_class(args.strategy)
    strategy = StrategyClass()
    forward_horizon_bars = int(strategy.horizon_days) * H4_BARS_PER_DAY

    if args.since:
        since_dt = datetime.strptime(args.since, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    else:
        since_dt = datetime.now(timezone.utc) - timedelta(days=730)

    daily_bars = get_bars(DAILY_PATH, "1d", args.refresh, paginate_since=since_dt)
    h4_bars = get_bars(H4_PATH, "4h", args.refresh, paginate_since=since_dt)

    print(f"\nDaily bars: {len(daily_bars)}  "
          f"(range: {daily_bars[0].ts.date()} -> {daily_bars[-1].ts.date()})")
    print(f"4H bars:    {len(h4_bars)}  "
          f"(range: {h4_bars[0].ts} -> {h4_bars[-1].ts})")

    builder = RealCalibrationBuilder(
        alpha_model=strategy,
        forward_horizon_bars=forward_horizon_bars,
        spread_bps=8.0,
        slippage_bps=4.0,
        fees_bps=10.0,
    )

    print(f"\nBuilding calibration dataset for strategy: {args.strategy}...")
    # R-TB-3 needs each series' timestamp convention and bar interval to know
    # when a bar CLOSED, and `series/alignment.py` refuses to guess either.
    # Both files carry a sidecar, so the facts are loaded rather than assumed
    # — and `load_provenance` raises if one is absent, which is the correct
    # failure: a calibration run whose admission rule rests on a guess is
    # worse than one that does not start.
    dataset = builder.build_dataset(
        daily_bars=daily_bars,
        h4_bars=h4_bars,
        daily_provenance=load_provenance(DAILY_PATH),
        h4_provenance=load_provenance(H4_PATH),
    )

    report_strategy_summary(args.strategy, builder)

    if len(dataset) == 0:
        print("\nDataset empty. The strategy fired zero entries over this window.")
        return

    report_exit_reasons(dataset)

    stats = compute_all_bucket_stats(dataset, round_trip_cost_bps=ROUND_TRIP_COST_BPS)
    report_buckets(stats, dataset)


if __name__ == "__main__":
    main()