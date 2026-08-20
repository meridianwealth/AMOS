"""Domain C's five regime rulings, recorded against the register.

**A RECORDING ACT. NOTHING SCORES AND NO VERDICT MOVES.** Two of the five
reclassify anything at all; the other three reach scenarios whose disposition
they do not touch, and are recorded so a ruling does not go missing merely
because its scenario left the register or was already correctly routed.
"""
from __future__ import annotations

import pytest

from adaptive_apex.scenarios.apex_harness_m11 import (
    classify,
    scenario_ids,
    summary,
)
from adaptive_apex.scenarios.decline_evidence import (
    DeclineEvidence,
    DeclineEvidenceMisuse,
    Route,
)
from adaptive_apex.scenarios.register_ceremony import KNOWN_DEFECTS, register_ids

C1 = ("C1-1", "C1-2", "C1-3", "C1-4")
C3 = ("C3-1", "C3-2", "C3-3", "C3-4")
C4 = ("C4-1", "C4-2", "C4-3", "C4-4")
RULED_BLOCKED = ("C1-1", "C1-3")


def _registered() -> set:
    from adaptive_apex.scenarios.apex_harness import BUILDERS as B
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES as O
    return set(register_ids(list(O) + list(B)))


# ───────────────────────── ruling 1: the only reclassification


@pytest.mark.parametrize("sid", RULED_BLOCKED)
def test_c1_1_and_c1_3_are_blocked_on_a_scored_regime_detector(sid):
    """Ruling 1's own deferral clause IS the unblocker, which is what makes
    this the cheapest kind of change — R-COV-13's precedent, where the
    universe ten moved with a named unblocker, scored nothing and moved no
    verdict."""
    evidence = classify(sid).evidence

    assert evidence.route is Route.BLOCKED
    assert evidence.unblocked_by, "BLOCKED with no unblocker is not a route"
    assert "SCORED" in evidence.unblocked_by
    assert "detector" in evidence.unblocked_by.lower()
    # The reason the deferral exists, not merely that it exists.
    assert "PlaceholderEstimator" in evidence.unblocked_by


def test_both_blocked_scenarios_carry_the_SAME_unblocking_condition():
    """One condition clears both. Two wordings would let a reader think there
    were two conditions, so the text is deliberately shared rather than
    paraphrased."""
    texts = [classify(s).evidence.unblocked_by for s in RULED_BLOCKED]
    assert len(set(texts)) == 1, "the two carry different wordings"
    # Identity, not equality: they must be the SAME object, so a future edit
    # to one cannot silently diverge from the other.
    assert texts[0] is texts[1]


def test_the_ruling_is_recorded_as_constant_risk_variable_size():
    """Not a blanket cut on any regime change — the distinction the ruling
    turns on, and the one most easily lost in a later summary."""
    text = classify("C1-1").evidence.unblocked_by
    assert "CONSTANT RISK" in text and "VARIABLE SIZE" in text
    assert "INVERSELY" in text
    assert "NOT a blanket cut" in text


# ───────────────────────── recorded vs not: three distinguishable states


def test_a_scenario_with_a_recorded_ruling_is_distinguishable_from_one_without():
    """**THE CONTROL THE ACT ASKS FOR.** Three states, not two.

    C1-1 carries a ruling; C1-2 does not (its ruling is a byte-pinned
    reference-side act); and an evidence object with an EMPTY unblocker
    cannot be built at all. So 'recorded', 'not recorded' and 'recorded
    blank' are three different things, and only the first two exist.
    """
    recorded = classify("C1-1").evidence
    not_recorded = classify("C1-2").evidence

    assert recorded.route is Route.BLOCKED and recorded.unblocked_by
    assert not_recorded.route is Route.UNCLASSIFIED
    assert not getattr(not_recorded, "unblocked_by", None)
    assert recorded.is_classified is True
    assert not_recorded.is_classified is False

    # The third state is unrepresentable, and that is asserted rather than
    # assumed: a blank unblocker is refused at construction.
    with pytest.raises(DeclineEvidenceMisuse, match="unblocked_by"):
        DeclineEvidence(route=Route.BLOCKED, unblocked_by="")
    with pytest.raises(DeclineEvidenceMisuse, match="unblocked_by"):
        DeclineEvidence(route=Route.BLOCKED)


