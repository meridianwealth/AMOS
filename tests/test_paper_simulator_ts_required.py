import pytest

from adaptive_apex.runtime.paper_simulator import PaperBrokerSimulator


def _market_event(**overrides) -> dict:
    event = {
        "close": 100.0,
        "close_4h": 100.0,
        "spread_bps": 8.0,
        "fees_bps": 10.0,
        "slippage_bps": 5.0,
        "ts": "2026-07-28T00:00:00Z",
    }
    event.update(overrides)
    return event


def test_simulate_entry_uses_market_event_ts():
    sim = PaperBrokerSimulator()

    fill = sim.simulate_entry(
        symbol="BTC-USD", venue="kraken", quantity=1.0, market_event=_market_event()
    )

    assert fill["ts"] == "2026-07-28T00:00:00Z"


def test_simulate_entry_raises_without_ts_instead_of_reading_wall_clock():
    sim = PaperBrokerSimulator()
    event = _market_event()
    del event["ts"]

    with pytest.raises(KeyError):
        sim.simulate_entry(symbol="BTC-USD", venue="kraken", quantity=1.0, market_event=event)


def test_simulate_exit_raises_without_ts_instead_of_reading_wall_clock():
    sim = PaperBrokerSimulator()
    event = _market_event()
    del event["ts"]

    with pytest.raises(KeyError):
        sim.simulate_exit(symbol="BTC-USD", venue="kraken", quantity=1.0, market_event=event)
