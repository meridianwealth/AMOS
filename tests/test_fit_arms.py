"""`adaptive_apex/research/fit_arms.py` — CL-45's four arms and CL-51's fifth.

Fault cluster F24 (CL-60). The gate is `scripts/mc_fit_arms.py`; these are the
unit pins, and in particular the three REUSE pins — the boundary, the Sharpe
and the ensemble each come from their existing owner and not from a copy.
"""

from __future__ import annotations

import random

import pytest

from adaptive_apex.research import fit_arms as fa
from adaptive_apex.research import holdout as ho
from adaptive_apex.research import pbo
from adaptive_apex.research import spec_ensemble


def _dated(rng, n, mu, sd=0.01):
    return [(f"d{i:06d}", rng.gauss(mu, sd)) for i in range(n)]


def _cells(rng, instruments=("A", "B", "C", "D"), families=("f1", "f2"),
           variants=5, bars=800, planted="v2", edge=0.0):
    out = []
    for inst in instruments:
        for fam in families:
            streams = {}
            for v in range(variants):
                key = f"v{v}"
                streams[key] = _dated(rng, bars,
                                      edge if key == planted else 0.0)
            out.append(fa.GridStreams(instrument=inst, family=fam,
                                      candidate_key="v0", variants=streams))
    return out


# ---- reuse, not reimplementation ----------------------------------------
def test_the_boundary_is_the_loops_own_owner_not_a_nineteenth_copy():
    """CL-95 consolidated eighteen hand-rolled `dev_n` lines into one owner.
    `split_variant` must agree with it exactly, or this module is the
    nineteenth."""
    rng = random.Random(1)
    dated = _dated(rng, 400, 0.0)
    split = fa.split_variant(dated)
    boundary = ho.boundary_for_dated(dated)
    assert split.n_dev == boundary.index
    assert split.n_holdout == len(dated) - boundary.index
    assert split.boundary_date == boundary.boundary_label


def test_the_annualised_sharpe_is_the_per_bar_owner_times_the_root():
    rng = random.Random(2)
    xs = [rng.gauss(0.001, 0.01) for _ in range(500)]
    assert fa.annualised_sharpe(xs) == pytest.approx(
        pbo.sharpe(xs) * (fa.PERIODS_PER_YEAR ** 0.5))
    # a flat series is 0.0 and not an error, as the per-bar owner rules
    assert fa.annualised_sharpe([1.0] * 10) == 0.0


def test_the_ensemble_arm_is_the_shipped_station_and_not_a_second_average():
    """CL-51: `spec_ensemble.ensemble` had zero callers outside tests. The
    arm's number must BE its arithmetic."""
    rng = random.Random(3)
    cells = _cells(rng, instruments=("A",), families=("f1",), bars=400)
    table = fa.arm_table(cells, cost=0.0)
    row = next(s for s in table.scores if s.arm == "ensemble")
    streams = {v: {d: r for d, r in cells[0].variants[v]}
               for v in cells[0].variants}
    expected = fa.split_variant(
        sorted(spec_ensemble.average_streams(streams).returns.items())).holdout
    assert row.holdout == pytest.approx(expected)
    assert row.chosen_key == "<5 members>"


# ---- the arms ------------------------------------------------------------
def test_every_arm_appears_once_per_cell_and_static_is_the_fixed_candidate():
    rng = random.Random(4)
    cells = _cells(rng, bars=600)
    table = fa.arm_table(cells, cost=0.0)
    assert table.refused == ()
    for arm in fa.ARMS:
        assert table.summary_for(arm).n_cells == len(cells), arm
    for score in table.scores:
        if score.arm == "static":
            assert score.chosen_key == "v0"


def test_the_pooled_arm_picks_one_member_per_family_for_every_instrument():
    rng = random.Random(5)
    cells = _cells(rng, bars=1200, edge=0.0008)
    table = fa.arm_table(cells, cost=0.0)
    assert set(table.pooled_choice) == {"f1", "f2"}
    for family, chosen in table.pooled_choice.items():
        picks = {s.chosen_key for s in table.scores
                 if s.arm == "pooled" and s.family == family}
        assert picks == {chosen}, (family, picks)
    # and with a real planted edge it finds the planted member
    assert set(table.pooled_choice.values()) == {"v2"}


def test_the_fitted_arm_may_differ_per_instrument_and_the_pooled_one_may_not():
    rng = random.Random(6)
    cells = _cells(rng, bars=600)
    table = fa.arm_table(cells, cost=0.0)
    by_arm = {}
    for score in table.scores:
        by_arm.setdefault(score.arm, set()).add((score.family,
                                                 score.chosen_key))
    pooled_per_family = {}
    for family, key in by_arm["pooled"]:
        pooled_per_family.setdefault(family, set()).add(key)
    assert all(len(v) == 1 for v in pooled_per_family.values())


def test_cost_is_recorded_and_never_applied_by_this_module():
    """The caller builds the streams; this records what it says went in. A
    module that applied cost here would be a second cost model."""
    rng = random.Random(7)
    cells = _cells(rng, bars=400)
    first = fa.arm_table(cells, cost=0.0)
    second = fa.arm_table(cells, cost=0.016)
    assert first.cost == 0.0 and second.cost == 0.016
    assert ([s.holdout for s in first.scores]
            == [s.holdout for s in second.scores])


