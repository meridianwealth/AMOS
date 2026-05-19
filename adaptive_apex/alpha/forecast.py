from __future__ import annotations

from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.alpha.diagnostics import AlphaDiagnostics
from adaptive_apex.alpha.trend_regime import TrendRegimeModel
from adaptive_apex.alpha.breakout_entry import BreakoutEntryModel
from adaptive_apex.features.combine import FeatureBundle


class TrendBreakoutForecastModel(BaseAlphaModel):
    """
    First forward-looking alpha model for Adaptive Apex.

    This is still a rule-based forecast model, not a statistically
    calibrated production model. But it is correctly structured.
    """

    def __init__(
        self,
        min_target_bps: float = 150.0,
        min_stop_bps: float = 75.0,
        min_adx: float = 22.0,
        horizon_days: int = 15,
    ):
        self.regime_model = TrendRegimeModel(min_adx=min_adx)
        self.entry_model = BreakoutEntryModel()
        self.min_target_bps = float(min_target_bps)
        self.min_stop_bps = float(min_stop_bps)
        self.horizon_days = int(horizon_days)

    def diagnose(self, features: FeatureBundle) -> AlphaDiagnostics:
        """Explain alpha behaviour without changing trading behaviour."""
        regime = self.regime_model.assess(features)
        trigger = self.entry_model.assess(features)
        forecast = self.forecast(features)

        return AlphaDiagnostics(
            model_name="trend_breakout_v1",
            trend_up=bool(features.daily.trend_up),
            adx_14=float(features.daily.adx_14),
            adx_min=float(self.regime_model.min_adx),
            adx_pass=bool(features.daily.adx_14 >= self.regime_model.min_adx),
            adx_nonzero=bool(features.daily.adx_14 > 0.0),
            regime_valid=bool(regime.valid),
            regime_reason=regime.reason,
            regime_alignment=float(regime.regime_alignment),
            breakout_up=bool(features.h4.breakout_up),
            prev_high_available=bool(features.h4.prev_high_available),
            breakout_distance_bps=float(features.h4.breakout_distance_bps),
            range_expansion=bool(features.h4.range_expansion),
            volume_confirmed=bool(features.h4.volume_confirmed),
            trigger_valid=bool(trigger.triggered),
            trigger_reason=trigger.reason,
            trigger_quality=float(trigger.trigger_quality),
            direction_long=bool(forecast.direction == "long"),
            gross_edge_bps=float(forecast.gross_edge_bps),
            gross_edge_generated=bool(forecast.gross_edge_bps > 0.0),
            confidence=float(forecast.confidence),
        )

    def forecast(self, features: FeatureBundle) -> AlphaForecast:
        regime = self.regime_model.assess(features)
        trigger = self.entry_model.assess(features)

        if not regime.valid or not trigger.triggered:
            return AlphaForecast(
                direction="flat",
                gross_edge_bps=0.0,
                confidence=0.0,
                horizon_days=self.horizon_days,
                stop_bps=0.0,
                target_bps=0.0,
                regime_alignment=regime.regime_alignment,
                model_name="trend_breakout_v1",
            )

        d = features.daily
        h4 = features.h4

        regime_component = 80.0 * regime.regime_alignment
        trigger_component = 70.0 * trigger.trigger_quality
        volatility_penalty = max(0.0, (d.atr_pct - 3.0) * 10.0)

        raw_edge_bps = regime_component + trigger_component - volatility_penalty
        gross_edge_bps = max(0.0, raw_edge_bps)

        stop_bps = max(
            self.min_stop_bps,
            (h4.atr_20 / h4.close) * 10000.0 if h4.close > 0 else self.min_stop_bps,
        )

        target_bps = max(self.min_target_bps, gross_edge_bps)

        confidence = min(
            1.0,
            max(
                0.0,
                0.55 * regime.regime_alignment + 0.45 * trigger.trigger_quality,
            ),
        )

        return AlphaForecast(
            direction="long",
            gross_edge_bps=gross_edge_bps,
            confidence=confidence,
            horizon_days=self.horizon_days,
            stop_bps=stop_bps,
            target_bps=target_bps,
            regime_alignment=regime.regime_alignment,
            model_name="trend_breakout_v1",
        )