from __future__ import annotations

import math

from adaptive_apex.alpha.base import SCORECARD_ID_UNKNOWN, BaseAlphaModel
from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.research.bucket_model import BucketModel
from adaptive_apex.research.calibration_dataset import build_runtime_lookup_row


def _unit(x) -> float:
    """Clip into [0, 1]; a non-finite value is returned as NaN, never clipped
    to a bound (F286 / CL-1229)."""
    x = float(x)
    if not math.isfinite(x):
        return float("nan")
    return max(0.0, min(1.0, x))


class EmpiricalBucketForecastModel(BaseAlphaModel):
    """
    Alpha model powered by empirical bucket statistics.

    This model does not invent edge from weights.
    It looks up expected return from previously fitted bucket statistics.

    Important:
    - If a bucket has too few samples or is not tradable, return flat.
    - This is only as good as the calibration dataset used to fit the bucket model.
    """

    #: **UNKNOWN — no scorecard row is established for this model.** No
    #: candidate was found: the 2026-08-19 mechanism search over all 244
    #: rows returned nothing resembling an empirical-bucket lookup. That is
    #: an absence of evidence either way, recorded as unknown.
    scorecard_id = SCORECARD_ID_UNKNOWN

    def __init__(
        self,
        bucket_model: BucketModel,
        stop_bps: float = 113.2075471698113,
        target_bps: float = 150.0,
        horizon_days: int = 15,
    ):
        self.bucket_model = bucket_model
        self.stop_bps = float(stop_bps)
        self.target_bps = float(target_bps)
        self.horizon_days = int(horizon_days)

    def forecast(self, features: FeatureBundle) -> AlphaForecast:
        lookup_row = build_runtime_lookup_row(
            features=features,
            stop_bps=self.stop_bps,
            target_bps=self.target_bps,
        )

        prediction = self.bucket_model.predict_row(lookup_row)

        if prediction is None:
            return AlphaForecast(
                direction="flat",
                # A flat forecast computed no window. `None` is the
                # real answer, not a missing one.
                lookback=None,
                gross_edge_bps=0.0,
                confidence=0.0,
                horizon_days=0,
                stop_bps=0.0,
                target_bps=0.0,
                regime_alignment=0.0,
                model_name="empirical_bucket_v1",
            )

        if not prediction.tradable:
            return AlphaForecast(
                direction="flat",
                # A flat forecast computed no window. `None` is the
                # real answer, not a missing one.
                lookback=None,
                gross_edge_bps=0.0,
                confidence=0.0,
                horizon_days=0,
                stop_bps=0.0,
                target_bps=0.0,
                regime_alignment=0.0,
                model_name="empirical_bucket_v1",
            )

        # Confidence proxy:
        # use hit_target_rate, clipped into [0,1]
        # F286 / CL-1229: `max(0.0, min(1.0, nan))` is 1.0, so a NaN hit rate
        # became FULL confidence. A non-finite rate stays NaN and the
        # economics gate refuses it by name (NON_FINITE_INPUT).
        confidence = _unit(prediction.hit_target_rate)

        # Regime alignment proxy:
        # use edge-to-cost scaled into [0,1]
        regime_alignment = _unit(prediction.edge_to_cost / 3.0)

        return AlphaForecast(
            direction="long",
            gross_edge_bps=float(prediction.expected_return_bps),
            confidence=confidence,
            horizon_days=self.horizon_days,
            stop_bps=self.stop_bps,
            target_bps=self.target_bps,
            regime_alignment=regime_alignment,
            model_name="empirical_bucket_v1",
        )