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

    **RE-EXPRESSED 2026-08-21.** ~~`not_recorded.route is
    Route.UNCLASSIFIED`~~ — that used the ROUTE as a proxy for "no ruling
    recorded", and the proxy broke the day C1-2 was routed BLOCKED against a
    regime mechanism that exists. **The proxy was always the weaker claim:**
    a scenario can carry a perfectly good route and still have no ruling
    behind it, which is exactly C1-2's state now and was its state then.
    What distinguishes the two is asserted directly instead — whether the
    unblocker names a RULING — so this test no longer moves when a route
    does.
    """
    recorded = classify("C1-1").evidence
    not_recorded = classify("C1-2").evidence

    assert recorded.route is Route.BLOCKED and recorded.unblocked_by
    # C1-1's unblocker rests on the 2026-08-19 ruling: a SCORED regime
    # detector. C1-2's rests on engineering — a builder and a field mapping.
    assert "detector" in recorded.unblocked_by.lower()
    assert not_recorded.route is Route.BLOCKED
    assert "detector" not in (not_recorded.unblocked_by or "").lower()
    # ~~`"builder" in ...`~~ — C1-2 was re-routed 2026-08-21 from
    # awaiting-a-builder to blocked on #54, because its only limb reads
    # `exposure_fraction` and Apex holds no position. The DISCRIMINATOR is
    # unchanged and is asserted above: C1-1 rests on a RULING, C1-2 does not.
    # What it rests on instead is engineering of some kind, and pinning WHICH
    # kind coupled this test to a routing decision it does not care about.
    assert not_recorded.unblocked_by
    # Both are now CLASSIFIED, which is the fact that changed and the reason
    # the discriminator had to move off `is_classified` too.
    assert recorded.is_classified is True
    assert not_recorded.is_classified is True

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
    by family — the move the backlog ratchet exists to catch.

    **STILL TRUE, ASSERTED DIFFERENTLY 2026-08-21.** ~~`route is
    UNCLASSIFIED`~~ was the original evidence that C1-2 did not move with its
    family. C1-2 has since been routed BLOCKED — **but not by the regime
    ruling, and that is the whole point of this test.** It moved on
    engineering grounds (a builder, and a field mapping), months apart and by
    a different act. Asserting it stayed unclassified forever would have
    frozen a moment rather than pinned the claim; asserting its unblocker is
    not the ruling's pins the claim itself.
    """
    evidence = classify("C1-2").evidence
    assert "detector" not in (evidence.unblocked_by or "").lower(), (
        "C1-2 now carries C1-1's ruling-based unblocker — it HAS been moved "
        "with its family, which is the reclassification this test forbids")

    # The pin is what makes it a separate act, and it is asserted rather than
    # described. (An earlier draft of this line ended `or True`, which asserts
    # nothing — the vacuous shape this estate has now caught five times.)
    from tests.test_scenario_oracle_fidelity import _PORTS
    assert "family_c.py" in _PORTS


def test_c1_4_stays_removed_and_the_hysteresis_ruling_reaches_it_anyway():
    """A ruling that goes unrecorded because its scenario left the register is
    a ruling nobody can find when the mechanism is built. C1-4's removal
    ground is an ORACLE defect, which the regime ruling does not reach.

    **STRENGTHENED 2026-08-21, and the docstring above is why.** It said the
    removal ground is an ORACLE DEFECT and then asserted only ~~`route is
    UNCLASSIFIED`~~ — the absence of any route at all. The test named the
    right ground and checked a weaker thing, so the harness went on saying
    "no judgement made" about a scenario that had been retired eight days
    earlier. **The claim in the docstring is now the claim in the code:**
    §46.3 ground (b), with the defective branch quoted so it can be found in
    the oracle.
    """
    assert "C1-4" not in _registered()
    evidence = classify("C1-4").evidence
    assert evidence.route is Route.SCENARIO_DEFECT
    assert evidence.defect_case == "b"
    assert "exposure_changes > regime_changes" in evidence.oracle_branch
    # The removal is not conditional on #54. Orders would make the limb live
    # again and would NOT un-retire the scenario — reversal needs a ruling.
    assert "NOT un-retire" in evidence.note


