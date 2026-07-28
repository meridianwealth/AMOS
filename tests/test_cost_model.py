"""CostModel's contract after Milestone 4.

`estimate()` no longer accepts a spread, a slippage or a liquidity_role. It
takes the tuple the registry needs and returns what the registry resolved.
The two assertions these tests have always made — Kraken taker prices at
40bps/side, 80bps round trip, and the call fails loudly rather than silently
defaulting — are unchanged; what fails loudly is now an unlisted venue rather
than an omitted liquidity_role.
"""

from datetime import date

import pytest

from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import CostScheduleAbsent

AS_OF = date(2026, 6, 15)


def _estimate(**overrides):
    kwargs = dict(
        instrument_id="BTC-USD",
        venue="kraken",
        account_class="retail_spot",
        size_usd=1000.0,
        as_of=AS_OF,
    )
    kwargs.update(overrides)
    return CostModel().estimate(**kwargs)


def test_kraken_taker_resolves_to_measured_80bps_round_trip():
    cost = _estimate()

    assert cost.fees_bps == 40.0
    assert cost.round_trip_cost_bps == 80.0
    assert cost.entry_cost_bps == 40.0
    assert cost.exit_cost_bps == 40.0


def test_liquidity_role_is_reported_by_the_schedule_not_the_caller():
    cost = _estimate()

    assert cost.liquidity_role == "taker"
    with pytest.raises(TypeError):
        _estimate(liquidity_role="maker_like")


def test_unlisted_venue_raises_rather_than_defaulting():
    with pytest.raises(CostScheduleAbsent):
        _estimate(venue="coinbase")


def test_estimate_carries_schedule_provenance():
    cost = _estimate()

    assert cost.schedule_id == "KRAKEN_BTC_USD_SPOT_TAKER"
    assert cost.schedule_version == "1"
    assert cost.schedule_effective_from == "2026-05-31"
    assert cost.schedule_recorded_at == "2026-05-31"
    assert cost.as_of == "2026-06-15"
    assert set(cost.source_values) == {"BUY", "SELL_TO_CLOSE"}
    assert cost.source_values["BUY"]["commission"]["bps"] == 40.0
