"""
adaptive_apex/alpha/ema_regime_v3.py

EMA-200 regime allocation model (v3).

Rule: LONG when daily close > 200-period EMA; FLAT (cash) otherwise.

Indicator choice (EMA, not SMA) is mechanism-driven, committed by Meridian:
an EMA tracks price faster than the equal-weighted SMA, so the regime exits a
crash sooner and re-enters a recovery sooner. Whether that faster tracking is a
real, repeatable edge — and who the persistent counterparty is — is the §4
question Meridian must answer before v3 is approvable. Backtest numbers alone
do not approve it.

Reads daily.ema_200 from the FeatureBundle (a true continuous EMA, computed by
the feature pipeline / equity-curve tester).

Evaluated on the equity curve (return-per-maxDD vs buy-and-hold), never
trade-by-trade. This is an allocation rule, not an entry/exit strategy.
"""
from __future__ import annotations

from adaptive_apex.alpha.base import SCORECARD_ID_UNKNOWN, BaseAlphaModel
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.features.combine import FeatureBundle


class EmaRegimeV3(BaseAlphaModel):
    """
    Long/cash regime allocation based on price vs 200-period EMA.

    Not a trade-by-trade strategy: stop_bps and target_bps are not meaningful
    here. The allocation decision is binary — LONG or FLAT — updated daily.
    """

    #: **UNKNOWN — no scorecard row is established for this model, and that
    #: is the finding this whole act exists to surface.** This model was
    #: ruled into `strategy.active` on 2026-08-18; the 2026-08-19 pass then
    #: found its four nearest analogues — MAF01, S211, S155, S172, all
    #: price-vs-200MA — were REJECTED by the panel, and none is slotted.
    #: Those four are inference from prose, not measurement, so none is
    #: recorded here. What IS recorded is that nothing links this model to
    #: an approved row.
    scorecard_id = SCORECARD_ID_UNKNOWN

    MODEL_NAME = "ema_regime_v3"
    #: The window this model computes on. **DECLARED, NEVER DERIVED.**
    #: It reads `daily.ema_200`; a value inferred from that name could
    #: silently disagree with the feature actually consumed, and H1-1 exists
    #: to catch exactly that disagreement.
    LOOKBACK_BARS: int = 200

    # Gross edge estimate for the LONG regime vs FLAT cash.
    # Conservative placeholder; not used by the economics gate in the
    # equity-curve evaluation path (that path measures the curve directly).
    _LONG_GROSS_EDGE_BPS = 20.0

    def classify(self, close: float, ema_200: float) -> str:
        """Return 'long' if close > ema_200, else 'flat'."""
        if ema_200 <= 0.0:
            raise ValueError(
                "ema_200 must be > 0. Likely caused by missing feature computation. "
                "Ensure the feature pipeline populates daily.ema_200 before calling."
            )
        return "long" if close > ema_200 else "flat"

    def forecast(self, features: FeatureBundle) -> AlphaForecast:
        direction = self.classify(features.daily.close, features.daily.ema_200)
        return AlphaForecast(
            direction=direction,
            gross_edge_bps=self._LONG_GROSS_EDGE_BPS if direction == "long" else 0.0,
            confidence=1.0 if direction == "long" else 0.0,
            horizon_days=1,
            stop_bps=0.0,
            target_bps=0.0,
            regime_alignment=1.0 if direction == "long" else 0.0,
            model_name=self.MODEL_NAME,
            # DECLARED: this model reads `daily.ema_200`, so 200 bars is
            # the window it computed on. Stated by the model rather than
            # inferred from the feature name, which could drift apart.
            lookback=self.LOOKBACK_BARS,
        )
