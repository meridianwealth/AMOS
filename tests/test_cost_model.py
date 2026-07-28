import pytest

from adaptive_apex.execution.cost_model import CostModel


def test_kraken_taker_resolves_to_measured_80bps_round_trip():
    cost = CostModel().estimate(
        venue="kraken",
        spread_bps=0.0,
        slippage_bps=0.0,
        liquidity_role="taker",
    )
    assert cost.fees_bps == 40.0
    assert cost.round_trip_cost_bps == 80.0


def test_missing_liquidity_role_raises_type_error():
    with pytest.raises(TypeError):
        CostModel().estimate(venue="kraken", spread_bps=0.0, slippage_bps=0.0)
