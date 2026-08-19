"""
adaptive_apex/alpha/trend_breakout_v1.py

Trend-breakout strategy (v1).

Consolidates what was previously split across three files:
  - forecast.py       (TrendBreakoutForecastModel)
  - trend_regime.py   (TrendRegimeModel + assessment)
  - breakout_entry.py (BreakoutEntryModel + assessment)

Status: MEASURED NULL RESULT. Realized gross edge ~37 bps over 255 entries
on 2023-2026 BTC data; realized net edge after 32 bps cost is statistically
indistinguishable from zero. Retained as a baseline that future strategies
must beat. Do not deploy capital. See commit 87724ee for the calibration
that established this verdict.

Pattern: Each strategy is a single file implementing BaseAlphaModel.
v2 follows the same pattern in adaptive_apex/alpha/mean_reversion_v2.py.
"""

from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.alpha.base import SCORECARD_ID_UNKNOWN, BaseAlphaModel
from adaptive_apex.alpha.diagnostics import AlphaDiagnostics
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.features.combine import FeatureBundle


#: The deepest input window this model computes on. **DECLARED, NEVER
#: DERIVED** — a value inferred from the feature names could silently
#: disagree with what the forecast actually consumed, and H1-1 exists to
#: catch exactly that disagreement.
LOOKBACK_BARS: int = 200


# ─────────────────────────────────────────────────────────────────────────────
# Regime assessment — v1-specific
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class TrendRegimeAssessment:
    valid: bool
    regime_alignment: float
    reason: str


class TrendRegimeModel:
    """
    DEMOTED IN PLACE 2026-08-13, by ruling.

    **TrendRegimeModel is a strategy-local filter. It is not SVC-024 and not
    its ancestor.** SVC-024 RegimeAssess was built fresh from the §35 spec —
    see `runtime/regime_assess.py`.

    Three things disqualified this class from becoming the service, each
    independently: its SHAPE is a boolean plus a scalar where §21 requires a
    distribution; its VOCABULARY is free-text reasons ("DAILY_TREND_NOT_UP",
    "DAILY_ADX_TOO_LOW", "OK"), none of which is a member of §21's closed
    set, which forbids free text; and its EVIDENCE BASE is trend_breakout_v1,
    whose backtest results are INVALID under R-BV-1.

    Not retired — it is load-bearing inside a registered strategy, and
    touching it is the replay track's territory. Not wrapped — wrapping would
    promote a disqualified shape into the service.

    Daily regime filter (v1).

    Valid regime requires:
      - long trend alignment (daily.trend_up = True)
      - sufficient ADX (>= min_adx)
    """

    def __init__(self, min_adx: float = 22.0):
        self.min_adx = float(min_adx)

    def assess(self, features: FeatureBundle) -> TrendRegimeAssessment:
        d = features.daily

        if not d.trend_up:
            return TrendRegimeAssessment(
                valid=False,
                regime_alignment=0.0,
                reason="DAILY_TREND_NOT_UP",
            )

        if d.adx_14 < self.min_adx:
            return TrendRegimeAssessment(
                valid=False,
                regime_alignment=0.25,
                reason="DAILY_ADX_TOO_LOW",
            )

        regime_alignment = min(
            1.0,
            max(
                0.0,
                0.5 * d.trend_strength + 0.5 * min(1.0, d.adx_14 / 35.0),
            ),
        )

        return TrendRegimeAssessment(
            valid=True,
            regime_alignment=regime_alignment,
            reason="OK",
        )


# ─────────────────────────────────────────────────────────────────────────────
# Breakout entry trigger — v1-specific
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class BreakoutEntryAssessment:
    triggered: bool
    trigger_quality: float
    reason: str


class BreakoutEntryModel:
    """
    4H trigger model for breakout continuation entries (v1).
    """

    def assess(self, features: FeatureBundle) -> BreakoutEntryAssessment:
        h4 = features.h4

        if not h4.breakout_up:
            return BreakoutEntryAssessment(
                triggered=False,
                trigger_quality=0.0,
                reason="NO_4H_BREAKOUT",
            )

        confirmation_count = int(h4.range_expansion) + int(h4.volume_confirmed)

        if confirmation_count == 0:
            return BreakoutEntryAssessment(
                triggered=False,
                trigger_quality=0.20,
                reason="BREAKOUT_NOT_CONFIRMED",
            )

        trigger_quality = 0.60 + (0.20 * confirmation_count)

        return BreakoutEntryAssessment(
            triggered=True,
            trigger_quality=min(1.0, trigger_quality),
            reason="OK",
        )


# ─────────────────────────────────────────────────────────────────────────────
# Forecast model — v1
# ─────────────────────────────────────────────────────────────────────────────

class TrendBreakoutForecastModel(BaseAlphaModel):
    """
    Trend-following breakout forecast (v1).

    Rule-based, not statistically calibrated. Combines a daily regime filter
    (trend + ADX) with a 4H breakout trigger to produce a long-only forecast.

    Empirically: this strategy class does not have enough realized edge to
    clear retail cost basis (~32 bps round-trip) on BTC spot. Kept as the
    baseline future strategies must beat.
    """

    #: **UNKNOWN — no scorecard row is established for this model.**
    #: The nearest candidate offered by the 2026-08-19 pass was S076
    #: (Donchian/Volatility Breakout, slot 3/5), and it does NOT match:
    #: S076 is a Donchian 20-55 channel with an ATR stop, while this model
    #: is a 20-bar high breakout behind a daily trend/ADX filter. That is
    #: inference from prose, not measurement, and writing it down would
    #: create a link the evidence does not support.
    scorecard_id = SCORECARD_ID_UNKNOWN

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
                # DECLARED: the model's DEEPEST input window governs. It
                # reads `trend_up` (a 200-bar EMA), `adx_14`, `atr_20` and
                # `highest_high_20`; a signal is only as identifiable as its
                # longest dependency, so 200 is the honest declaration and
                # 20 would understate what the forecast rests on.
                lookback=LOOKBACK_BARS,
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
            # DECLARED: the model's DEEPEST input window governs. It reads
            # `trend_up` (a 200-bar EMA), `adx_14`, `atr_20` and
            # `highest_high_20`; a signal is only as identifiable as its
            # longest dependency, so 200 is the honest declaration and 20
            # would understate what the forecast rests on.
            lookback=LOOKBACK_BARS,
        )