from __future__ import annotations

from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.features.daily import DailyFeatureBuilder
from adaptive_apex.features.h4 import H4FeatureBuilder
from adaptive_apex.features.execution import ExecutionFeatureBuilder


class FeatureEngine:
    """
    Orchestrates the feature builders and returns a typed FeatureBundle.
    """

    def __init__(self):
        self.daily_builder = DailyFeatureBuilder()
        self.h4_builder = H4FeatureBuilder()
        self.execution_builder = ExecutionFeatureBuilder()

    def enrich(self, market_event: dict) -> FeatureBundle:
        daily = self.daily_builder.build(market_event)
        h4 = self.h4_builder.build(market_event)
        execution = self.execution_builder.build(market_event)

        return FeatureBundle(
            daily=daily,
            h4=h4,
            execution=execution,
        )