from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.execution.cost_model import CostEstimate
from adaptive_apex.features.combine import FeatureBundle


@dataclass(frozen=True)
class PipelineDecision:
    action: str
    reasons: list[str]
    alpha: AlphaForecast
    cost: CostEstimate
    economics: Any


@dataclass(frozen=True)
class PipelineResult:
    status: str
    stage: str
    symbol: str
    venue: str
    compliance: Any
    features: FeatureBundle | None
    alpha: AlphaForecast | None
    cost: CostEstimate | None
    economics: Any
    decision: dict
    intent: dict | None