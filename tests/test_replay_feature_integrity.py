from adaptive_apex.replay.replay_feature_enricher import ReplayFeatureEnricher
from adaptive_apex.features.h4 import H4FeatureBuilder


def _event(i: int, close: float, high: float | None = None, low: float | None = None) -> dict:
    high = close + 1.0 if high is None else high
    low = close - 1.0 if low is None else low
    return {
        "symbol": "BTC-USD",
        "venue": "replay",
        "ts": f"2026-03-01T00:{i:02d}:00Z",
        "open": close,
        "high": high,
        "low": low,
        "close": close,
        "price": close,
        "volume": 1000.0 + i,
        "open_d": close,
        "high_d": high,
        "low_d": low,
        "close_d": close,
        "volume_d": 1000.0 + i,
        "open_4h": close,
        "high_4h": high,
        "low_4h": low,
        "close_4h": close,
        "volume_4h": 1000.0 + i,
    }


def test_replay_adx_is_not_permanent_zero_after_history():
    enricher = ReplayFeatureEnricher()
    enriched = None

    for i in range(30):
        close = 100.0 + i
        enriched = enricher.enrich(_event(i, close, high=close + 2.0, low=close - 1.0))

    assert enriched is not None
    assert enriched["adx_14_d"] > 0.0


def test_breakout_uses_previous_window_not_current_bar():
    enricher = ReplayFeatureEnricher()

    for i in range(21):
        enriched = enricher.enrich(_event(i, 100.0, high=100.0, low=99.0))

    enriched = enricher.enrich(_event(22, 101.0, high=101.0, low=100.0))
    features = H4FeatureBuilder().build(enriched)

    assert features.prev_high_available is True
    assert features.highest_high_20 == 100.0
    assert features.breakout_up is True
    assert features.breakout_distance_bps > 0.0
