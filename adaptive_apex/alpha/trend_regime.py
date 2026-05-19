from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.features.combine import FeatureBundle


@dataclass(frozen=True)
class TrendRegimeAssessment:
    valid: bool
    regime_alignment: float
    reason: str


class TrendRegimeModel:
    """
    Daily regime filter.

    Valid regime requires:
    - long trend alignment
    - sufficient ADX
    - not obviously broken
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

        # bounded simple score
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