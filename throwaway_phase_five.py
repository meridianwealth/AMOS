from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.compliance.sharia import ShariaComplianceGate
from adaptive_apex.features.engine import FeatureEngine
from adaptive_apex.alpha.trend_breakout_v1 import TrendBreakoutForecastModel
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.runtime.economics import EconomicsEngine
from adaptive_apex.runtime.kernel import Kernel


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

market_event = {
    "symbol": "BTC-USD",
    "venue": "coinbase",
    "liquidity_role": "maker_like",

    # Daily inputs
    "close_d": 105.0,
    "ema_50_d": 100.0,
    "ema_200_d": 92.0,
    "adx_14_d": 28.0,
    "atr_20_d": 2.5,

    # 4H inputs
    "close_4h": 106.0,
    "highest_high_20_4h": 104.0,
    "atr_20_4h": 1.2,
    "true_range_4h": 1.8,
    "volume_4h": 1500.0,
    "volume_sma_20_4h": 900.0,

    # Execution inputs
    "spread_bps": 45,
    "slippage_bps": 20,
}

compliance = ShariaComplianceGate().evaluate(instrument)
features = FeatureEngine().enrich(market_event)
alpha = TrendBreakoutForecastModel().forecast(features)

cost = CostModel().estimate(
    venue=market_event["venue"],
    spread_bps=features.execution.spread_bps,
    slippage_bps=features.execution.slippage_bps,
    liquidity_role=market_event.get("liquidity_role", "maker_like"),
)

economics = EconomicsEngine().evaluate(alpha, cost)

decision = Kernel().decide(
    {
        "compliance": compliance,
        "features": features,
        "alpha": alpha,
        "cost": cost,
        "economics": economics,
    }
)

print("COMPLIANCE")
print(compliance)
print()

print("FEATURES")
print(features)
print()

print("ALPHA")
print(alpha)
print()

print("COST")
print(cost)
print()

print("ECONOMICS")
print(economics)
print()

print("DECISION")
print(decision)