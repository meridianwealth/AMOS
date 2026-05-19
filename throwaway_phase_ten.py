from datetime import datetime, timedelta, UTC
from random import Random

from adaptive_apex.research.bar_data import Bar
from adaptive_apex.research.real_calibration_builder import RealCalibrationBuilder
from adaptive_apex.research.calibration_dataset import compute_all_bucket_stats
from adaptive_apex.research.bucket_model import BucketModel


def make_synthetic_daily_bars(rng: Random, n: int) -> list[Bar]:
    bars = []
    ts = datetime(2024, 1, 1, tzinfo=UTC)
    price = 100.0

    for _ in range(n):
        drift = 0.15
        shock = rng.uniform(-1.0, 1.2)
        close = max(1.0, price + drift + shock)
        high = max(price, close) + rng.uniform(0.1, 0.8)
        low = min(price, close) - rng.uniform(0.1, 0.8)
        volume = rng.uniform(1000.0, 3000.0)

        bars.append(
            Bar(
                ts=ts,
                open=price,
                high=high,
                low=low,
                close=close,
                volume=volume,
            )
        )

        price = close
        ts += timedelta(days=1)

    return bars


def make_synthetic_h4_bars(rng: Random, n: int) -> list[Bar]:
    bars = []
    ts = datetime(2024, 1, 1, tzinfo=UTC)
    price = 100.0

    for _ in range(n):
        drift = 0.05
        shock = rng.uniform(-0.8, 1.0)
        close = max(1.0, price + drift + shock)
        high = max(price, close) + rng.uniform(0.05, 0.5)
        low = min(price, close) - rng.uniform(0.05, 0.5)
        volume = rng.uniform(500.0, 2000.0)

        bars.append(
            Bar(
                ts=ts,
                open=price,
                high=high,
                low=low,
                close=close,
                volume=volume,
            )
        )

        price = close
        ts += timedelta(hours=4)

    return bars


def main() -> None:
    rng = Random(42)

    daily_bars = make_synthetic_daily_bars(rng, 220)
    h4_bars = make_synthetic_h4_bars(rng, 500)

    builder = RealCalibrationBuilder(
        stop_bps=113.2075471698113,
        target_bps=150.0,
        forward_horizon_bars=8,
        spread_bps=8.0,
        slippage_bps=4.0,
        fees_bps=10.0,
    )

    dataset = builder.build_dataset(
        daily_bars=daily_bars,
        h4_bars=h4_bars,
    )

    print("DATASET SIZE")
    print(len(dataset))
    print()

    print("FIRST 5 ROWS")
    for row in dataset.rows[:5]:
        print(row)
    print()

    print("BUCKET STATS")
    stats = compute_all_bucket_stats(dataset, round_trip_cost_bps=32.0)
    for bucket, values in stats.items():
        print(bucket, values)
    print()

    model = BucketModel(
        round_trip_cost_bps=32.0,
        min_samples_per_bucket=3,
        min_edge_to_cost=1.5,
    )
    model.fit(dataset)

    print("FIRST 5 PREDICTIONS")
    for row in dataset.rows[:5]:
        print(model.predict_row(row))


if __name__ == "__main__":
    main()