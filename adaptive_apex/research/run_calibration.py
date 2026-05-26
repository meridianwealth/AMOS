"""
adaptive_apex/research/run_calibration.py

Edge-calibration harness for trend_breakout_v1.

Fetches BTC OHLCV from Binance (BTC/USDT) — Kraken's public OHLC only
serves a rolling 720-bar window per interval and was insufficient for
historical calibration. Binance has deep history (back to 2017) and
proper startTime/endTime pagination.

Tradeoff: BTC/USDT is a proxy for BTC/USD. Acceptable for research;
for production cost modeling against a real venue we'd want venue-native data.

Usage:
    # Cached (no fetch):
    python -m adaptive_apex.research.run_calibration

    # Refresh, default 2 years back:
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
from statistics import mean

# from adaptive_apex.connectors.binance_adapter import BinanceAdapter
# from adaptive_apex.research.bar_data import Bar
# from adaptive_apex.research.real_calibration_builder import RealCalibrationBuilder
# from adaptive_apex.research.calibration_dataset import compute_all_bucket_stats

from adaptive_apex.connectors.binance_adapter import BinanceAdapter
from adaptive_apex.research.bar_data import Bar
from adaptive_apex.research.bar_io import load_bars, save_bars
from adaptive_apex.research.real_calibration_builder import RealCalibrationBuilder
from adaptive_apex.research.calibration_dataset import compute_all_bucket_stats


# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "markets" / "real"
DAILY_PATH = DATA_DIR / "BTCUSDT_BINANCE_1d.jsonl"
H4_PATH = DATA_DIR / "BTCUSDT_BINANCE_4h.jsonl"

ROUND_TRIP_COST_BPS = 32.0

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

    # Dedupe by ts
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
# Persistence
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
# Filter diagnostic
# ─────────────────────────────────────────────────────────────────────────────

def diagnose_filter(
    daily_bars: list[Bar],
    h4_bars: list[Bar],
    builder: RealCalibrationBuilder,
) -> dict:
    start_idx = 25
    end_idx = len(h4_bars) - builder.forward_horizon_bars
    if end_idx <= start_idx:
        return {"error": "Not enough 4H bars for any iterations."}

    total = 0
    rejected_warmup = 0
    rejected_trend_down = 0
    trend_up_count = 0
    rejected_no_breakout_after_trend = 0
    passed_both = 0
    ema_gap_when_trend_failed: list[float] = []
    breakout_dist_when_breakout_failed: list[float] = []

    for i in range(start_idx, end_idx):
        total += 1
        current_h4_bar = h4_bars[i]
        daily_slice = [b for b in daily_bars if b.ts <= current_h4_bar.ts]
        h4_slice = h4_bars[: i + 1]

        if len(daily_slice) < 20 or len(h4_slice) < 20:
            rejected_warmup += 1
            continue

        features = builder.feature_builder.build(
            daily_bars=daily_slice,
            h4_bars=h4_slice,
            spread_bps=builder.spread_bps,
            slippage_bps=builder.slippage_bps,
            fees_bps=builder.fees_bps,
        )

        if not features.daily.trend_up:
            rejected_trend_down += 1
            ema_gap_when_trend_failed.append(features.daily.ema_50 - features.daily.ema_200)
            continue

        trend_up_count += 1
        if not features.h4.breakout_up:
            rejected_no_breakout_after_trend += 1
            breakout_dist_when_breakout_failed.append(features.h4.breakout_distance_bps)
            continue

        passed_both += 1

    def stats(xs):
        if not xs:
            return {"count": 0}
        return {"count": len(xs), "min": min(xs), "avg": mean(xs), "max": max(xs)}

    return {
        "total_iterations": total,
        "rejected_warmup": rejected_warmup,
        "rejected_trend_down": rejected_trend_down,
        "trend_up_count": trend_up_count,
        "rejected_no_breakout_after_trend": rejected_no_breakout_after_trend,
        "passed_both": passed_both,
        "trend_up_rate": trend_up_count / total if total else 0.0,
        "ema_gap_when_trend_failed": stats(ema_gap_when_trend_failed),
        "breakout_dist_when_breakout_failed_bps": stats(breakout_dist_when_breakout_failed),
    }


def report_diagnostic(diag: dict) -> None:
    print("\n" + "=" * 80)
    print("FILTER DIAGNOSTIC")
    print("=" * 80)
    if "error" in diag:
        print(diag["error"])
        return

    total = diag["total_iterations"]
    print(f"Total candidate iterations:        {total}")
    print(f"Rejected (warmup, slice<20):       {diag['rejected_warmup']}")
    print(f"Rejected (daily.trend_up=False):   {diag['rejected_trend_down']}  "
          f"({diag['rejected_trend_down']/total:.1%} of total)")
    print(f"Daily trend_up=True:               {diag['trend_up_count']}  "
          f"({diag['trend_up_rate']:.1%} of total)")
    if diag["trend_up_count"]:
        rate = diag["rejected_no_breakout_after_trend"] / diag["trend_up_count"]
        print(f"  Of those, breakout_up=False:     "
              f"{diag['rejected_no_breakout_after_trend']}  ({rate:.1%})")
    else:
        print(f"  Of those, breakout_up=False:     "
              f"{diag['rejected_no_breakout_after_trend']}")
    print(f"Passed both filters:               {diag['passed_both']}")

    gap = diag["ema_gap_when_trend_failed"]
    if gap["count"]:
        print(f"\nWhen daily trend failed: (ema_50 - ema_200)")
        print(f"  count={gap['count']}  min={gap['min']:+.2f}  "
              f"avg={gap['avg']:+.2f}  max={gap['max']:+.2f}")

    dist = diag["breakout_dist_when_breakout_failed_bps"]
    if dist["count"]:
        print(f"\nWhen 4H breakout failed: breakout_distance_bps")
        print(f"  count={dist['count']}  min={dist['min']:+.2f}  "
              f"avg={dist['avg']:+.2f}  max={dist['max']:+.2f}")


# ─────────────────────────────────────────────────────────────────────────────
# Exit reason breakdown
# ─────────────────────────────────────────────────────────────────────────────

def report_exit_reasons(dataset) -> None:
    """
    Print the exit-reason distribution from the raw calibration rows.
    High EXIT_TIME rate means the forward window is too short — trades
    are being cut off before they resolve into target/stop.
    """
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


# ─────────────────────────────────────────────────────────────────────────────
# Reporting (calibration output)
# ─────────────────────────────────────────────────────────────────────────────

def report_buckets(stats: dict) -> None:
    print("\n" + "=" * 110)
    print(f"PER-BUCKET REALIZED EDGE  (round_trip_cost = {ROUND_TRIP_COST_BPS:.0f} bps)")
    print("=" * 110)
    if not stats:
        print("NO BUCKETS PRODUCED.")
        return

    sorted_buckets = sorted(stats.items(), key=lambda kv: kv[1]["count"], reverse=True)
    header = f"{'Bucket':<55} {'N':>5} {'avg_ret':>9} {'net':>9} {'e/c':>6} {'hit_T':>7} {'hit_S':>7}"
    print(header)
    print("-" * 110)
    for key, s in sorted_buckets:
        print(
            f"{key:<55} {s['count']:>5d} "
            f"{s['avg_return_bps']:>9.2f} {s['avg_net_return_bps']:>9.2f} "
            f"{s['edge_to_cost']:>6.2f} {s['hit_target_rate']:>7.2%} {s['hit_stop_rate']:>7.2%}"
        )

    print("\n" + "=" * 110)
    print("HEADLINE")
    print("=" * 110)
    n_total = sum(s["count"] for s in stats.values())
    pos_buckets = [(k, s) for k, s in stats.items() if s["avg_net_return_bps"] > 0]
    pos_count = sum(s["count"] for _, s in pos_buckets)

    print(f"Total candidate rows:           {n_total}")
    print(f"Buckets with positive net edge: {len(pos_buckets)} / {len(stats)}")
    print(f"Rows in positive-edge buckets:  {pos_count}  ({pos_count / n_total:.1%} of total)")
    overall_avg_ret = sum(s["avg_return_bps"] * s["count"] for s in stats.values()) / n_total
    overall_avg_net = overall_avg_ret - ROUND_TRIP_COST_BPS
    print(f"Weighted-avg realized return:   {overall_avg_ret:+.2f} bps gross / {overall_avg_net:+.2f} bps net")

    if pos_buckets:
        print("\nPositive-edge buckets (sorted by net edge):")
        for k, s in sorted(pos_buckets, key=lambda kv: kv[1]["avg_net_return_bps"], reverse=True):
            print(f"  {k}  n={s['count']:<3d}  net={s['avg_net_return_bps']:+.2f} bps  "
                  f"hit_T={s['hit_target_rate']:.0%}")


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true",
                        help="Force re-fetch from Binance even if cached files exist.")
    parser.add_argument("--since", type=str, default=None,
                        help="ISO date (YYYY-MM-DD) to fetch from. Default: 2 years ago.")
    args = parser.parse_args()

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
        stop_bps=113.2075471698113,
        target_bps=150.0,
        forward_horizon_bars=90,   # 15 days × 6 bars/day = alpha's claimed horizon (was 8 = 32h)
        spread_bps=8.0,
        slippage_bps=4.0,
        fees_bps=10.0,
    )

    diag = diagnose_filter(daily_bars, h4_bars, builder)
    report_diagnostic(diag)

    print("\nBuilding calibration dataset...")
    dataset = builder.build_dataset(daily_bars=daily_bars, h4_bars=h4_bars)
    print(f"  Candidate entries after trend_up + breakout_up filter: {len(dataset)}")

    if len(dataset) == 0:
        print("\nDataset empty. Diagnostic above shows which filter is binding.")
        return

    report_exit_reasons(dataset)

    stats = compute_all_bucket_stats(dataset, round_trip_cost_bps=ROUND_TRIP_COST_BPS)
    report_buckets(stats)


if __name__ == "__main__":
    main()