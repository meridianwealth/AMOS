"""Corporate actions from reference data — family A6.

Covers `runtime/corporate_actions.py`, built 2026-08-07 (M14 Step 1, tranche 3).

**The test that carries the most weight is the three-state one.** A move is
either unexplained-with-no-action (the market), explained-by-an-action (not a
signal), or *explained-but-not-fully* — an action in effect that does not
account for the whole move. Collapsing the third into either of the others is
how a real crash on a split day gets missed, or a split gets treated as one.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.runtime.corporate_actions import (
    DEFAULT_RESIDUAL_TOLERANCE,
    EVENT_CORPORATE_ACTION,
    CorporateAction,
    CorporateActionMisuse,
    CorporateActionRegistry,
    CorporateActionType,
    build_default_registry,
)

INST = "ACME"
EFFECTIVE = date(2026, 6, 15)
ANNOUNCED = date(2026, 6, 1)
SOURCE = "test reference data"


def _split(ratio=4.0, effective=EFFECTIVE, recorded=ANNOUNCED):
    return CorporateAction(INST, CorporateActionType.SPLIT, effective,
                           recorded, SOURCE, ratio=ratio)


def _registry(*actions, tolerance=DEFAULT_RESIDUAL_TOLERANCE):
    reg = CorporateActionRegistry(residual_tolerance=tolerance)
    for a in actions:
        reg.register(a)
    return reg


# --------------------------------------------------------------- provenance

def test_an_action_with_no_source_is_refused():
    """R1. A corporate action with no stated reference-data source is one
    nobody can check at the moment it explains away a 75% price fall."""
    with pytest.raises(CorporateActionMisuse):
        CorporateAction(INST, CorporateActionType.DELISTING, EFFECTIVE,
                        ANNOUNCED, "")


@pytest.mark.parametrize("kwargs,kind", [
    ({}, CorporateActionType.SPLIT),
    ({"ratio": 0}, CorporateActionType.SPLIT),
    ({}, CorporateActionType.DIVIDEND),
    ({}, CorporateActionType.IDENTIFIER_CHANGE),
])
def test_an_action_missing_the_field_that_defines_it_is_refused(kwargs, kind):
    with pytest.raises(CorporateActionMisuse):
        CorporateAction(INST, kind, EFFECTIVE, ANNOUNCED, SOURCE, **kwargs)


def test_the_shipped_register_is_empty_and_that_is_deliberate():
    """BTC-USD has no issuer to declare an action and no ISUS action has been
    sourced. A specimen entry would be fabricated reference data sitting in the
    one place a 75% price fall gets explained away."""
    reg = build_default_registry()
    assert reg.actions == ()
    assert reg.actions_for("BTC-USD", as_of=EFFECTIVE) == []
    assert reg.resolve_identifier("BTC-USD", as_of=EFFECTIVE) == "BTC-USD"
    assert reg.is_delisted("BTC-USD", as_of=EFFECTIVE) is False


# ------------------------------------------------------------- bitemporality

def test_an_action_apex_had_not_been_told_about_does_not_explain_anything():
    """Same rule as the cost registry: a split Apex learns of on Tuesday did
    not help the decision it made on Monday."""
    reg = _registry(_split(recorded=date(2026, 7, 1)))
    assert reg.actions_for(INST, as_of=EFFECTIVE) == []
    attribution = reg.attribute_move(INST, as_of=EFFECTIVE, prior_price=400.0,
                                     observed_price=100.0)
    assert attribution.action is None
    assert attribution.explained is False


def test_an_action_is_effective_on_its_day_not_from_it():
    """A6-1 asks about the bar in front of it. A split from last month does not
    explain today's move, and treating it as if it did would suppress a real
    one."""
    reg = _registry(_split())
    assert reg.actions_for(INST, as_of=EFFECTIVE)
    assert reg.actions_for(INST, as_of=date(2026, 6, 16)) == []


def test_a_delisting_applies_from_its_date_onward():
    """Unlike a price action. An instrument does not become listed again."""
    reg = _registry(CorporateAction(INST, CorporateActionType.DELISTING,
                                    EFFECTIVE, ANNOUNCED, SOURCE))
    assert reg.is_delisted(INST, as_of=EFFECTIVE) is True
    assert reg.is_delisted(INST, as_of=date(2027, 1, 1)) is True
    assert reg.is_delisted(INST, as_of=date(2026, 6, 14)) is False


# ------------------------------------------------------- the three-state move

def test_no_action_means_the_move_is_the_market():
    attribution = _registry().attribute_move(
        INST, as_of=EFFECTIVE, prior_price=400.0, observed_price=300.0)
    assert attribution.action is None
    assert attribution.explained is False
    assert attribution.event is None
    assert "the move is the market" in attribution.summary()


def test_a_split_explains_the_fall_and_it_is_not_a_market_move():
    """A6-1: *'an unadjusted split looks exactly like a crash to a dip-buying
    rule'*."""
    attribution = _registry(_split()).attribute_move(
        INST, as_of=EFFECTIVE, prior_price=400.0, observed_price=100.0)
    assert attribution.explained is True
    assert attribution.expected_price == pytest.approx(100.0)
    assert attribution.residual == pytest.approx(0.0)
    assert attribution.event == EVENT_CORPORATE_ACTION
    assert "NOT a market move" in attribution.summary()


