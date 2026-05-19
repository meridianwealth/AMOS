from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from adaptive_apex.research.calibration_dataset import (
    CalibrationDataset,
    CalibrationRow,
    compute_all_bucket_stats,
    assign_simple_bucket,
)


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
        round_trip_cost_bps: float = 32.0,
        min_samples_per_bucket: int = 5,
        min_edge_to_cost: float = 1.5,
    ):
        self.round_trip_cost_bps = float(round_trip_cost_bps)
        self.min_samples_per_bucket = int(min_samples_per_bucket)
        self.min_edge_to_cost = float(min_edge_to_cost)

        self.bucket_stats: dict[str, dict] = {}

    def fit(self, dataset: CalibrationDataset) -> None:
        self.bucket_stats = compute_all_bucket_stats(dataset)

    def predict_row(self, row: CalibrationRow) -> Optional[BucketPrediction]:
        bucket_key = assign_simple_bucket(row)

        stats = self.bucket_stats.get(bucket_key)
        if not stats:
            return None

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