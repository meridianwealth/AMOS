from __future__ import annotations

from dataclasses import dataclass

from adaptive_apex.features.daily import DailyFeatures
from adaptive_apex.features.h4 import H4Features
from adaptive_apex.features.execution import ExecutionFeatures


@dataclass(frozen=True)
class FeatureBundle:
    daily: DailyFeatures
    h4: H4Features
    execution: ExecutionFeatures