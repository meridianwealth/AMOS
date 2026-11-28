from random import Random

from adaptive_apex.features.engine import FeatureEngine
from adaptive_apex.research.forward_outcomes import compute_forward_outcome
from adaptive_apex.research.calibration_dataset import (
    CalibrationDataset,
    build_calibration_row,
    compute_all_bucket_stats,
)
from adaptive_apex.research.bucket_model import BucketModel
from adaptive_apex.alpha.empirical_bucket_forecast import EmpiricalBucketForecastModel


def make_market_event(rng: Random, i: int) -> dict:
    base_close_d = 100.0 + rng.uniform(-5.0, 10.0)
    ema_200_d = base_close_d - rng.uniform(6.0, 14.0)
    ema_50_d = ema_200_d + rng.uniform(1.0, 12.0)
    close_d = max(base_close_d, ema_50_d + rng.uniform(-1.0, 6.0))

    adx_14_d = rng.uniform(18.0, 38.0)
    atr_20_d = rng.uniform(1.2, 3.2)

    close_4h = close_d + rng.uniform(-0.5, 2.0)
    highest_high_20_4h = close_4h - rng.uniform(-0.5, 2.0)
    atr_20_4h = rng.uniform(0.7, 1.8)
    true_range_4h = atr_20_4h * rng.uniform(0.7, 1.8)

    volume_sma_20_4h = rng.uniform(800.0, 1400.0)
    volume_4h = volume_sma_20_4h * rng.uniform(0.7, 1.9)

    spread_bps = rng.uniform(6.0, 18.0)
    slippage_bps = rng.uniform(2.0, 10.0)

    return {
        "symbol": f"BTC-USD-{i}",
        "venue": "coinbase",
        "liquidity_role": "maker_like",

        "close_d": close_d,
        "ema_50_d": ema_50_d,
        "ema_200_d": ema_200_d,
        "adx_14_d": adx_14_d,
        "atr_20_d": atr_20_d,

        "close_4h": close_4h,
        "highest_high_20_4h": highest_high_20_4h,
        "atr_20_4h": atr_20_4h,
        "true_range_4h": true_range_4h,
        "volume_4h": volume_4h,
        "volume_sma_20_4h": volume_sma_20_4h,

        "spread_bps": spread_bps,
        "slippage_bps": slippage_bps,
    }


def make_future_prices(rng: Random, entry_price: float, upward_bias: float) -> list[float]:
    prices = []
    px = entry_price

    for _ in range(8):
        step = rng.uniform(-0.7, 0.9) + upward_bias
        px = max(1.0, px + step)
        prices.append(round(px, 4))

    return prices


def main() -> None:
    rng = Random(42)
    dataset = CalibrationDataset()
    feature_engine = FeatureEngine()

    stop_bps = 113.2075471698113
    target_bps = 150.0

    # Build synthetic calibration dataset
    for i in range(50):
        market_event = make_market_event(rng, i)
        features = feature_engine.enrich(market_event)

        entry_price = float(market_event["close_4h"])

        upward_bias = 0.0
        if features.daily.trend_strength > 0.55:
            upward_bias += 0.10
        if features.h4.breakout_up:
            upward_bias += 0.08
        if features.h4.range_expansion:
            upward_bias += 0.05
        if features.h4.volume_confirmed:
            upward_bias += 0.05

        future_prices = make_future_prices(rng, entry_price, upward_bias)

        outcome = compute_forward_outcome(
            entry_price=entry_price,
            future_prices=future_prices,
            stop_bps=stop_bps,
            target_bps=target_bps,
        )

        row = build_calibration_row(
            features=features,
            outcome=outcome,
            stop_bps=stop_bps,
            target_bps=target_bps,
        )
        dataset.add_row(row)

    print("DATASET SIZE")
    print(len(dataset))
    print()

    print("BUCKET STATS")
    stats = compute_all_bucket_stats(dataset, round_trip_cost_bps=32.0)
    for bucket, values in stats.items():
        print(bucket, values)
    print()

    # Fit bucket model
    bucket_model = BucketModel(
        round_trip_cost_bps=32.0,
        min_samples_per_bucket=3,
        min_edge_to_cost=1.5,
    )
    bucket_model.fit(dataset)

    # Pick one fresh runtime event
    runtime_event = make_market_event(rng, 999)
    runtime_features = feature_engine.enrich(runtime_event)

    empirical_model = EmpiricalBucketForecastModel(
        bucket_model=bucket_model,
        stop_bps=stop_bps,
        target_bps=target_bps,
        horizon_days=15,
    )

    alpha = empirical_model.forecast(runtime_features)

    print("RUNTIME FEATURES")
    print(runtime_features)
    print()

    print("EMPIRICAL ALPHA FORECAST")
    print(alpha)


if __name__ == "__main__":
    main()