def test_the_unblocked_by_requirement_actually_fires():
    """Verified rather than assumed, per the act. The existing
    `Route.BLOCKED` discipline is what carries this act, so it is exercised
    here rather than trusted."""
    with pytest.raises(DeclineEvidenceMisuse):
        DeclineEvidence(route=Route.BLOCKED, unblocked_by=None)

    # And the negative control: a complete one constructs.
    ok = DeclineEvidence(route=Route.BLOCKED, unblocked_by="a scored detector")
    assert ok.route is Route.BLOCKED and ok.is_classified


# ───────────────────────── the three rulings that change nothing


def test_c1_2_did_not_move_because_its_ruling_is_a_byte_pinned_change():
    """Persistence 3-up-from-2 lives in `family_c.py`, which is byte-pinned.
    A rule that moved all four C1 scenarios would have been reclassification
    by family — the move the backlog ratchet exists to catch."""
    assert classify("C1-2").evidence.route is Route.UNCLASSIFIED

    # The pin is what makes it a separate act, and it is asserted rather than
    # described. (An earlier draft of this line ended `or True`, which asserts
    # nothing — the vacuous shape this estate has now caught five times.)
    from tests.test_scenario_oracle_fidelity import _PORTS
    assert "family_c.py" in _PORTS


def test_c1_4_stays_removed_and_the_hysteresis_ruling_reaches_it_anyway():
    """A ruling that goes unrecorded because its scenario left the register is
    a ruling nobody can find when the mechanism is built. C1-4's removal
    ground is an ORACLE defect, which the regime ruling does not reach."""
    assert "C1-4" not in _registered()
    assert classify("C1-4").evidence.route is Route.UNCLASSIFIED


@pytest.mark.parametrize("sid", C3)
def test_c3_stays_r3_mechanism_absent_and_already_names_the_symbol(sid):
    """Ruling 4 SPECIFIES WHAT TO BUILD; it reclassifies nothing until
    `LiquidityRegime` exists."""
    evidence = classify(sid).evidence
    assert evidence.route is Route.R3_MECHANISM_ABSENT
    assert evidence.absent_symbol == \
        "adaptive_apex.runtime.liquidity_regime:LiquidityRegime"


def test_the_liquidity_symbol_still_does_not_resolve():
    """If it resolved, ruling 4 would have been implemented and C3 would be
    due a reclassification — which this act must not make."""
    import importlib
    with pytest.raises(ImportError):
        importlib.import_module("adaptive_apex.runtime.liquidity_regime")


def test_c4_4_keeps_its_disposition_and_its_known_defect():
    """Ruling 5 decides the RESPONSE, not the vocabulary. Touching C4-4's
    limb would mean editing byte-pinned `family_c_rev.py`."""
    assert "C4-4" in _registered()
    assert classify("C4-4").kind == "NOT_REGISTRABLE"
    assert "C4-4" in KNOWN_DEFECTS

    from tests.test_scenario_oracle_fidelity import _PORTS
    assert "family_c_rev.py" in _PORTS, (
        "the file carrying C4-4's limb is no longer byte-pinned — the reason "
        "the limb was retained rather than excised has changed")


@pytest.mark.parametrize("sid", ("C4-1", "C4-2", "C4-3"))
def test_the_three_removed_c4_scenarios_stay_removed(sid):
    """Removed under §46.3(b) on oracle-defect grounds the regime rulings do
    not reach. C4-1's `cost_schedule_used` carries a provenance identifier
    and can never equal 'MOMENTUM' — unreachable by construction, and
    independent of every ruling in this act."""
    assert sid not in _registered()


# ───────────────────────── nothing scored, nothing moved


def test_the_register_still_holds_180_and_the_removals_are_unchanged():
    from adaptive_apex.scenarios.apex_harness import BUILDERS as B
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES as O

    all_ids = list(O) + list(B)
    kept = register_ids(all_ids)
    assert len(all_ids) == 184 and len(kept) == 180
    assert sorted(set(all_ids) - set(kept)) == ["C1-4", "C4-1", "C4-2", "C4-3"]


def test_no_domain_c_scenario_became_scored():
    """The act records; it does not score."""
    scored = {s for s in scenario_ids() if classify(s).kind == "RUN"}
    assert not scored & set(C1 + C3 + C4)


def test_the_coarse_bucket_did_not_move():
    """`kind` stays NOT_REGISTRABLE for all twelve — R-COV-13's precedent, so
    counts are untouched and the pinned 12 still holds."""
    for sid in C1 + C3 + C4:
        assert classify(sid).kind == "NOT_REGISTRABLE", sid
    assert len(summary()["not_registrable"]) == 12
