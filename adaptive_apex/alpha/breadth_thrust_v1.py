"""
adaptive_apex/alpha/breadth_thrust_v1.py

S023 — Breadth advance/decline (Zweig Breadth Thrust), v1.

Spec (scorecard row 114, col 2, verbatim): "Breadth advance/decline:
Advance/decline breadth thrust confirms broad participation; go long the
index | Params: A/D ratio thrust threshold; index proxy | Edge source:
Doubters of the move."

Params locked by Hussain (2026-07-31, Decision 1) — the standard, externally
-sourced Zweig Breadth Thrust definition, not an invented parameter:
  - 10-day EMA of Advances/(Advances+Declines) across the S&P 500 PIT
    universe (Section A) — precomputed upstream and supplied as
    features.daily.breadth_advance_pct (see features/daily.py).
  - Signal fires long when that EMA moves from below 0.40 to above 0.615
    within a 10-trading-day window.

Index proxy / traded instrument: ISUS (iShares MSCI USA Islamic UCITS ETF),
per the S023/S054 traded-instrument revision (STRATEGY_HISTORY.md SS23).

NOT specified anywhere in the spec, gate notes, or Hussain's decisions:
exit mechanics (stop/target/horizon). Gate 13 (Loss-boundedness) passes
this candidate as "bounded (defined stop/exit or single-entry)" — i.e. a
single entry with no averaging-down is itself the boundedness mechanism,
not a specific stop/target number. Every AlphaForecast the pipeline
accepts requires stop_bps/target_bps/horizon_days regardless (pipeline
contract, not a strategy-specific requirement) — trend_breakout_v1 and
mean_reversion_v2 both ship with author-chosen constructor defaults for
these, not externally-specified numbers, and this follows that same
established convention:
  - horizon_days=90: a Zweig Breadth Thrust is a medium-term bullish
    confirmation signal in the original research (multi-month forward
    performance), not a short-term trigger — 90 days (~1 quarter) is a
    deliberately moderate holding period, not the full 6-12mo horizon
    Zweig's own research measured.
  - stop_bps=800 (8%): wide enough not to be stopped out by ordinary
    index/ETF daily noise over a 90-day hold, while still bounded.
  - target_bps=1200 (12%): a plausible medium-term move consistent with
    (if conservative relative to) historically-cited post-thrust
    performance.
FLAGGED EXPLICITLY: these three are an engineering choice made to satisfy
the pipeline's contract, not a Hussain-approved locked value the way the
0.40/0.615 thresholds are. Revise if the backtest itself argues these are
miscalibrated.
"""

from __future__ import annotations

from collections import deque

from adaptive_apex.alpha.base import BaseAlphaModel
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.features.combine import FeatureBundle

MODEL_NAME = "breadth_thrust_v1"


class BreadthThrustModel(BaseAlphaModel):
    """
    Zweig Breadth Thrust — S023 v1.

    Stateful across sequential forecast() calls: holds a rolling window of
    the last WINDOW+1 daily breadth_advance_pct values to detect the
    "moved from below LOW_THRESHOLD to above HIGH_THRESHOLD within WINDOW
    trading days" pattern. Safe under StrategyTester's single-threaded,
    strictly-chronological event loop; not safe to share one instance
    across multiple independent event streams.
    """

    #: **MEASURED, not inferred.** The row's own `Strategy ID & version` cell,
    #: verbatim. The module header above already quoted its col-2 spec
    #: verbatim in 2026-07-31; this makes that link machine-checkable instead
    #: of a comment. `tests/test_scorecard_traceability.py` asserts the row
    #: text matches the mechanism, reading the workbook rather than a literal.
    #:
    #: This is the ONLY one of the five alpha models whose scorecard row is
    #: established. The other four declare `SCORECARD_ID_UNKNOWN`.
    scorecard_id = "S023 · v1.7"

    WINDOW: int = 10
    LOW_THRESHOLD: float = 0.40
    HIGH_THRESHOLD: float = 0.615

    def __init__(
        self,
        horizon_days: int = 90,
        stop_bps: float = 800.0,
        target_bps: float = 1200.0,
        base_confidence: float = 0.65,
    ):
        self.horizon_days = int(horizon_days)
        self.stop_bps = float(stop_bps)
        self.target_bps = float(target_bps)
        self.base_confidence = float(base_confidence)
        self._history: deque[float] = deque(maxlen=self.WINDOW + 1)

    def _flat_forecast(self, regime_alignment: float = 0.0) -> AlphaForecast:
        return AlphaForecast(
            direction="flat",
            gross_edge_bps=0.0,
            confidence=0.0,
            horizon_days=self.horizon_days,
            stop_bps=0.0,
            target_bps=0.0,
            regime_alignment=regime_alignment,
            model_name=MODEL_NAME,
            # DECLARED, not derived: the model's own rolling window.
            lookback=self.WINDOW,
        )

    def _thrust_triggered(self) -> bool:
        if len(self._history) < 2:
            return False
        today = self._history[-1]
        if today <= self.HIGH_THRESHOLD:
            return False
        # "within a 10-trading-day window": any of the WINDOW days strictly
        # before today dipped below LOW_THRESHOLD.
        prior = list(self._history)[:-1]
        return any(v < self.LOW_THRESHOLD for v in prior)

    def forecast(self, features: FeatureBundle) -> AlphaForecast:
        ratio = float(features.daily.breadth_advance_pct)
        self._history.append(ratio)

        if not self._thrust_triggered():
            return self._flat_forecast()

        # Extra thrust strength: how far above HIGH_THRESHOLD today's ratio
        # sits, saturating at ratio=1.0 (all names advancing at once).
        headroom = max(0.0, 1.0 - self.HIGH_THRESHOLD)
        excess = max(0.0, ratio - self.HIGH_THRESHOLD)
        saturation = min(1.0, excess / headroom) if headroom > 0 else 0.0

        gross_edge_bps = self.target_bps * (0.65 + 0.35 * saturation)
        confidence = min(1.0, self.base_confidence + 0.25 * saturation)

        return AlphaForecast(
            direction="long",
            gross_edge_bps=gross_edge_bps,
            confidence=confidence,
            horizon_days=self.horizon_days,
            stop_bps=self.stop_bps,
            target_bps=self.target_bps,
            regime_alignment=saturation,
            model_name=MODEL_NAME,
            # DECLARED, not derived: the model's own rolling window.
            lookback=self.WINDOW,
        )
