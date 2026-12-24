from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

from adaptive_apex.research.calibration_dataset import (
    CalibrationDataset,
    CalibrationRow,
    compute_all_bucket_stats,
    assign_simple_bucket,
)


class BucketStatsCostMismatch(ValueError):
    """Bucket statistics computed at a round-trip cost other than the model's
    own (or recording none) were offered to the model (CL-1236).

    Raised at the read, not repaired: re-deriving net figures from a different
    cost would hide which cost a caller meant, and the gross mean alone cannot
    say which statistics were fitted for which venue.
    """


@dataclass(frozen=True)
class BucketPrediction:
    bucket_key: str
    sample_count: int
    expected_return_bps: float
    expected_net_return_bps: float
    edge_to_cost: float
    hit_target_rate: float
    hit_stop_rate: float
    tradable: bool


class BucketModel:
    """
    Simple empirical edge model based on feature buckets.

    This is the first replacement for heuristic gross_edge_bps.
    """

    def __init__(
        self,
        round_trip_cost_bps: float,
        min_edge_to_cost: float,
        min_samples_per_bucket: int = 5,
    ):
        # CL-1236: `round_trip_cost_bps` and `min_edge_to_cost` carry NO
        # default. They were 80.0 and 1.5: the first is the round trip of the
        # Kraken schedule superseded on 2026-07-31 (the registry charges 160
        # now) and the second is not config's `gates.economics.min_edge_to_cost`
        # (2.0). A default would be a second, undated owner of both figures;
        # the caller passes them from their owners, as the cost registry's own
        # rule has it -- no default, no nearest match, no silent zero.
        cost = float(round_trip_cost_bps)
        # CL-1236: a NaN, infinite or negative cost would pass silently into
        # every bucket's net return and edge-to-cost; refused at construction.
        if not math.isfinite(cost) or cost < 0.0:
            raise ValueError(
                f"round_trip_cost_bps must be finite and >= 0, got {round_trip_cost_bps!r}")
        self.round_trip_cost_bps = cost
        self.min_samples_per_bucket = int(min_samples_per_bucket)
        self.min_edge_to_cost = float(min_edge_to_cost)

        self.bucket_stats: dict[str, dict] = {}

    def fit(self, dataset: CalibrationDataset) -> None:
        """Fit at THIS model's round-trip cost.

        CL-1236: this called `compute_all_bucket_stats(dataset)` with no cost,
        so every bucket's net return and edge-to-cost were computed at that
        function's 80 bps default whatever the model was built with; a model
        built at 160 admitted a 130 bps gross bucket as net +50, tradable.
        """
        self.bucket_stats = compute_all_bucket_stats(
            dataset, round_trip_cost_bps=self.round_trip_cost_bps)

    def _check_cost_basis(self, bucket_key: str, stats: dict) -> None:
        """Refuse statistics not computed at this model's cost (CL-1236).

        `bucket_stats` is a public attribute and `run_calibration` produces
        the same dicts at its own configured cost, so statistics can arrive
        by assignment as well as by `fit`. The figures this model reads
        (`avg_net_return_bps`, `edge_to_cost`) are only true at the cost they
        were computed at, which each dict now records.
        """
        basis = stats.get("round_trip_cost_bps")
        if basis is None or float(basis) != self.round_trip_cost_bps:
            raise BucketStatsCostMismatch(
                f"bucket {bucket_key!r}: statistics computed at round-trip cost "
                f"{basis!r} bps, model built at {self.round_trip_cost_bps!r} bps")

    def predict_row(self, row: CalibrationRow) -> Optional[BucketPrediction]:
        bucket_key = assign_simple_bucket(row)

        stats = self.bucket_stats.get(bucket_key)
        if not stats:
            return None
        self._check_cost_basis(bucket_key, stats)

        sample_count = int(stats["count"])
        expected_return_bps = float(stats["avg_return_bps"])
        expected_net_return_bps = float(stats["avg_net_return_bps"])
        edge_to_cost = float(stats["edge_to_cost"])
        hit_target_rate = float(stats["hit_target_rate"])
        hit_stop_rate = float(stats["hit_stop_rate"])

        tradable = (
            sample_count >= self.min_samples_per_bucket
            and expected_net_return_bps > 0.0
            and edge_to_cost >= self.min_edge_to_cost
        )

        return BucketPrediction(
            bucket_key=bucket_key,
            sample_count=sample_count,
            expected_return_bps=expected_return_bps,
            expected_net_return_bps=expected_net_return_bps,
            edge_to_cost=edge_to_cost,
            hit_target_rate=hit_target_rate,
            hit_stop_rate=hit_stop_rate,
            tradable=tradable,
        )