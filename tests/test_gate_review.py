"""Clustering review and the planning-ICC basis — open item #58.

Ruled by Hussain 2026-08-07: a fixed ICC for the criterion, a review triggered
when clustering appears, and that review *"should flag but also monitor if this
will cause problems in an upcoming milestone or work order step which is then it
should block"*.
"""
import pytest

from adaptive_apex.scenarios.gate_review import (
    MIN_EFFECTIVE_N, PLANNING_ICC, REVIEW_BLOCKING, REVIEW_FLAGGED,
    REVIEW_NOT_TRIGGERED, ClusteringReview, concentration,
    effective_n_on_planning_basis, review_clustering, verdicts_by_family,
    whole_family_failures)

P, F = True, False


def _fams(**kw):
    return dict(kw)


# ------------------------------------------------------------- concentration

def test_concentration_is_one_when_failures_are_spread():
    v = _fams(E2=[P, P, P, F], F1=[P, P, P, F], G1=[P, P, P, F])
    assert concentration(v) == 1.0


def test_concentration_is_the_family_size_when_whole_families_fail():
    v = _fams(E2=[F, F, F, F], F1=[F, F, F, F], G1=[P, P, P, P])
    assert concentration(v) == 4.0


def test_concentration_is_zero_when_nothing_failed():
    """Not 1.0. A clean run must not sit on the same scale as a spread one."""
    assert concentration(_fams(E2=[P, P, P, P], F1=[P, P, P, P])) == 0.0


def test_concentration_moves_monotonically_with_clustering():
    spread = _fams(E2=[P, P, P, F], F1=[P, P, P, F])
    half = _fams(E2=[P, P, F, F], F1=[P, P, P, P])
    whole = _fams(E2=[F, F, F, F], F1=[P, P, P, P])
    assert concentration(spread) < concentration(half) < concentration(whole)


# ------------------------------------------------------------- the trigger

def test_a_family_failing_entirely_is_the_trigger():
    v = _fams(E2=[F, F, F, F], F1=[P, P, P, F], G1=[P, P, P, P])
    assert whole_family_failures(v) == ("E2",)


def test_a_partly_failing_family_does_not_trigger():
    """Three of four failing is bad and is not the structural condition: the
    family still delivered more than one scenario's worth of evidence."""
    v = _fams(E2=[P, F, F, F])
    assert whole_family_failures(v) == ()
    assert review_clustering(v).triggered is False


def test_an_empty_family_never_triggers():
    assert whole_family_failures(_fams(E2=[])) == ()


def test_no_trigger_reports_not_triggered_and_still_reports_concentration():
    r = review_clustering(_fams(E2=[P, P, P, F], F1=[P, P, P, P]))
    assert r.status == REVIEW_NOT_TRIGGERED
    assert r.blocking is False
    assert r.concentration == 1.0
    assert "no clustering review" in r.summary()


# --------------------------------------------------- flag versus block

def test_without_a_dependency_map_a_review_flags_and_says_it_does_not_know():
    """The ruling blocks when an upcoming milestone is affected. With nothing
    declared that question is unanswered, and 'not blocking' must not be
    reported the same way as 'known not to block'."""
    r = review_clustering(_fams(E2=[F, F, F, F]))
    assert r.status == REVIEW_FLAGGED
    assert r.blocking is False
    assert r.dependencies_known is False
    assert "NOT KNOWN" in r.summary()


def test_a_review_blocks_when_an_open_milestone_declares_the_family():
    r = review_clustering(
        _fams(E2=[F, F, F, F]),
        dependencies={"M9": ["E2", "F1"], "M11": ["A2"]},
        open_milestones=["M9"])
    assert r.status == REVIEW_BLOCKING
    assert r.blocking is True
    assert r.blocking_families == ("E2",)
    assert "BLOCKS" in r.summary()


def test_a_review_only_flags_when_no_open_milestone_needs_the_family():
    r = review_clustering(
        _fams(E2=[F, F, F, F]),
        dependencies={"M9": ["F1"], "M11": ["A2"]},
        open_milestones=["M9", "M11"])
    assert r.status == REVIEW_FLAGGED
    assert r.blocking is False
    assert r.dependencies_known is True
    assert "no open milestone declares these families" in r.summary()


def test_a_closed_milestone_cannot_block():
    """Only work still to come can be harmed by it."""
    r = review_clustering(
        _fams(E2=[F, F, F, F]),
        dependencies={"M9": ["E2"]}, open_milestones=[])
    assert r.blocking is False
    assert any("no milestone was declared open" in n for n in r.notes)


def test_several_affected_families_report_only_the_blocking_ones():
    r = review_clustering(
        _fams(E2=[F, F, F, F], F1=[F, F, F, F], G1=[P, P, P, P]),
        dependencies={"M14": ["F1"]}, open_milestones=["M14"])
    assert r.affected_families == ("E2", "F1")
    assert r.blocking_families == ("F1",)
    assert r.blocking is True


# ------------------------------------------------- the planning-ICC basis

def test_the_planning_icc_is_section_46_2s_own_sizing_basis():
    assert PLANNING_ICC == 0.40
    assert MIN_EFFECTIVE_N == 80


