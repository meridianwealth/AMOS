"""
adaptive_apex/alpha/

Each strategy is a single file implementing BaseAlphaModel:
  - trend_breakout_v1.py — v1, measured null result, baseline
      MEASURED NULL RESULT annotated 2026-08-13: SOURCED at commit 87724ee
      (2026-05-22), whose message carries the full verdict — 255 candidate
      entries, +5.12 bps net, realization ~0.28, "retire v1, design v2 from a
      different premise". It ran through the NON-FABRICATING calibration path:
      two genuinely separate series (1d and 4h), daily features from daily bars
      and 4H from 4H, no cross-assignment. Recorded as a commit message rather
      than a ledger entry, which is why document searches missed it.
      R-BV-1, AS SCOPED BY D-1 (2026-08-13): its REPLAY/BACKTEST results are
      INVALID — the replay path computes both the _d and _4h families from one
      series. Its 2026-05-22 CALIBRATION result is NOT: that path fetched two
      genuinely distinct series, so the fabrication mechanism never operated
      and the run is outside the ruling. **The v1 kill is well-supported.**
      Invalidity attaches where the mechanism operated, not wherever a strategy
      read both families. Selectable throughout; the classification is on
      particular runs, not on the code.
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