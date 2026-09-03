"""Stage 9: the evidence-density floor and the tier-3 executor.

Pins: the floor refuses expansion below 30 looks/active patch (fail-closed,
refusal is a routing event), the executor refuses without a ratified P-R33
reference (nothing pre-empts the pending ruling), the KC4 trial registers
BEFORE the statistic and resolves in presence language, unmeasurably-thin
samples spend their trial and route to P-R9, and both pre-registered
statistics detect what they claim on constructed series.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from adaptive_apex.prospecting.budget_governor import (
    BudgetGovernor,
    Envelope,
    GRID_FLOOR_LOOKS_PER_PATCH,
)
from adaptive_apex.prospecting.fresh_screen import (
    FreshScreenMisuse,
    run_fresh_screen,
    sign_predictability,
    variance_ratio_5,
)
from adaptive_apex.research.trial_registry import read as read_trials

REPO = Path(__file__).resolve().parents[1]


def _gov():
    return BudgetGovernor(Envelope.load(
        REPO / "data" / "prospecting" / "envelope_phase1.json"))


def test_the_floor_refuses_thin_grids_and_passes_dense_ones():
    gov = _gov()
    ok, reason = gov.authorise_grid_expansion(active_patches=10,
                                              looks_in_window=100)
    assert not ok and "queued on the frontier" in reason
    ok2, _ = gov.authorise_grid_expansion(
        active_patches=10, looks_in_window=10 * GRID_FLOOR_LOOKS_PER_PATCH)
    assert ok2


def test_an_empty_grid_has_no_density():
    with pytest.raises(Exception, match="empty grid"):
        _gov().authorise_grid_expansion(active_patches=0, looks_in_window=50)


def _trending(n=400):
    out, p = [], 100.0
    for i in range(n):
        p *= 1.004 if (i // 40) % 2 == 0 else 0.998  # long persistent runs
        out.append(p)
    return out


def _choppy(n=400):
    out, p = [], 100.0
    for i in range(n):
        p *= 1.01 if i % 2 == 0 else 1 / 1.01  # hard mean reversion
        out.append(p)
    return out


def test_the_statistics_detect_their_own_shapes():
    trend_rets = [math.log(b / a) for a, b in zip(_trending(), _trending()[1:])]
    stat, n = sign_predictability(trend_rets)
    assert n >= 200 and stat > 0.55
    chop_rets = [math.log(b / a) for a, b in zip(_choppy(), _choppy()[1:])]
    vr, n2 = variance_ratio_5(chop_rets)
    assert n2 >= 200 and vr < 0.95


def test_the_executor_refuses_without_the_p_r33_ruling(tmp_path):
    with pytest.raises(FreshScreenMisuse, match="P-R33 is PENDING"):
        run_fresh_screen(
            family="trend", instrument="EURUSD",
            in_sample_closes=_trending(),
            trial_id="T3-1", registry_path=tmp_path / "pool.jsonl",
            on="2026-09-02", data_snapshot_hash="sha256:x",
            bucket_admission_ruling_ref="")
    # And no trial was spent on the refused attempt.
    assert not (tmp_path / "pool.jsonl").exists()


def test_a_run_registers_before_it_answers_and_resolves_in_presence_language(tmp_path):
    pool = tmp_path / "pool.jsonl"
    record = run_fresh_screen(
        family="trend", instrument="EURUSD",
        in_sample_closes=_trending(),
        trial_id="T3-2", registry_path=pool, on="2026-09-02",
        data_snapshot_hash="sha256:x",
        bucket_admission_ruling_ref="P-R33 ratified <test fixture>")
    assert record.tier == "fresh" and record.trial_ids == ("T3-2",)
    assert record.present and record.n_attempts == 1
    trials = read_trials(pool)
    assert trials[0].result_summary.startswith("presence HIT")
    assert "sharpe" not in trials[0].result_summary.lower()


def test_a_thin_sample_spends_its_trial_and_routes_to_p_r9(tmp_path):
    pool = tmp_path / "pool.jsonl"
    with pytest.raises(FreshScreenMisuse, match="P-R9"):
        run_fresh_screen(
            family="trend", instrument="EURUSD",
            in_sample_closes=_trending(50),
            trial_id="T3-3", registry_path=pool, on="2026-09-02",
            data_snapshot_hash="sha256:x",
            bucket_admission_ruling_ref="P-R33 ratified <test fixture>")
    trials = read_trials(pool)
    assert "UNMEASURABLE" in trials[0].result_summary  # spent, not hidden


def test_an_unregistered_family_needs_a_new_dated_preregistration(tmp_path):
    with pytest.raises(FreshScreenMisuse, match="dated section"):
        run_fresh_screen(
            family="seasonality", instrument="EURUSD",
            in_sample_closes=_trending(),
            trial_id="T3-4", registry_path=tmp_path / "pool.jsonl",
            on="2026-09-02", data_snapshot_hash="sha256:x",
            bucket_admission_ruling_ref="P-R33 ratified <test fixture>")