def test_the_full_register_resolves_to_exactly_the_floor():
    """§46.2: 176 nominal in 44 families of 4, 'sized to hold 80 effective at
    ICC 0.40'. The criterion and the register's size agree by construction."""
    eff, deff = effective_n_on_planning_basis(176, 4.0)
    assert round(deff, 4) == 2.20
    assert round(eff, 6) == float(MIN_EFFECTIVE_N)


def test_the_planning_basis_is_a_pure_function_of_coverage():
    """The whole point of #58, as a property.

    The measured basis moves 23.00..76.00 on the SAME 76 scenarios depending
    only on where failures sit. This basis cannot move at all, because no
    verdict is an input to it.
    """
    arrangements = [
        _fams(E2=[P, P, F, F], **{f"X{i}": [P, P, P, P] for i in range(18)}),
        _fams(E2=[F, F, F, F], **{f"X{i}": [P, P, P, P] for i in range(18)}),
        _fams(E2=[P, P, P, P], **{f"X{i}": [P, P, P, P] for i in range(18)}),
    ]
    figures = set()
    for v in arrangements:
        nominal = sum(len(x) for x in v.values())
        figures.add(round(effective_n_on_planning_basis(nominal, 4.0)[0], 6))
    assert len(figures) == 1, (
        "effective N moved on the planning basis, which would mean a verdict "
        "reached it — the defect #58 exists to remove")


def test_fixing_one_oracle_cannot_move_the_planning_figure():
    """Closing #56 or #57 moves the MEASURED figure 44.36 -> 76.00. It must
    move this one by exactly nothing."""
    before = _fams(E2=[P, P, F, F], F1=[P, P, P, P])
    after = _fams(E2=[P, P, P, F], F1=[P, P, P, P])
    n_b = sum(len(v) for v in before.values())
    n_a = sum(len(v) for v in after.values())
    assert effective_n_on_planning_basis(n_b) == effective_n_on_planning_basis(n_a)


# ------------------------------------------------ against the real suite

def test_the_real_suite_today_triggers_no_review():
    """~~E2 fails 2 of 4, so no family has failed entirely.~~ Recorded so that
    a future whole-family failure is visibly a change and not a surprise.

    ~~**UPDATED 2026-08-20: three families now carry failures, not one.**
    The evaluated-breadth tranche added B2-4, C2-2 and C2-3 to the failed
    set, so concentration falls 2.00 -> 1.67.~~

    **BACK TO 2.00 LATER THE SAME DAY**, and the round trip is worth leaving
    visible. The three breadth failures were real, were recorded, and were
    then CLOSED BY BUILDING — the recomputed effective figure, the bloc
    count, and the volatility-ratio producer. So E2 is once more the only
    family carrying failures, at 2 of 4, and no family has failed entirely.

    **The measure is unchanged and was never the subject.** Concentration
    counts failures per affected family; it moved because the failure set
    moved, twice, in a day. Recorded so that a future whole-family failure is
    visibly a change and not a surprise — which is what this test has always
    been for.
    """
    from adaptive_apex.scenarios.apex_impact import _scored_outcomes
    from adaptive_apex.scenarios.gate_scorer import score_scenario

    scored = []
    for o in _scored_outcomes():
        fc = o.failure_class
        scored.append(score_scenario([{
            "scenario_id": o.scenario_id,
            "family_id": o.scenario_id.split("-")[0],
            "class1": fc == 1, "class2": fc == 2, "class3": fc == 3,
            "class4_fatal": fc == 4, "class5": fc == 5,
            "refusal_reason": None,
        }]))
    v = verdicts_by_family(scored)
    review = review_clustering(v)
    assert review.triggered is False
    assert review.status == REVIEW_NOT_TRIGGERED
    # 2.00 -> 1.50 on 2026-08-21 under R-ECON-1: E1-3 joined the failed set,
    # so failures now span E1 and E2 rather than E2 alone. **Concentration
    # FALLING is the favourable direction** — the measure exists to catch
    # failures clustering in one family, which is the signature of a single
    # broken mechanism. No family has failed entirely.
    # ~~1.5~~ 1.50 -> 2.00 on 2026-12-11 (CL-1161, F74, session A6): E1-3
    # left the failed set when the reconsideration began reading the
    # engine's own verdict, so the failures span E2 alone again, as before
    # R-ECON-1. The rise is one fewer failure, not a new cluster; the review
    # stays NOT TRIGGERED (asserted above).
    assert round(review.concentration, 2) == 2.0
  # +2 on 2026-08-21: C3-2 and C3-4 SCORED under R-COV-18, their
  # order-book unblocker met by the Kraken depth adapter and
  # `runtime/book_monitor.py`. Both carry a negative control.0


def test_verdicts_by_family_groups_on_the_family_id():
    class R:
        def __init__(self, fam, verdict):
            self.family_id, self.verdict = fam, verdict
    out = verdicts_by_family([R("E2", "PASS"), R("E2", "FAIL"), R("F1", "PASS")])
    assert out == {"E2": [True, False], "F1": [True]}
