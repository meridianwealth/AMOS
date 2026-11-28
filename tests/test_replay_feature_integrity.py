import pytest

from adaptive_apex.replay.replay_feature_enricher import (
    InstrumentSwitched,
    MultiResolutionFeatureEnricher,
    ReplayFeatureEnricher,
)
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


# ═════════════════ THE INSTRUMENT GUARD (act 0b, 2026-08-18)


def test_one_enricher_refuses_a_mid_stream_instrument_switch():
    """**THE PROBE.** Five BTC bars then one ETH bar used to produce
    `ema_50_d = 15900.0` and `atr_14_d = 3222.0` — a volatility manufactured
    from the 16500-to-1200 asset change, with no error anywhere.
    """
    enricher = ReplayFeatureEnricher("1d")
    for i in range(5):
        enricher.enrich(_event(i, 16500.0, high=16600.0, low=16400.0,
                               suffix="_d"))

    eth = _event(5, 1200.0, high=1210.0, low=1190.0, suffix="_d")
    eth["symbol"] = "ETH-USD"
    with pytest.raises(InstrumentSwitched) as exc:
        enricher.enrich(eth)

    assert "BTC-USD" in str(exc.value) and "ETH-USD" in str(exc.value)
    assert len(enricher.closes) == 5, (
        "the refused bar was appended anyway — the guard reports a switch it "
        "has already let corrupt the window")


def test_the_merge_refuses_a_switch_even_though_no_window_fuses():
    """**The MultiResolution level, and why it is guarded separately.**

    Each per-resolution enricher is fed from one file and never fuses a
    window. The corruption is that families from two instruments get merged
    under ONE symbol, which no per-resolution guard can see — so the check
    lives where the merged event is, and that event carries the symbol
    already (`replay_runner.py:156`).
    """
    class _Bar:
        def __init__(self, px):
            self.close = self.high = self.low = px
            self.volume = 1000.0

    merger = MultiResolutionFeatureEnricher(("1d",))
    merger.enrich({"symbol": "BTC-USD"}, bars={"1d": _Bar(16500.0)},
                  advanced=("1d",))
    with pytest.raises(InstrumentSwitched):
        merger.enrich({"symbol": "ETH-USD"}, bars={"1d": _Bar(1200.0)},
                      advanced=("1d",))


def test_a_bar_naming_no_instrument_does_not_fire_the_guard():
    """**The control that keeps two legitimate callers working.**

    Without it the guard would refuse the callers it exists to protect, and
    both probes above would still pass — a guard that raises on everything
    catches every switch.

    (1) `MultiResolutionFeatureEnricher` hands each per-resolution enricher a
    bare `{close, high, low, volume}`; (2) `run_strategy_tester --symbol`
    relabels every bar CONSISTENTLY, which `csv_replay_adapter.py:104-109`
    documents as legitimate, so the symbol never switches mid-stream.
    """
    enricher = ReplayFeatureEnricher("1d")
    for i in range(5):
        bar = _event(i, 100.0 + i, suffix="_d")
        del bar["symbol"]
        enricher.enrich(bar)
    assert len(enricher.closes) == 5 and enricher.symbol is None

    # And a consistently relabelled stream — the --symbol override — passes.
    relabelled = ReplayFeatureEnricher("1d")
    for i in range(5):
        bar = _event(i, 100.0 + i, suffix="_d")
        bar["symbol"] = "RENAMED"
        relabelled.enrich(bar)
    assert relabelled.symbol == "RENAMED" and len(relabelled.closes) == 5
