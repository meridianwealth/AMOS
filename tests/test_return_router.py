"""The matured attribution router — stage 4 of the prospecting build.

Pins the maturation refusal (max of both legs), the Q4 strategy-id join
(an unhanded-off outcome routes nowhere), S3-3's unsplit group record
(C-L6's P-R16 sum-to-one withdrawn, CL-1458),
the phase-boundary-only application with shrunk credits (R-CL-18 pattern),
and the empty-inputs posture (empty report with its reason, not a zero).
"""

from __future__ import annotations

import pytest

from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
)
from adaptive_apex.prospecting.return_router import (
    MaturedOutcome,
    ReturnRouter,
    RouterMisuse,
)

COST = {k: 0.0 for k in BUDGET_TYPES}


def _handoff(strategy_id="STRAT-1"):
    return FabricEntry(
        entry_id=f"h-{strategy_id}", event=FabricEvent.LOOK,
        recorded_on="2026-09-01", occurred_at="2026-09-01",
        patch_id="crypto/global/spot-route", stage="hand_off",
        cost_vector=dict(COST), strategy_id=strategy_id)


def _outcome(**over):
    kwargs = dict(strategy_id="STRAT-1", contribution=100.0,
                  matured_on="2026-12-01",
                  triple_penance_horizon_end="2026-11-01",
                  min_trl_forward_end="2026-11-15",
                  membership={"crypto/global/spot-route": 1.0})
    kwargs.update(over)
    return MaturedOutcome(**kwargs)


def test_an_immature_outcome_cannot_be_constructed():
    with pytest.raises(RouterMisuse, match="chasing"):
        _outcome(matured_on="2026-11-10")  # before the MinTRL leg ends


def test_membership_strengths_need_not_sum_to_one_s3_3():
    """CL-1458 plant: S3-3 (Hussain 2026-12-11, research/R-FABRIC-CONTRACT-
    2026-12-10.md section 5.6) withdrew C-L6's sum-to-1. A membership value is
    C-L10's k/(k+2) STRENGTH, so two strengths of 0.7 are a valid outcome; an
    empty membership, or a strength outside [0, 1] or not finite, is refused."""
    both = _outcome(membership={"a/b/c": 0.7, "d/e/f": 0.7})
    assert dict(both.membership) == {"a/b/c": 0.7, "d/e/f": 0.7}
    with pytest.raises(RouterMisuse, match="names no patch"):
        _outcome(membership={})
    for bad in (1.5, -0.1, float("nan"), float("inf")):
        with pytest.raises(RouterMisuse, match="strength"):
            _outcome(membership={"a/b/c": bad})


def test_an_outcome_the_fabric_never_handed_off_routes_nowhere():
    router = ReturnRouter()
    with pytest.raises(RouterMisuse, match="hand_off"):
        router.route(_outcome(), ledger_entries=[])


def test_credits_apply_only_at_a_named_boundary_and_are_shrunk():
    router = ReturnRouter()
    router.route(_outcome(), ledger_entries=[_handoff()])
    assert len(router.pending()) == 1
    report = router.apply_at_boundary(boundary_on="2026-12-31")
    credit = report["crypto/global/spot-route"]
    assert credit.raw == pytest.approx(100.0)
    assert credit.shrunk == pytest.approx(100.0 * 1 / (1 + 4.0))  # n/(n+K)
    assert "R-CL-18" in credit.basis
    assert router.pending() == ()  # applied and cleared


def test_a_member_of_two_groups_credits_each_group_unsplit():
    """CL-1458 plant: S3-3, "no split of a stock's profit". A strategy in two
    groups gives EACH group its whole contribution; the strength is carried
    on the group's member list, never multiplied into the credit."""
    router = ReturnRouter()
    outcome = _outcome(membership={"crypto/global/spot-route": 0.25,
                                   "crypto/global/majors": 0.75})
    router.route(outcome, ledger_entries=[_handoff()])
    report = router.apply_at_boundary(boundary_on="2026-12-31")
    for patch, strength in (("crypto/global/spot-route", 0.25),
                            ("crypto/global/majors", 0.75)):
        credit = report[patch]
        assert credit.raw == pytest.approx(100.0)
        assert credit.shrunk == pytest.approx(100.0 * 1 / (1 + 4.0))
        assert credit.members == (
            {"strategy_id": "STRAT-1", "contribution": 100.0,
             "strength": strength},)
        assert "S3-3" in credit.basis and "P-R16" not in credit.basis


def test_a_group_record_is_measured_across_its_members():
    """CL-1458 twin: one group, two member strategies at strength 1.0 (every
    caller today). The figures are the ones shipped before CL-1458 (raw the
    unsplit sum, shrunk by n/(n+K)), and the record names both members."""
    router = ReturnRouter()
    for sid, c in (("STRAT-1", 100.0), ("STRAT-2", -40.0)):
        router.route(_outcome(strategy_id=sid, contribution=c),
                     ledger_entries=[_handoff(sid)])
    credit = router.apply_at_boundary(
        boundary_on="2026-12-31")["crypto/global/spot-route"]
    assert credit.raw == pytest.approx(60.0)
    assert credit.n_outcomes == 2
    assert credit.shrunk == pytest.approx(60.0 * 2 / (2 + 4.0))
    assert [m["strategy_id"] for m in credit.members] == ["STRAT-1", "STRAT-2"]


def test_the_stored_group_record_names_its_members():
    """CL-1458 plant: the boundary's router row (`route_and_apply`, written to
    router_credits.jsonl) carries the group's members beside its figures, so
    the group-level record is data a learner can train on (S3-3)."""
    from adaptive_apex.prospecting.boundary_learning import route_and_apply
    rep, credits = route_and_apply(
        [_outcome(membership={"crypto/global/spot-route": 0.5,
                              "crypto/global/majors": 1.0})],
        [_handoff()], boundary_on="2026-12-31")
    assert rep["routed"] == 1
    for patch, strength in (("crypto/global/spot-route", 0.5),
                            ("crypto/global/majors", 1.0)):
        assert credits[patch]["raw"] == pytest.approx(100.0)
        assert credits[patch]["members"] == [
            {"strategy_id": "STRAT-1", "contribution": 100.0,
             "strength": strength}]


def test_an_outcome_maturing_after_the_boundary_is_refused():
    router = ReturnRouter()
    router.route(_outcome(matured_on="2027-01-15"),
                 ledger_entries=[_handoff()])
    with pytest.raises(RouterMisuse, match="next"):
        router.apply_at_boundary(boundary_on="2026-12-31")


def test_empty_inputs_return_an_empty_report_not_a_zero():
    report = ReturnRouter().apply_at_boundary(boundary_on="2026-12-31")
    assert report == {}  # nothing measured — and nothing pretending to be
