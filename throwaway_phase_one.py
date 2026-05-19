from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.compliance.sharia import ShariaComplianceGate

instrument = InstrumentSpec(
    symbol="BTC-USD",
    asset_class="crypto",
    instrument_type="spot",
    venue="coinbase",
    sharia_approved=True,
    spot_only=True,
    uses_leverage=False,
    swap_free=False,
    purification_required=False,
)

compliance = ShariaComplianceGate().evaluate(instrument)
print(compliance)

alpha = AlphaForecast(
    direction="long",
    gross_edge_bps=180.0,
    confidence=0.72,
    horizon_days=15,
    stop_bps=90.0,
    target_bps=180.0,
    regime_alignment=0.8,
    model_name="trend_breakout_v1",
)

cost = CostModel().estimate(
    venue="coinbase",
    spread_bps=8.0,
    slippage_bps=4.0,
    liquidity_role="maker_like",
)

econ = EconomicsEngine().evaluate(alpha, cost)
print(cost)
print(econ)