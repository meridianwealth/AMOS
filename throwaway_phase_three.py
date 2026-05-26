from adaptive_apex.features.engine import FeatureEngine
from adaptive_apex.alpha.trend_breakout_v1 import TrendBreakoutForecastModel

market_event = {
    "symbol": "BTC-USD",
    "venue": "coinbase",
    "liquidity_role": "maker_like",

    "close_d": 105.0,
    "ema_50_d": 100.0,
    "ema_200_d": 92.0,
    "adx_14_d": 28.0,
    "atr_20_d": 2.5,

    "close_4h": 106.0,
    "highest_high_20_4h": 104.0,
    "atr_20_4h": 1.2,
    "true_range_4h": 1.8,
    "volume_4h": 1500.0,
    "volume_sma_20_4h": 900.0,

    "spread_bps": 8.0,
    "slippage_bps": 4.0,
}

features = FeatureEngine().enrich(market_event)
alpha = TrendBreakoutForecastModel().forecast(features)

print(alpha)