from adaptive_apex.replay.replay_feature_enricher import ReplayFeatureEnricher
from adaptive_apex.features.h4 import H4FeatureBuilder


def _event(i: int, close: float, high: float | None = None,
           low: float | None = None, suffix: str = "_4h") -> dict:
    """One bar at ONE resolution.

    This fixture used to write `close_d` AND `close_4h` from a single close —
    the R-BV-1 fabrication reproduced in a fixture, which also hid whatever
    the enricher itself emitted underneath. It now writes one suffix, the one
    the enricher under test was given.
    """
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
        f"open{suffix}": close,
        f"high{suffix}": high,
        f"low{suffix}": low,
        f"close{suffix}": close,
        f"volume{suffix}": 1000.0 + i,
    }


def test_replay_adx_is_not_permanent_zero_after_history():
    # The daily family, because adx_14_d is a daily-family field. The fixture
    # no longer writes BOTH families onto the event before enriching: it wrote
    # `close_d` and `close_4h` from one close, which is the R-BV-1 fabrication
    # reproduced in a fixture, and it made the enricher's own emission
    # invisible under it.
    enricher = ReplayFeatureEnricher("1d")
    enriched = None

    for i in range(30):
        close = 100.0 + i
        enriched = enricher.enrich(_event(i, close, high=close + 2.0, low=close - 1.0, suffix="_d"))

    assert enriched is not None
    assert enriched["adx_14_d"] > 0.0


def test_breakout_uses_previous_window_not_current_bar():
    enricher = ReplayFeatureEnricher("4h")

    for i in range(21):
        enriched = enricher.enrich(_event(i, 100.0, high=100.0, low=99.0))

    enriched = enricher.enrich(_event(22, 101.0, high=101.0, low=100.0))
    features = H4FeatureBuilder().build(enriched)

    assert features.prev_high_available is True
    assert features.highest_high_20 == 100.0
    assert features.breakout_up is True
    assert features.breakout_distance_bps > 0.0
