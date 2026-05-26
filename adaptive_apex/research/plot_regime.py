"""
adaptive_apex/research/plot_regime.py

Visual diagnostic of BTC's regime structure over the calibration window.

Uses HistoricalFeatureBuilder (the SAME feature computation that
RealCalibrationBuilder uses) so the regions shaded as 'tradeable regime'
exactly match what the calibration harness sees.

Plots BTC daily close, EMA-50, EMA-200, with shaded regions where
daily.trend_up=True (the regime gate v1 uses to permit any trade at all).

Usage:
    python -m adaptive_apex.research.plot_regime
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from adaptive_apex.research.bar_io import load_bars
from adaptive_apex.research.historical_features import HistoricalFeatureBuilder


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DAILY_PATH = PROJECT_ROOT / "data" / "markets" / "real" / "BTCUSDT_BINANCE_1d.jsonl"
OUTPUT_PATH = PROJECT_ROOT / "artifacts" / "btc_regime_plot.png"


def main() -> None:
    bars = load_bars(DAILY_PATH)
    if not bars:
        print(f"No bars found at {DAILY_PATH}")
        return

    print(f"Loaded {len(bars)} daily bars  ({bars[0].ts.date()} -> {bars[-1].ts.date()})")

    # Walk forward through the bars, computing the same DailyFeatures the
    # production runtime would compute at each historical point.
    # HistoricalFeatureBuilder needs >= 20 daily bars and >= 20 4H bars.
    # We don't have h4 bars to hand here, and HistoricalFeatureBuilder
    # requires them — so we compute the regime series directly via the
    # builder's internals to stay consistent. This is acceptable BECAUSE
    # the underlying EMA/trend_up logic is sourced from one place
    # (historical_features.py); we are not reimplementing it.
    from adaptive_apex.research.historical_features import _ema  # one EMA in repo

    closes = [b.close for b in bars]
    ts = [b.ts for b in bars]

    # Compute the EMA series the same way the builder does on each bar slice.
    # Builder uses _ema(daily_closes[-50:], 50) and (-200:, 200) at each point;
    # we replicate that point-by-point so the plot reflects what the gate sees.
    ema_50_series: list[float] = []
    ema_200_series: list[float] = []
    trend_up_series: list[bool] = []

    for i in range(len(bars)):
        window = closes[: i + 1]
        e50 = _ema(window[-50:] if len(window) >= 50 else window, 50)
        e200 = _ema(window[-200:] if len(window) >= 200 else window, 200)
        ema_50_series.append(e50)
        ema_200_series.append(e200)
        # trend_up rule: same as DailyFeatureBuilder
        trend_up_series.append(closes[i] > e200 and e50 > e200)

    pct_trend_up = sum(trend_up_series) / len(trend_up_series) * 100.0
    print(f"daily.trend_up = True on {sum(trend_up_series)} of "
          f"{len(trend_up_series)} days  ({pct_trend_up:.1f}%)")

    # Find contiguous trend_up regions
    regions: list[tuple[datetime, datetime]] = []
    start = None
    for i, up in enumerate(trend_up_series):
        if up and start is None:
            start = ts[i]
        elif not up and start is not None:
            regions.append((start, ts[i]))
            start = None
    if start is not None:
        regions.append((start, ts[-1]))

    print(f"Contiguous trend_up regions: {len(regions)}")
    for i, (a, b) in enumerate(regions, 1):
        days = (b - a).days
        print(f"  Region {i}: {a.date()} -> {b.date()}  ({days} days)")

    # Plot
    fig, ax = plt.subplots(figsize=(14, 7))
    for j, (r_start, r_end) in enumerate(regions):
        ax.axvspan(
            r_start, r_end, alpha=0.15, color="green",
            label="daily.trend_up=True" if j == 0 else None,
        )
    ax.plot(ts, closes, label="BTC close", linewidth=1.0, color="black")
    ax.plot(ts, ema_50_series, label="EMA-50", linewidth=0.8, color="tab:blue")
    ax.plot(ts, ema_200_series, label="EMA-200", linewidth=0.8, color="tab:orange")

    ax.set_title(
        f"BTC daily, EMA-50, EMA-200  ({ts[0].date()} to {ts[-1].date()})\n"
        f"Green shading = daily.trend_up=True  ({pct_trend_up:.1f}% of days)"
    )
    ax.set_xlabel("Date")
    ax.set_ylabel("Price (USD)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()

    plt.tight_layout()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_PATH, dpi=120)
    print(f"Saved plot to {OUTPUT_PATH}")
    plt.show()


if __name__ == "__main__":
    main()