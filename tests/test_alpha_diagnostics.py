from dataclasses import asdict

from adaptive_apex.alpha.trend_breakout_v1 import TrendBreakoutForecastModel
from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.features.daily import DailyFeatures
from adaptive_apex.features.execution import ExecutionFeatures
from adaptive_apex.features.h4 import H4Features
from adaptive_apex.replay.replay_metrics import ReplayMetrics


def _features(*, trend_up=True, adx_14=0.0, breakout_up=False):
    return FeatureBundle(
        daily=DailyFeatures(
            close=100.0,
            ema_50=101.0,
            ema_200=99.0,
            adx_14=adx_14,
            atr_20=2.0,
            atr_pct=2.0,
            trend_up=trend_up,
            trend_strength=min(1.0, adx_14 / 50.0),
        ),
        h4=H4Features(
            close=100.0,
            highest_high_20=99.0 if breakout_up else 101.0,
            atr_20=2.0,
            true_range=1.0,
            volume=100.0,
            volume_sma_20=100.0,
            breakout_up=breakout_up,
            range_expansion=False,
            volume_confirmed=False,
            prev_high_available=True,
            breakout_distance_bps=((100.0 - (99.0 if breakout_up else 101.0)) / (99.0 if breakout_up else 101.0)) * 10000.0,
            zscore=0.0,
        ),
        execution=ExecutionFeatures(
            spread_bps=5.0,
            fees_bps=10.0,
            slippage_bps=0.0,
            eqs=89.0,
            tradeability_ok=True,
        ),
    )


def test_alpha_diagnostics_explains_adx_block_without_generating_edge():
    model = TrendBreakoutForecastModel()

    diag = model.diagnose(_features(adx_14=0.0, breakout_up=False))

    assert diag.trend_up is True
    assert diag.adx_pass is False
    assert diag.regime_valid is False
    assert diag.regime_reason == "DAILY_ADX_TOO_LOW"
    assert diag.trigger_valid is False
    assert diag.trigger_reason == "NO_4H_BREAKOUT"
    assert diag.direction_long is False
    assert diag.gross_edge_bps == 0.0
    assert diag.gross_edge_generated is False


def test_replay_metrics_aggregates_alpha_diagnostics():
    model = TrendBreakoutForecastModel()
    diag = asdict(model.diagnose(_features(adx_14=0.0, breakout_up=False)))

    metrics = ReplayMetrics()
    metrics.update(
        {
            "decision": {
                "action": "NO_TRADE",
                "alpha_diagnostics": diag,
                "cost": {"round_trip_cost_bps": 25.0},
                "economics": {
                    "expected_net_edge_bps": 0.0,
                    "realistic_net_edge_bps": 0.0,
                    "pass_trade": False,
                },
            }
        }
    )

    summary = metrics.summary()

    assert summary["events"] == 1
    assert summary["decision_counts"] == {"NO_TRADE": 1}
    assert summary["pass_trade_count"] == 0
    assert summary["alpha_diagnostics"]["trend_pass_count"] == 1
    assert summary["alpha_diagnostics"]["adx_pass_count"] == 0
    assert summary["alpha_diagnostics"]["gross_edge_generated_count"] == 0
    assert summary["alpha_diagnostics"]["regime_reason_counts"] == {"DAILY_ADX_TOO_LOW": 1}
    assert summary["alpha_diagnostics"]["trigger_reason_counts"] == {"NO_4H_BREAKOUT": 1}