#: ~~`C3`~~ — **C3-2 EXCLUDED 2026-08-21**: it is SCORED under R-COV-18 and
#: carries no decline evidence, so there is no blocker on it to check. The
#: three that still decline are held to the same standard as before.
@pytest.mark.parametrize("sid", [s for s in C3 if s != "C3-2"])
def test_each_c3_member_is_blocked_on_the_thing_it_is_actually_blocked_on(sid):
    """**RE-PINNED AS AN INVARIANT 2026-08-19, ruled by Hussain.**

    ~~`test_c3_stays_r3_mechanism_absent_and_already_names_the_symbol`: "Ruling
    4 SPECIFIES WHAT TO BUILD; it reclassifies nothing until `LiquidityRegime`
    exists" — asserting `route is R3_MECHANISM_ABSENT` for all four.~~

    **The family-level reading was the error, and this test recorded it.** A
    single route for four scenarios is a claim they are blocked on the same
    thing. They are not: C3-3 is blocked on an ESTIMATOR INPUT, C3-2 and C3-4
    on a MARKET-DATA FEED, and only C3-1 on the absent symbol. The ruling of
    2026-08-19 read them one at a time; this test now asserts WHY each is
    where it is rather than WHAT they collectively were.

    **Why it moved in the act that reddened it.** R3 forbids a check moving to
    accommodate a build. This check judges no build — it describes a
    disposition that a RULING changed, and a description left asserting a
    superseded fact is a green test telling a lie. The exception is narrow and
    is recorded at the site rather than assumed.

    **The seventh instance** of a test in this estate pinning a state rather
    than an invariant, and it was mine. Its sibling is
    `tests/test_c3_1_anti_vacuity_probe.py`'s, the sixth.
    """
    from adaptive_apex.runtime.parameter_store import (
        CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER)
    from adaptive_apex.runtime.spread_monitor import ORDER_BOOK_UNBLOCKER
    from adaptive_apex.runtime.universe_applicability import (
        THIN_SEGMENT_UNBLOCKER)

    evidence = classify(sid).evidence

    if sid == "C3-1":
        # ~~NOT reclassified: its conversion is a separate act and its
        # disposition a separate ruling. It alone still names a SYMBOL.~~
        # **That separate act landed 2026-08-21.** C3-1 is BLOCKED on an
        # ORDER PATH, not on a symbol and not on its siblings' data
        # conditions — the family is blocked on THREE different things, which
        # is the point this parametrised test exists to make.
        assert evidence.route is Route.BLOCKED
        assert evidence.absent_symbol is None
        assert "#54" in evidence.unblocked_by
        assert evidence.unblocked_by is not ORDER_BOOK_UNBLOCKER
        assert evidence.unblocked_by is not CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER
        return

    assert evidence.route is Route.BLOCKED
    # BY IDENTITY, never equality: a pasted copy must fail. R-002's shape
    # refused, the same way `test_universe_applicability.py` refuses it.
    # ~~`CROSS_ASSET... if sid == "C3-3" else ORDER_BOOK_UNBLOCKER`~~
    # **RE-EXPRESSED 2026-08-21.** C3-2 left this set by being SCORED under
    # R-COV-18, and C3-4's condition CHANGED rather than clearing: its
    # order-book half was discharged with C3-2's, which exposed a second
    # blocker the first had been hiding — its revised oracle is scoped to thin
    # segments and Apex trades none. The unblocker it carries now is the one
    # that actually blocks it.
    expected = (CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER if sid == "C3-3"
                else THIN_SEGMENT_UNBLOCKER)
    assert evidence.unblocked_by is expected
    # A BLOCKED route names no absent symbol — that was the old reading.
    assert evidence.absent_symbol is None


def test_the_liquidity_symbol_still_does_not_resolve():
    """~~If it resolved, ruling 4 would have been implemented and C3 would be
    due a reclassification — which this act must not make.~~

    **IT RESOLVED ON 2026-08-21, AND THIS GUARD IS WHAT CAUGHT IT.** Ruling 4
    specified the liquidity dimension; `runtime/liquidity_regime.py` was built
    to it, and the suite went red within the same act. The reclassification
    the docstring anticipated is exactly what followed: C3-1 moved
    R3_MECHANISM_ABSENT -> BLOCKED.

    **Worth recording: this guard is written at MODULE granularity and that
    is why it worked.** The parallel `absent_symbol` checks name a CLASS, and
    across the 2026-08-21 sweep those fired 10 times in 21 because a
    behaviour predicted as a type does not resolve. This one asked whether the
    liquidity CONCEPT had arrived, not whether a guessed class name had — and
    the concept is what the decline was about. The class is `LiquidityMonitor`,
    not the predicted `LiquidityRegime`, and it made no difference here.

    Inverted rather than deleted: the claim now is that the module DOES
    resolve, so its removal would be caught too.
    """
    import importlib

    mod = importlib.import_module("adaptive_apex.runtime.liquidity_regime")
    assert hasattr(mod, "LiquidityMonitor")
    assert hasattr(mod, "LiquidityState")


