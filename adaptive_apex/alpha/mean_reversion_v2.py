"""
adaptive_apex/alpha/mean_reversion_v2.py

Mean-reversion strategy (v2).

Hypothesis: BTC mean-reverts after sharp drops within larger uptrends.
Buy when (a) the daily trend is up AND (b) the current 4H close is K
standard deviations below its recent close distribution.

Why this might survive arbitrage where v1 didn't:
- v1 bet on momentum continuation (textbook, heavily arbed)
- v2 bets on overshoot reversion (behaviorally harder to execute,
  potentially less crowded among retail systems)

Status: NOT YET MEASURED. Calibration will be run in Phase 5 of the
v2 build-out. Spec recorded in commit messages (Phase 1, 2, 3).

KILL CRITERIA (set in advance, do not relax after measurement):
  1. Fewer than 100 entries in calibration window  -> too rare to trust
  2. Realized gross edge < 60 bps in largest bucket -> insufficient edge
  3. Hit-target rate < 45% in largest bucket        -> reversion broken
  4. Realization ratio < 0.20                       -> model uncalibrated

If kill criteria fire: retire v2, move to a different premise (likely
macro-conditioned allocation per the Phase-0 candidate list).
"""

from __future__ import annotations

from adaptive_apex.alpha.base import SCORECARD_ID_UNKNOWN, BaseAlphaModel
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.features.combine import FeatureBundle


class MeanReversionForecastModel(BaseAlphaModel):
    """
    Long-only mean-reversion forecast for BTC spot.

    Entry conditions (ALL must be true):
      1. features.daily.trend_up == True
         (close > ema_200 AND ema_50 > ema_200; shared with v1)
      2. features.h4.zscore <= -zscore_threshold
         (current 4H close is K stddevs below the prior 12-bar close mean)

    Exit:
      - target_bps (fixed) above entry
      - stop_bps (fixed) below entry
      - or time-exit at horizon_days

    Forecast magnitude:
      - zscore_component: scales with how much more extreme than threshold.
        At zscore == -threshold, contributes 0. Saturates at 80 bps when
        zscore <= -(threshold + zscore_saturation_excess).
      - trend_component: up to 70 bps proportional to daily.trend_strength.
      - Total gross_edge_bps capped at ~150 (same ceiling as v1, for
        comparable measurement scale).

    NOTE: the spec also included a third entry condition — "daily trend
    was up throughout the lookback window" — to avoid catching falling
    knives during regime breaks. v2.0 does NOT implement this guard.
    The single-point daily.trend_up check captures the trend AT the
    moment of entry; it doesn't verify trend stability across the
    preceding 48 hours. If measurement shows an unusually high hit_stop
    rate, this is a likely contributor — would be addressed in v2.1.
    """

    #: **UNKNOWN — no scorecard row is established for this model.**
    #: Candidates offered by the 2026-08-19 pass were S021 (Bollinger Mean
    #: Reversion, review) and S199 (RSI Mean Reversion, reject); neither was
    #: matched against this model's actual entry rule, and neither is
    #: slotted. Inference from prose, not measurement.
    scorecard_id = SCORECARD_ID_UNKNOWN

    def __init__(
        self,
        zscore_threshold: float = 2.0,       # K — minimum |zscore| to fire
        zscore_saturation_excess: float = 2.0,  # zscore-K at which edge component saturates
        target_bps: float = 250.0,
        stop_bps: float = 113.0,
        horizon_days: int = 15,
    ):
        self.zscore_threshold = float(zscore_threshold)
        self.zscore_saturation_excess = float(zscore_saturation_excess)
        self.target_bps = float(target_bps)
        self.stop_bps = float(stop_bps)
        self.horizon_days = int(horizon_days)

    def forecast(self, features: FeatureBundle) -> AlphaForecast:
        d = features.daily
        h4 = features.h4

        regime_ok = bool(d.trend_up)
        # zscore is negative when close is below mean. We fire when it
        # drops at or below -threshold (e.g., -2.0). Defensive parens:
        zscore_triggered = h4.zscore <= -self.zscore_threshold

        if not regime_ok or not zscore_triggered:
            return AlphaForecast(
                direction="flat",
                # A flat forecast computed no window. `None` is the
                # real answer, not a missing one.
                lookback=None,
                gross_edge_bps=0.0,
                confidence=0.0,
                horizon_days=self.horizon_days,
                stop_bps=0.0,
                target_bps=0.0,
                regime_alignment=float(d.trend_strength) if regime_ok else 0.0,
                model_name="mean_reversion_v2",
            )

        # Both conditions fire — produce forecast.
        # zscore_excess: how much MORE extreme than the threshold.
        # zscore = -2.0 -> excess = 0.0 (just-barely triggered)
        # zscore = -4.0 -> excess = 2.0 (saturation: max zscore_component)
        zscore_excess = max(0.0, -h4.zscore - self.zscore_threshold)
        zscore_saturation = min(1.0, zscore_excess / self.zscore_saturation_excess)

        zscore_component = 80.0 * zscore_saturation
        trend_component = 70.0 * float(d.trend_strength)

        gross_edge_bps = max(0.0, zscore_component + trend_component)

        # Confidence: heavier weight on overshoot magnitude than on trend.
        # The hypothesis is about overshoot, not trend.
        confidence = min(
            1.0,
            max(
                0.0,
                0.6 * zscore_saturation + 0.4 * float(d.trend_strength),
            ),
        )

        return AlphaForecast(
            direction="long",
            gross_edge_bps=gross_edge_bps,
            confidence=confidence,
            horizon_days=self.horizon_days,
            stop_bps=self.stop_bps,
            target_bps=self.target_bps,
            regime_alignment=float(d.trend_strength),
            model_name="mean_reversion_v2",
        )