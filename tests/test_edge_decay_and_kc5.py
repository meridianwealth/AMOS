"""Sub-period edge decay, and KC5's effective-vote majority.

The last two buildable strategy tests. Both are checked in BOTH directions —
the state that fires and the state that must not — and every refusal is
exercised, because the refusals carry the honesty.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research import cross_asset_validation as kc5
from adaptive_apex.research import edge_decay as ed


def _dated(values, start=0):
    return {start + i: float(v) for i, v in enumerate(values)}


# ═══════════════════════════════════════════════════ edge decay

def test_a_fading_edge_is_detected_and_a_steady_one_is_not():
    fading = ed.trend([0.05] * 25 + [0.03] * 25 + [0.01] * 25 + [0.0] * 25)
    assert fading.slope < 0 and fading.material is True

    steady = ed.trend([0.02] * 100)
    assert steady.slope == pytest.approx(0.0)
    assert steady.material is False


def test_a_decline_from_no_edge_is_not_a_decay():
    """None, never 0%. There was nothing to lose, and reporting a percentage
    would imply something was."""
    flat = ed.trend([0.0] * 100)
    assert flat.decline_fraction is None
    assert flat.material is False
    assert "no early edge" in flat.summary()


def test_the_material_threshold_is_the_cited_figure():
    """McLean & Pontiff's ~26% out-of-sample decline is where 'ordinary'
    ends — not an invented bar."""
    assert ed.MATERIAL_DECAY == 0.26


def test_the_three_plateaus_separate_illusion_from_arbitrage():
    """**THE RESEARCH FINDING.** The out-of-sample drop is premium that was
    never there; the ADDITIONAL post-publication drop is real edge being
    competed away. One invalidates the backtest, the other dates it."""
    p = ed.three_plateau(in_sample=[0.10] * 20,
                         out_of_sample=[0.074] * 20,
                         post_publication=[0.042] * 20)
    assert p.fitting_illusion == pytest.approx(0.26, abs=0.01)
    assert p.competed_away == pytest.approx(0.43, abs=0.02)
    assert "fitting illusion" in p.summary()
    assert "competed away" in p.summary()


def test_without_a_publication_boundary_the_two_causes_cannot_be_told_apart():
    """Reporting one decay figure as though they had been is the error the
    design exists to prevent."""
    p = ed.three_plateau(in_sample=[0.10] * 20, out_of_sample=[0.05] * 20)
    assert p.competed_away is None
    assert "UNMEASURABLE" in p.summary()


def test_the_measurement_is_checked_against_the_panels_predicted_root():
    """**The calibration loop the README describes and nothing implemented.**
    A structural-durable strategy decaying fast is a finding about the JUDGES
    as much as about the strategy."""
    fading = ed.trend([0.05] * 25 + [0.03] * 25 + [0.01] * 25 + [0.0] * 25)
    assert fading.contradicts_durability_claim("structural-durable") is True
    assert fading.contradicts_durability_claim("behavioural-crowdable") is False
    # Conditional and unknown roots answer None, never agreement.
    assert fading.contradicts_durability_claim("macro-regime-dependent") is None
    assert fading.contradicts_durability_claim(None) is None


def test_too_few_subperiods_or_observations_are_refused():
    with pytest.raises(ed.EdgeDecayMisuse, match="line through any noise"):
        ed.trend([0.01] * 100, periods=2)
    with pytest.raises(ed.EdgeDecayMisuse, match="overfitting mechanism"):
        ed.trend([0.01] * 5, periods=4)


# ═══════════════════════════════════════════════════════════ KC5

def _series(seed, n=200, jitter=0.0):
    return _dated([math.sin(i * seed) + jitter * i for i in range(n)])


def test_correlated_assets_cannot_outvote_independent_ones_by_being_numerous():
    """**THE CASE KC5 WAS WRITTEN FOR.** Three assets that are really one
    stream pass; two genuinely independent ones fail. A name count says
    3-2 PASS; the effective count refuses it."""
    universe = {"A": _series(0.7), "B": _series(0.7, jitter=1e-9),
                "C": _series(0.7, jitter=2e-9),
                "D": _series(0.31), "E": _series(1.1)}
    r = kc5.evaluate(
        kc1_by_asset={"A": True, "B": True, "C": True, "D": False, "E": False},
        returns=universe)
    assert r.nominal_majority is True, "the fixture no longer has 3 of 5"
    assert r.passed is False, "correlated names carried a majority"
    assert r.disagrees_with_name_count is True
    assert any("cannot outvote" in n for n in r.notes)


def test_independent_assets_that_genuinely_pass_do_carry_it():
    """The negative control: a method that refused everything would satisfy
    the test above and be useless."""
    r = kc5.evaluate(
        kc1_by_asset={"A": True, "B": True, "C": True, "D": False},
        returns={"A": _series(0.7), "B": _series(0.31),
                 "C": _series(1.1), "D": _series(1.9)})
    assert r.passed is True
    assert r.disagrees_with_name_count is False


def test_the_electorate_shrinks_as_correlation_rises():
    """At rho-bar 0 every asset casts a full vote; near 1 they share one."""
    independent = kc5.evaluate(
        kc1_by_asset={"A": True, "B": True, "C": False},
        returns={"A": _series(0.7), "B": _series(0.31), "C": _series(1.1)})
    clones = kc5.evaluate(
        kc1_by_asset={"A": True, "B": True, "C": False},
        returns={"A": _series(0.7), "B": _series(0.7, jitter=1e-9),
                 "C": _series(0.7, jitter=2e-9)})
    assert clones.effective_electorate < independent.effective_electorate
    assert clones.effective_electorate < 2.0


def test_the_length_comparability_defect_is_reported_on_every_evaluation():
    """§8 qualifies assets BY history length, and maxDD only grows with
    span — so the qualifier penalises the assets it selects for."""
    r = kc5.evaluate(
        kc1_by_asset={"A": True, "B": True, "C": False},
        returns={"A": _series(0.7), "B": _series(0.31), "C": _series(1.1)},
        history_lengths={"A": 4000, "B": 800, "C": 900})
    assert any("LENGTH-COMPARABILITY DEFECT" in n for n in r.notes)
    # And it stays quiet where the spans are comparable.
    quiet = kc5.evaluate(
        kc1_by_asset={"A": True, "B": True, "C": False},
        returns={"A": _series(0.7), "B": _series(0.31), "C": _series(1.1)},
        history_lengths={"A": 1000, "B": 1050, "C": 990})
    assert not any("LENGTH-COMPARABILITY" in n for n in quiet.notes)


def test_an_unmeasurable_electorate_is_not_a_failed_vote():
    r = kc5.evaluate(
        kc1_by_asset={"A": True, "B": True, "C": True},
        returns={"A": _dated([0.01] * 200), "B": _dated([0.01] * 200),
                 "C": _dated([0.01] * 200)})
    assert r.passed is None
    assert "NOT MEASURABLE" in r.summary()


def test_kc5_refuses_what_it_cannot_answer():
    with pytest.raises(kc5.CrossAssetMisuse, match="any single result"):
        kc5.evaluate(kc1_by_asset={"A": True, "B": False},
                     returns={"A": _series(0.7), "B": _series(0.31)})
    with pytest.raises(kc5.CrossAssetMisuse, match="fully independent"):
        kc5.evaluate(kc1_by_asset={"A": True, "B": True, "C": True},
                     returns={"A": _series(0.7), "B": _series(0.31)})


def test_kc5_imports_the_breadth_primitives_rather_than_reimplementing():
    """Two implementations of §18 is R-002's shape, and the shortlist's
    version carries the date-alignment fix a second one could get wrong."""
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(kc5))
    imported = {n.module for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module}
    assert any("compliance.shortlist" in m for m in imported)


def test_neither_module_reads_a_clock():
    import inspect

    for mod in (ed, kc5):
        src = inspect.getsource(mod)
        for forbidden in ("time.time", "datetime.now", "utcnow", "random."):
            assert forbidden not in src, f"{forbidden} in {mod.__name__}"
