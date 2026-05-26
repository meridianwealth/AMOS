"""
adaptive_apex/alpha/

Each strategy is a single file implementing BaseAlphaModel:
  - trend_breakout_v1.py — v1, measured null result, baseline
  - mean_reversion_v2.py — v2, in development (Phase 3 done; Phase 5 will measure)
"""

from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.alpha.diagnostics import AlphaDiagnostics
from adaptive_apex.alpha.trend_breakout_v1 import (
    TrendBreakoutForecastModel,
    TrendRegimeAssessment,
    TrendRegimeModel,
    BreakoutEntryAssessment,
    BreakoutEntryModel,
)
from adaptive_apex.alpha.mean_reversion_v2 import MeanReversionForecastModel
from adaptive_apex.alpha.empirical_bucket_forecast import EmpiricalBucketForecastModel

__all__ = [
    "BaseAlphaModel",
    "AlphaForecast",
    "AlphaDiagnostics",
    "TrendBreakoutForecastModel",
    "TrendRegimeAssessment",
    "TrendRegimeModel",
    "BreakoutEntryAssessment",
    "BreakoutEntryModel",
    "MeanReversionForecastModel",
    "EmpiricalBucketForecastModel",
]