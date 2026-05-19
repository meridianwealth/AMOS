"""
throwaway_indicator_engine.py

Verifies IndicatorEngine end-to-end:
1. Warmup gate refuses to produce events before 200 daily + 20 4H bars
2. After warmup, market_event dict is complete and valid
3. FeatureEngine.enrich() accepts the produced dict
4. liquidity_role validation rejects garbage values
5. Runtime updates work incrementally without breaking readiness

Run from project root:
    python throwaway_indicator_engine.py
"""

from datetime import datetime, timedelta, UTC
from random import Random

from adaptive_apex.research.bar_data import Bar
from adaptive_apex.indicators.indicator_engine import IndicatorEngine
from adaptive_apex.features.engine import FeatureEngine


def make_daily_bars(rng: Random, n: int) -> list[Bar]:
    bars = []
    ts = datetime(2023, 1, 1, tzinfo=UTC)
    price = 25_000.0

    for _ in range(n):
        drift = rng.uniform(-200.0, 300.0)
        close = max(1.0, price + drift)
        high = max(price, close) + rng.uniform(50.0, 400.0)
        low = min(price, close) - rng.uniform(50.0, 400.0)
        volume = rng.uniform(10_000.0, 50_000.0)

        bars.append(Bar(ts=ts, open=price, high=high, low=low, close=close, volume=volume))
        price = close
        ts += timedelta(days=1)

    return bars


def make_h4_bars(rng: Random, n: int) -> list[Bar]:
    bars = []
    ts = datetime(2023, 1, 1, tzinfo=UTC)
    price = 25_000.0

    for _ in range(n):
        drift = rng.uniform(-100.0, 150.0)
        close = max(1.0, price + drift)
        high = max(price, close) + rng.uniform(20.0, 200.0)
        low = min(price, close) - rng.uniform(20.0, 200.0)
        volume = rng.uniform(3_000.0, 20_000.0)

        bars.append(Bar(ts=ts, open=price, high=high, low=low, close=close, volume=volume))
        price = close
        ts += timedelta(hours=4)

    return bars


def main() -> None:
    rng = Random(42)
    engine = IndicatorEngine(symbol="BTC-USD", venue="coinbase")

    # 1. Warmup gate before any bars
    print("=" * 60)
    print("WARMUP STATUS (before any bars)")
    status = engine.warmup_status()
    for k, v in status.items():
        print(f"  {k}: {v}")
    assert not status["fully_ready"]

    try:
        engine.build_market_event(spread_bps=8.0, slippage_bps=4.0, liquidity_role="taker")
        raise AssertionError("Should have raised RuntimeError")
    except RuntimeError as e:
        print(f"\nWARMUP GATE correctly blocked: {e}")

    # 2. Load history
    print("\n" + "=" * 60)
    print("LOADING HISTORICAL BARS")

    daily_bars = make_daily_bars(rng, 210)
    h4_bars = make_h4_bars(rng, 30)

    for bar in daily_bars:
        engine.push_daily(bar)
    for bar in h4_bars:
        engine.push_h4(bar)

    print(f"  Daily bars pushed: {len(daily_bars)}")
    print(f"  4H bars pushed:    {len(h4_bars)}")

    # 3. Verify ready
    print("\nWARMUP STATUS (after loading history)")
    status = engine.warmup_status()
    for k, v in status.items():
        print(f"  {k}: {v}")
    assert status["fully_ready"]

    # 4. Build market event
    print("\n" + "=" * 60)
    print("MARKET EVENT")

    market_event = engine.build_market_event(
        spread_bps=9.5,
        slippage_bps=5.0,
        liquidity_role="taker",
    )

    required_keys = {
        "symbol", "venue", "liquidity_role",
        "close_d", "ema_50_d", "ema_200_d", "adx_14_d", "atr_20_d",
        "close_4h", "highest_high_20_4h", "atr_20_4h",
        "true_range_4h", "volume_4h", "volume_sma_20_4h",
        "spread_bps", "slippage_bps",
    }

    missing = required_keys - set(market_event.keys())
    assert not missing, f"Missing keys: {missing}"

    for k, v in market_event.items():
        print(f"  {k}: {v}")

    assert market_event["ema_200_d"] > 0
    assert market_event["ema_50_d"] > 0
    assert market_event["adx_14_d"] > 0
    assert market_event["atr_20_d"] > 0
    assert market_event["atr_20_4h"] > 0
    assert market_event["volume_sma_20_4h"] > 0
    assert market_event["liquidity_role"] == "taker"
    assert market_event["spread_bps"] == 9.5

    # 5. Feed into FeatureEngine
    print("\n" + "=" * 60)
    print("FEATURES (via FeatureEngine.enrich)")

    features = FeatureEngine().enrich(market_event)
    print(f"\n  daily:     {features.daily}")
    print(f"\n  h4:        {features.h4}")
    print(f"\n  execution: {features.execution}")

    # 6. Liquidity role guard
    print("\n" + "=" * 60)
    print("LIQUIDITY ROLE GUARD")

    try:
        engine.build_market_event(
            spread_bps=9.5, slippage_bps=5.0, liquidity_role="hardcoded_garbage"
        )
        raise AssertionError("Should have raised ValueError")
    except ValueError as e:
        print(f"  'hardcoded_garbage' correctly rejected: {e}")

    # 7. Runtime simulation
    print("\n" + "=" * 60)
    print("RUNTIME SIMULATION (3 new bar pairs)")

    rng2 = Random(99)
    for i in range(3):
        new_daily = make_daily_bars(rng2, 1)[0]
        new_h4 = make_h4_bars(rng2, 1)[0]

        engine.push_daily(new_daily)
        engine.push_h4(new_h4)

        assert engine.is_ready()

        event = engine.build_market_event(
            spread_bps=8.0 + i, slippage_bps=4.0, liquidity_role="taker"
        )
        print(f"\n  Bar {i+1}: close_d={event['close_d']:.2f}, "
              f"ema_200_d={event['ema_200_d']:.2f}, "
              f"adx_14_d={event['adx_14_d']:.2f}, "
              f"atr_20_4h={event['atr_20_4h']:.2f}")

    print("\n" + "=" * 60)
    print("ALL ASSERTIONS PASSED")


if __name__ == "__main__":
    main()