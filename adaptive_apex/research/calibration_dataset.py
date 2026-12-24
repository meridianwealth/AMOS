from __future__ import annotations

from dataclasses import dataclass
from typing import List

from adaptive_apex.contracts.observation import (
    NOT_AN_OBSERVATION,
    NotAnObservation,
    is_observation,
)
from adaptive_apex.features.combine import FeatureBundle
from adaptive_apex.research.forward_outcomes import ForwardOutcome


class CalibrationRowMalformed(ValueError):
    """A row was built without a moment it requires.

    Distinct from `NotAnObservationError`, following
    `parameter_store.ParameterSetMalformed`'s own reasoning — *"two different
    facts that must not share one signal."* This one means a producer forgot;
    that one means the row is deliberately not a training example.
    """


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

    # ===== Time (ruled 2026-08-19) =====
    #
    # **THREE MOMENTS, STORED. None is derivable from the others.**
    #
    # `information_anchor` — WHEN THE INFORMATION WAS ACTUALLY AVAILABLE, and
    # that is NOT the bar stamp. Under open stamping the two differ by a whole
    # interval, which is exactly the defect the daily-slice conversion
    # measured: 83.3% of decision moments read a daily bar up to 20 hours
    # before it closed. A producer holding only a stamp must convert it —
    # `series/alignment.bar_close_time` is the conversion, and using the stamp
    # raw would re-import the lookahead this estate has just removed.
    #
    # `entry_at` — the moment the position was taken. Distinct from the anchor
    # by construction: latency is `entry_at - information_anchor`, and a
    # single field cannot express a gap.
    #
    # `resolved_at` — when the outcome finished. **STORED, NOT DERIVED**, and
    # the reason is narrower than "safety": deriving it needs a BAR INTERVAL,
    # and no interval exists anywhere on this row. `holding_period_bars` is a
    # count of bars whose length the row never records. Storing is not the
    # safer option, it is the only one.
    #
    # **ABSOLUTE, NOT IN BARS.** A bar count cannot answer "were these two
    # rows observing overlapping outcomes", because two rows may count bars of
    # different lengths. Absolute moments can, which is what keeps a purge
    # distance and an embargo parameter buildable later.
    #
    # WHAT THESE THREE DO AND DO NOT UNLOCK, stated so neither is assumed:
    #   * They DO give latency and its stability, and the purge distance
    #     from `information_anchor` to `resolved_at` — and therefore whether
    #     two rows observed overlapping outcomes.
    #
    #     **CORRECTED IN PLACE 2026-08-19.** This read "from
    #     `information_anchor` plus `holding_period_bars`", which contradicts
    #     the paragraph three above: deriving anything from a bar count needs
    #     a BAR INTERVAL, and no interval exists on this row. Corrected rather
    #     than struck because it is a factual error in a docstring written the
    #     same day, not a superseded claim with history worth preserving.
    #
    #     The two routes agree numerically on the current producer only
    #     because its grid is gapless and its clamp
    #     (`real_calibration_builder.py:174`, `min(i + bars, len - 1)`) never
    #     fires. At the tail of a series, or on any producer with gaps, they
    #     diverge — and the wrong sentence is invisible until they do.
    #   * They DO NOT give execution-cost decomposition, which needs PRICES at
    #     each moment that this row does not carry.
    #   * They DO NOT give feature freshness, which is PER RESOLUTION. After
    #     the daily-slice conversion the daily and h4 families have different
    #     availability moments, and one anchor cannot express two.
    #
    # Seconds since epoch, or `NOT_AN_OBSERVATION` for a prediction-time row.
    information_anchor: float | NotAnObservation
    entry_at: float | NotAnObservation
    resolved_at: float | NotAnObservation

    def __post_init__(self) -> None:
        """**ABSENCE IS LOUD.** One producer supplying `None` makes every
        derived quantity quietly partial, so a missing moment raises and names
        WHICH — following `parameter_store.ParameterSetMalformed:205-211`.

        `None` and `NOT_AN_OBSERVATION` do not share a signal: the first is a
        producer that forgot, the second is a row that truthfully observed
        nothing. Collapsing them would let the first pass as the second.
        """
        for name in ("information_anchor", "entry_at", "resolved_at"):
            value = getattr(self, name)
            if value is None:
                raise CalibrationRowMalformed(
                    f"{name} is required and has no default. A row whose "
                    "moments are unknown cannot be purged, embargoed or "
                    "checked for overlap, and one such row makes every "
                    "derived quantity over the dataset quietly partial. Use "
                    "NOT_AN_OBSERVATION where the row is a prediction-time "
                    "lookup — that is a different statement and is allowed.")
            if not isinstance(value, (int, float, NotAnObservation)):
                raise CalibrationRowMalformed(
                    f"{name}={value!r} is neither a moment in seconds nor "
                    "NOT_AN_OBSERVATION.")

    @property
    def is_training_observation(self) -> bool:
        """True only where all three moments are real."""
        return all(is_observation(getattr(self, n)) for n in
                   ("information_anchor", "entry_at", "resolved_at"))

    @property
    def latency_seconds(self):
        """`entry_at - information_anchor`. **What the three fields DO buy.**

        `NOT_AN_OBSERVATION` where either moment is absent — not zero, which
        would read as instantaneous execution.
        """
        if not (is_observation(self.information_anchor)
                and is_observation(self.entry_at)):
            return NOT_AN_OBSERVATION
        return float(self.entry_at) - float(self.information_anchor)


