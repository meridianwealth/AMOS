from __future__ import annotations

from dataclasses import dataclass
from typing import List

from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.research.forward_outcomes import ForwardOutcome


# =========================
# Row Structure
# =========================

@dataclass(frozen=True)
class CalibrationRow:
    """
    One training example for edge calibration.

    Combines:
    - feature snapshot at entry
    - realized forward outcome
    """

    # ===== Features (inputs) =====
    trend_strength: float
    adx_14: float
    atr_pct: float

    breakout_up: bool
    range_expansion: bool
    volume_confirmed: bool

    # ===== Trade parameters =====
    stop_bps: float
    target_bps: float

    # ===== Outcomes (labels) =====
    forward_return_bps: float
    max_favorable_bps: float
    max_adverse_bps: float

    hit_target: bool
    hit_stop: bool

    holding_period_bars: int
    exit_reason: str


# =========================
# Builder
# =========================

def build_calibration_row(
    features: FeatureBundle,
    outcome: ForwardOutcome,
    stop_bps: float,
    target_bps: float,
) -> CalibrationRow:
    """
    Build a single calibration row from features + outcome.
    """

    return CalibrationRow(
        # Features
        trend_strength=float(features.daily.trend_strength),
        adx_14=float(features.daily.adx_14),
        atr_pct=float(features.daily.atr_pct),

        breakout_up=bool(features.h4.breakout_up),
        range_expansion=bool(features.h4.range_expansion),
        volume_confirmed=bool(features.h4.volume_confirmed),

        # Trade parameters
        stop_bps=float(stop_bps),
        target_bps=float(target_bps),

        # Outcomes
        forward_return_bps=float(outcome.forward_return_bps),
        max_favorable_bps=float(outcome.max_favorable_bps),
        max_adverse_bps=float(outcome.max_adverse_bps),

        hit_target=bool(outcome.hit_target),
        hit_stop=bool(outcome.hit_stop),

        holding_period_bars=int(outcome.holding_period_bars),
        exit_reason=str(outcome.exit_reason),
    )


# =========================
# Dataset Container
# =========================

class CalibrationDataset:
    """
    Simple in-memory dataset for Phase 9.

    You will later:
    - convert this to pandas
    - group by feature buckets
    - compute expected edge
    """

    def __init__(self):
        self.rows: List[CalibrationRow] = []

    def add_row(self, row: CalibrationRow) -> None:
        self.rows.append(row)

    def extend(self, rows: List[CalibrationRow]) -> None:
        self.rows.extend(rows)

    def __len__(self) -> int:
        return len(self.rows)

    def to_dicts(self) -> List[dict]:
        """
        Convert dataset into list-of-dicts for pandas or export.
        """
        return [row.__dict__ for row in self.rows]


# =========================
# Aggregation Utilities (Phase 9 core)
# =========================

def compute_bucket_statistics(rows: list[CalibrationRow], round_trip_cost_bps: float = 80.0) -> dict:
    if not rows:
        return {}

    n = len(rows)
    returns = [r.forward_return_bps for r in rows]

    avg_return = sum(returns) / n
    avg_mfe = sum(r.max_favorable_bps for r in rows) / n
    avg_mae = sum(r.max_adverse_bps for r in rows) / n

    hit_target_rate = sum(1 for r in rows if r.hit_target) / n
    hit_stop_rate = sum(1 for r in rows if r.hit_stop) / n

    avg_net_return = avg_return - round_trip_cost_bps
    edge_to_cost = avg_return / round_trip_cost_bps if round_trip_cost_bps > 0 else 0.0

    # Standard error of the mean and t-statistic against null edge = 0.
    # SEM = sample_stddev / sqrt(N). Requires N >= 2.
    # |t| > 2 conventionally signals significance at ~5%; |t| > 2.5
    # is the bar this project uses for "act on it."
    if n >= 2:
        var = sum((r - avg_return) ** 2 for r in returns) / (n - 1)
        std = var ** 0.5
        sem = std / (n ** 0.5)
        t_stat = avg_return / sem if sem > 0.0 else 0.0
    else:
        sem = 0.0
        t_stat = 0.0

    return {
        "count": n,
        "avg_return_bps": avg_return,
        "avg_net_return_bps": avg_net_return,
        "edge_to_cost": edge_to_cost,
        "avg_mfe_bps": avg_mfe,
        "avg_mae_bps": avg_mae,
        "hit_target_rate": hit_target_rate,
        "hit_stop_rate": hit_stop_rate,
        "sem_bps": sem,
        "t_stat": t_stat,
    }

# =========================
# Simple Bucketing (starter)
# =========================
def assign_simple_bucket(row: CalibrationRow) -> str:
    if row.trend_strength < 0.4:
        trend_bucket = "weak"
    elif row.trend_strength < 0.7:
        trend_bucket = "medium"
    else:
        trend_bucket = "strong"

    if row.adx_14 < 20:
        adx_bucket = "low"
    elif row.adx_14 < 30:
        adx_bucket = "mid"
    else:
        adx_bucket = "high"

    breakout_flag = "B1" if row.breakout_up else "B0"
    range_flag = "R1" if row.range_expansion else "R0"
    volume_flag = "V1" if row.volume_confirmed else "V0"

    return f"T:{trend_bucket}|ADX:{adx_bucket}|{breakout_flag}|{range_flag}|{volume_flag}"

def group_by_bucket(rows: List[CalibrationRow]) -> dict[str, List[CalibrationRow]]:
    """
    Group rows into buckets.
    """

    buckets: dict[str, List[CalibrationRow]] = {}

    for row in rows:
        key = assign_simple_bucket(row)
        buckets.setdefault(key, []).append(row)

    return buckets


def compute_all_bucket_stats(dataset: CalibrationDataset, round_trip_cost_bps: float = 80.0) -> dict:
    grouped = group_by_bucket(dataset.rows)

    results = {}

    for key, rows in grouped.items():
        results[key] = compute_bucket_statistics(
            rows,
            round_trip_cost_bps=round_trip_cost_bps,
        )

    return results

def build_runtime_lookup_row(
    features: FeatureBundle,
    stop_bps: float,
    target_bps: float,
) -> CalibrationRow:
    """
    Build a calibration-style row from current features only.

    Outcome fields are placeholders because they are unknown at prediction time.
    This row exists only so the bucket model can assign a bucket key.
    """
    return CalibrationRow(
        trend_strength=float(features.daily.trend_strength),
        adx_14=float(features.daily.adx_14),
        atr_pct=float(features.daily.atr_pct),

        breakout_up=bool(features.h4.breakout_up),
        range_expansion=bool(features.h4.range_expansion),
        volume_confirmed=bool(features.h4.volume_confirmed),

        stop_bps=float(stop_bps),
        target_bps=float(target_bps),

        forward_return_bps=0.0,
        max_favorable_bps=0.0,
        max_adverse_bps=0.0,
        hit_target=False,
        hit_stop=False,
        holding_period_bars=0,
        exit_reason="PREDICTION_ONLY",
    )