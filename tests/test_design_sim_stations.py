"""Design-sim station tests — every ratified figure's DIRECTION verified
on this machine (edge-1 instruction, 2026-09-03). Zero KC4. A red here
freezes the affected rule per the harness rules.

The reference scripts are absent from this machine (recorded in
research/design_sims/__init__ and PROVENANCE.md); these are independent
worlds with their own stated calibrations. Directions, not magnitudes,
are the pins — magnitudes live in the provenance table with both
calibrations named.
"""

from __future__ import annotations

import numpy as np
import pytest

from adaptive_apex.research.design_sims.harmonysim_repro import (
    coverage_quota,
    harmony_learning,
    index_and_reserve,
    latency_life_remaining,
)

SEEDS = range(8)  # suite-fast; the operational harness runs fresh seeds


def _mean(runs, key):
    return float(np.mean([r[key] for r in runs]))


def test_matured_learning_beats_none_and_chasing_multiplies_false_passes():
    runs = [harmony_learning(seed=42_000 + s) for s in SEEDS]
    assert _mean(runs, "matured_genuine_gain") > 0        # ref: +6%
    assert _mean(runs, "chasing_false_multiple") >= 2.0   # ref: x4.6


def test_the_coverage_quota_fills_the_matrix_and_finds_hidden_families():
    runs = [coverage_quota(seed=43_000 + s) for s in SEEDS]
    none = _mean(runs, "coverage_none")
    quota = _mean(runs, "coverage_quota")
    assert quota > none + 0.3                              # ref: 91 vs 39
    assert all(r["hidden_found_only_with_quota"] for r in runs)


def test_the_index_beats_uniform_and_the_reserve_is_net_positive():
    runs = [index_and_reserve(seed=44_000 + s) for s in SEEDS]
    assert _mean(runs, "index_find_gain") > 0.5            # ref: +57%
    # Reserve direction: no worse on barren-deep share, and it never
    # buys its look-savings with a large find loss (ref: -39% looks for
    # -7% finds; my world shows a small look cut and a finds GAIN —
    # recorded in the provenance table, not tuned away).
    assert _mean(runs, "barren_deep_with_reserve") <= \
        _mean(runs, "barren_deep_no_reserve") + 0.02
    assert _mean(runs, "reserve_find_cut") <= 0.10


def test_latency_arithmetic_is_exact():
    assert latency_life_remaining(half_life=10, latency=10) == 0.5  # ref
    assert latency_life_remaining(half_life=10, latency=5) == \
        pytest.approx(2 ** -0.5)