# =========================
# Builder
# =========================

def build_calibration_row(
    features: FeatureBundle,
    outcome: ForwardOutcome,
    stop_bps: float,
    target_bps: float,
    *,
    information_anchor: float,
    entry_at: float,
    resolved_at: float,
) -> CalibrationRow:
    """
    Build a single calibration row from features + outcome.

    **THE THREE MOMENTS ARE KEYWORD-ONLY AND HAVE NO DEFAULT.** A default
    would be a moment nobody measured, and a training row carrying one is
    worse than a row that refuses to be built — every purge, embargo and
    overlap check downstream would rest on it silently.

    `information_anchor` is the AVAILABLE-AT moment, not a bar stamp. Under
    open stamping those differ by a whole interval; the producer converts with
    `series/alignment.bar_close_time` before calling.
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

        # Stored, never derived: `holding_period_bars` counts bars whose
        # length this row does not record, so `resolved_at` cannot be
        # reconstructed from it.
        information_anchor=float(information_anchor),
        entry_at=float(entry_at),
        resolved_at=float(resolved_at),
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

def compute_bucket_statistics(rows: list[CalibrationRow], round_trip_cost_bps: float) -> dict:
    # CL-1236: the cost carries no default (it was 80.0, the round trip of a
    # superseded schedule); every caller passes its own.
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
        # CL-1236: the same SEM tested against the NET mean. `t_stat` above
        # tests the GROSS mean against zero and is kept unchanged (printed by
        # run_calibration); a gross t says nothing about clearing the cost.
        # Both use an IID SEM, which overlapping forward windows understate.
        t_stat_net = avg_net_return / sem if sem > 0.0 else 0.0
    else:
        sem = 0.0
        t_stat = 0.0
        t_stat_net = 0.0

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
        "t_stat_net": t_stat_net,
        # CL-1236: the cost these figures were computed at, so a consumer
        # can refuse statistics computed at a cost other than its own.
        "round_trip_cost_bps": float(round_trip_cost_bps),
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


def compute_all_bucket_stats(dataset: CalibrationDataset, round_trip_cost_bps: float) -> dict:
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

        # ~~The `PREDICTION_ONLY` literal above was the whole signal.~~ It is
        # LEFT STANDING and is no longer load-bearing: it occurs once, is read
        # by nothing, and says the wrong kind of thing — `exit_reason` names
        # HOW AN OUTCOME ENDED, while this row has no outcome at all.
        #
        # **THE TYPE IS THE SIGNAL NOW.** All three moments are
        # NOT_AN_OBSERVATION, so `is_training_observation` is False and a
        # consumer refuses this row BY TYPE rather than by matching a string.
        # The six placeholders beside it (0.0/0.0/0.0/False/False/0) are
        # unchanged and remain the silent-partial shape they always were —
        # what changed is that a row carrying them can now be identified as
        # not-an-observation before it is averaged into anything.
        #
        # THE SIGNATURE IS DELIBERATELY UNCHANGED. Its only caller is
        # `alpha/empirical_bucket_forecast.py:41`, and act one does not touch
        # an alpha model. A prediction-time caller has no moments to give, so
        # requiring them here would have forced that edit.
        information_anchor=NOT_AN_OBSERVATION,
        entry_at=NOT_AN_OBSERVATION,
        resolved_at=NOT_AN_OBSERVATION,
    )