def test_select_on_is_declared_and_anything_else_is_refused():
    rng = random.Random(8)
    cells = _cells(rng, bars=400)
    fa.arm_table(cells, cost=0.0, select_on="dev")
    fa.arm_table(cells, cost=0.0, select_on="full")
    with pytest.raises(fa.ArmMisuse):
        fa.arm_table(cells, cost=0.0, select_on="holdout")
    with pytest.raises(fa.ArmMisuse):
        fa.arm_table([], cost=0.0)


def test_selecting_on_the_full_series_raises_the_measured_holdout():
    """The plant's direction, pinned: ranking on the whole series lets the
    holdout into the choice and the measured score rises."""
    rng = random.Random(9)
    cells = _cells(rng, bars=1200)
    honest = fa.arm_table(cells, cost=0.0, select_on="dev")
    leaked = fa.arm_table(cells, cost=0.0, select_on="full")
    assert (leaked.summary_for("fitted").mean
            > honest.summary_for("fitted").mean)
    # and the two arms that select nothing cannot move
    for arm in ("static", "ensemble"):
        assert (leaked.summary_for(arm).mean
                == pytest.approx(honest.summary_for(arm).mean))


# ---- the James-Stein weight ---------------------------------------------
def test_the_shrink_weight_is_zero_below_three_groups_not_one():
    """Returning 1.0 (no shrinkage) would silently make the shrunk arm the
    fitted arm; 0.0 means fully pooled, which is a reading about the data."""
    assert fa.james_stein_weight([0.1, 0.2], 0.01) == 0.0
    assert fa.james_stein_weight([0.1, 0.2, 0.3], 0.0) == 0.0
    assert fa.james_stein_weight([0.2, 0.2, 0.2], 0.01) == 0.0


def test_the_shrink_weight_rises_with_spread_and_is_bounded():
    tight = fa.james_stein_weight([0.1, 0.11, 0.12, 0.13], 0.01)
    wide = fa.james_stein_weight([0.1, 1.0, 2.0, 3.0], 0.01)
    assert 0.0 <= tight <= wide <= 1.0
    assert wide > 0.9


def test_the_weight_is_on_the_record_so_cl45s_claim_is_checkable():
    """CL-45: *"James-Stein weight collapsed to 0.00 on the printed cells"*.
    Only checkable if the weight is recorded, so it is."""
    rng = random.Random(10)
    table = fa.arm_table(_cells(rng, bars=600), cost=0.0)
    assert set(table.shrink_weights) == {"f1", "f2"}
    assert all(0.0 <= v <= 1.0 for v in table.shrink_weights.values())
    assert "shrink_weights" in table.as_dict()


def test_los_standard_error_grows_as_the_sample_shrinks():
    big = fa.sharpe_standard_error(0.5, 2500)
    small = fa.sharpe_standard_error(0.5, 100)
    assert small > big > 0.0
    with pytest.raises(fa.ArmMisuse):
        fa.sharpe_standard_error(0.5, 1)


# ---- the paired-window guarantee ----------------------------------------
def test_a_cell_whose_members_split_at_different_dates_is_recorded_not_hidden():
    """CL-45's design is *"same reserved holdout"* for every arm. A cell
    whose members have different lengths does not have one, and the arms
    would then be scored on different windows."""
    rng = random.Random(11)
    streams = {f"v{i}": _dated(rng, 800, 0.0) for i in range(4)}
    streams["v3"] = streams["v3"][:600]
    cells = [fa.GridStreams(instrument="A", family="f1", candidate_key="v0",
                            variants=streams)]
    table = fa.arm_table(cells, cost=0.0)
    assert len(table.boundary_conflicts) == 1
    label, dates = table.boundary_conflicts[0]
    assert label == "f1|A" and len(dates) == 2
    assert "boundary_conflicts" in table.as_dict()


def test_a_well_formed_table_has_no_boundary_conflicts():
    rng = random.Random(12)
    assert fa.arm_table(_cells(rng, bars=600), cost=0.0).boundary_conflicts == ()


def test_a_cell_without_its_fixed_candidate_is_refused_at_construction():
    rng = random.Random(13)
    with pytest.raises(fa.ArmMisuse):
        fa.GridStreams(instrument="A", family="f1", candidate_key="missing",
                       variants={"v0": _dated(rng, 100, 0.0)})


def test_a_member_too_short_to_split_is_refused_by_name_and_the_cell_survives():
    rng = random.Random(14)
    streams = {f"v{i}": _dated(rng, 400, 0.0) for i in range(3)}
    streams["v2"] = streams["v2"][:1]
    cells = [fa.GridStreams(instrument="A", family="f1", candidate_key="v0",
                            variants=streams)]
    table = fa.arm_table(cells, cost=0.0)
    assert any("v2" in name for name, _why in table.refused)
    assert table.summary_for("static").n_cells == 1


# ---- the record ---------------------------------------------------------
def test_the_summary_carries_the_three_figures_cl45_reports():
    rng = random.Random(15)
    table = fa.arm_table(_cells(rng, bars=600), cost=0.0)
    row = table.summary_for("pooled").as_dict()
    for key in ("arm", "n_cells", "mean", "median", "pass_rate",
                "positive_rate"):
        assert key in row, key
    assert fa.PASS_BAR == 0.5 and fa.POSITIVE_BAR == 0.0


def test_the_median_is_the_median_on_both_parities():
    assert fa._median([3.0, 1.0, 2.0]) == 2.0
    assert fa._median([4.0, 1.0, 3.0, 2.0]) == 2.5