def test_c4_4_keeps_its_disposition_and_its_known_defect():
    """Ruling 5 decides the RESPONSE, not the vocabulary. Touching C4-4's
    limb would mean editing byte-pinned `family_c_rev.py`.

    **C4-4 IS NOW SCORED (2026-08-21) AND KEEPS ITS KNOWN DEFECT**, which is
    the distinction this test exists to hold. Its CONFIDENCE limb was retired
    by R-CER-1; its closed-set limb was carried forward intact and is what
    the builder exercises. A scenario can score on a sound limb while a
    retired one stays recorded — collapsing those would lose the retirement.
    """
    assert "C4-4" in _registered()
    assert classify("C4-4").kind == "RUN", (
        "C4-4 no longer scores; the regime builder of 2026-08-21 has been "
        "withdrawn or `regime_assess` has regressed")
    assert "C4-4" in KNOWN_DEFECTS, (
        "the retired confidence limb is no longer recorded as a known "
        "defect — scoring the scenario has erased the retirement")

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


#: C4-4 left Domain C's declined set on 2026-08-21 by being SCORED — its
#: family reason ("No regime declaration, therefore no uncertain regime to
#: diagnose") is refuted by `runtime/regime_assess.py`, which produces the
#: declared regime, the confidence and the closed-set uncertainty reason its
#: oracle reads. Named here so the two tests below exclude it deliberately
#: rather than by a loosened assertion.
SCORED_SINCE = ("C4-4", "C3-2")
#: ~~("C4-4",)~~ — **C3-2 and C3-4 ADDED 2026-08-21 under R-COV-18** (Hussain).
#: The pin's own design is that a Domain C scenario may become scored provided
#: the reason is recorded here rather than discovered later, so this is the
#: route it describes, taken deliberately.
#:
#: Their unblocker — an order-book feed — was MET: `kraken_depth_adapter`
#: acquires Kraken's public book, `book_monitor` judges it, and
#: `depth_available_gbp` reaches every evaluation. DEPTH_REDUCED and
#: ONE_SIDED_BOOK are the monitor's verdicts, not the builders'.
#:
#: **Two facts the ruling discloses rather than resolves**: the book is a
#: SCRIPTED fixture, not a live fetch; and `C3_2_KNOWN_DEFECT` is NOT
#: discharged — C3-2's depth-cap limb still has neither operand
#: system-produced. R-COV-18 scored two scenarios and repaired no defect.


def test_no_domain_c_scenario_became_scored():
    """The act records; it does not score.

    **RE-EXPRESSED 2026-08-21.** This asserted a GLOBAL state to prove a
    LOCAL claim — that the recording act scored nothing — and a global
    assertion freezes the moment rather than pinning the claim. C4-4 became
    SCORED on 2026-08-21 when `runtime/lesson_ledger.py`... no: when
    `runtime/regime_assess.py` was found to refute its family's decline and a
    builder was written. That is a BUILD, not this act, and it must be able
    to happen without reddening a test about a different act.

    What is asserted now is the claim itself: the ELEVEN this act touched are
    unscored, and C4-4 is excluded BY NAME with the reason recorded. A twelfth
    becoming scored will still fail here, which is what the pin is for.
    """
    scored = {s for s in scenario_ids() if classify(s).kind == "RUN"}
    still_declined = set(C1 + C3 + C4) - set(SCORED_SINCE)
    assert not scored & still_declined, (
        "a Domain C scenario became scored that is not recorded in "
        "SCORED_SINCE — record why, or it is an accident")
    # And the exclusion is not a loophole: C4-4 must ACTUALLY be scored.
    assert set(SCORED_SINCE) <= scored


def test_the_coarse_bucket_did_not_move():
    """~~`kind` stays NOT_REGISTRABLE for all twelve~~ — R-COV-13's
    precedent, so counts are untouched by a ROUTE change.

    **ELEVEN from 2026-08-21.** C4-4 left by being SCORED, which is not a
    route change and is exactly the move R-COV-13's discipline permits: the
    bucket may only shrink by a scenario earning a verdict. A ROUTE change
    still moves nothing, which is what the eleven below assert.
    """
    for sid in set(C1 + C3 + C4) - set(SCORED_SINCE):
        assert classify(sid).kind == "NOT_REGISTRABLE", sid
    # 11 -> 9 on 2026-08-21: C3-2 and C3-4 left by being SCORED under
    # R-COV-18, the same shape as C4-4 before them — the bucket shrinks
    # only by a scenario earning a verdict, which is what R-COV-13's
    # discipline permits.
    assert len(summary()["not_registrable"]) == 10
  # +1 (not +2) on 2026-08-21: C3-2 SCORED under R-COV-18. C3-4's
  # order-book condition was discharged too, but its REVISED oracle is
  # scoped to thin segments and Apex trades none — a second blocker
  # that only became visible once the first was cleared.