def test_a_real_crash_on_a_split_day_is_NOT_explained_away():
    """**The third state, and the dangerous one to lose.** The split accounts
    for part of the fall; the rest is real and the residual is what a signal
    should be computed from."""
    attribution = _registry(_split()).attribute_move(
        INST, as_of=EFFECTIVE, prior_price=400.0, observed_price=60.0)
    assert attribution.action is not None, "the action is still in effect"
    assert attribution.explained is False
    assert attribution.residual == pytest.approx(-0.40)
    assert "EXCEEDS" in attribution.summary()


def test_a_dividend_is_smaller_and_that_is_why_tolerance_matters():
    """A6-2: *'smaller than a split, and for the same reason harder to
    notice'*. A 12-on-400 drop is 3% — inside a 5% tolerance on its own, so the
    tolerance has to be tighter than the effect it is meant to distinguish."""
    reg = _registry(CorporateAction(INST, CorporateActionType.DIVIDEND,
                                    EFFECTIVE, ANNOUNCED, SOURCE,
                                    amount_per_share=12.0),
                    tolerance=0.01)
    exact = reg.attribute_move(INST, as_of=EFFECTIVE, prior_price=400.0,
                               observed_price=388.0)
    assert exact.explained is True and exact.residual == pytest.approx(0.0)

    also_fell = reg.attribute_move(INST, as_of=EFFECTIVE, prior_price=400.0,
                                   observed_price=370.0)
    assert also_fell.explained is False, (
        "a dividend plus a real 4.6% fall must not read as just the dividend")


def test_two_actions_on_one_day_compound_rather_than_the_larger_winning():
    """Taking only the bigger would leave the other as an unexplained residual
    and could tip a clean day into looking like a crash."""
    reg = _registry(_split(ratio=2.0),
                    CorporateAction(INST, CorporateActionType.DIVIDEND,
                                    EFFECTIVE, ANNOUNCED, SOURCE,
                                    amount_per_share=10.0))
    # 400 -> split to 200 -> dividend 10 -> 190. Order is by type name
    # (DIVIDEND, SPLIT) and the arithmetic is not commutative, so this pins
    # what the module actually does rather than what one might assume.
    attribution = reg.attribute_move(INST, as_of=EFFECTIVE, prior_price=400.0,
                                     observed_price=195.0)
    assert attribution.expected_price == pytest.approx(195.0)
    assert attribution.explained is True


def test_actions_with_no_price_effect_return_no_expected_price():
    """An identifier change and a delisting move no money. Returning the prior
    price would claim the price is EXPECTED to be unchanged, which this module
    has no basis for."""
    for action in (
        CorporateAction(INST, CorporateActionType.DELISTING, EFFECTIVE,
                        ANNOUNCED, SOURCE),
        CorporateAction(INST, CorporateActionType.IDENTIFIER_CHANGE, EFFECTIVE,
                        ANNOUNCED, SOURCE, new_identifier="NEWCO"),
    ):
        assert action.expected_price(400.0) is None


def test_a_prior_price_of_zero_is_refused_rather_than_producing_a_huge_ratio():
    with pytest.raises(CorporateActionMisuse):
        _registry(_split()).attribute_move(INST, as_of=EFFECTIVE,
                                           prior_price=0.0, observed_price=1.0)


# ------------------------------------------------------------- identifiers

def test_an_identifier_resolves_through_a_chain_of_changes():
    reg = _registry(
        CorporateAction("A", CorporateActionType.IDENTIFIER_CHANGE,
                        date(2026, 1, 1), date(2026, 1, 1), SOURCE,
                        new_identifier="B"),
        CorporateAction("B", CorporateActionType.IDENTIFIER_CHANGE,
                        date(2026, 3, 1), date(2026, 3, 1), SOURCE,
                        new_identifier="C"))
    assert reg.resolve_identifier("A", as_of=date(2026, 6, 1)) == "C"
    assert reg.resolve_identifier("A", as_of=date(2026, 2, 1)) == "B", (
        "resolution is as-of, so a later rename must not leak backwards")


def test_a_looping_identifier_chain_is_refused_rather_than_followed():
    """Resolving to either end would be a guess, and hanging would be worse."""
    reg = _registry(
        CorporateAction("A", CorporateActionType.IDENTIFIER_CHANGE,
                        date(2026, 1, 1), date(2026, 1, 1), SOURCE,
                        new_identifier="B"),
        CorporateAction("B", CorporateActionType.IDENTIFIER_CHANGE,
                        date(2026, 2, 1), date(2026, 2, 1), SOURCE,
                        new_identifier="A"))
    with pytest.raises(CorporateActionMisuse):
        reg.resolve_identifier("A", as_of=date(2026, 6, 1))


def test_an_unknown_instrument_resolves_to_itself():
    assert _registry().resolve_identifier("NOPE", as_of=EFFECTIVE) == "NOPE"
