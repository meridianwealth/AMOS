from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.features.combine import FeatureBundle


@dataclass(frozen=True)
class BreakoutEntryAssessment:
    triggered: bool
    trigger_quality: float
    reason: str


class BreakoutEntryModel:
    """
    4H trigger model for breakout continuation entries.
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