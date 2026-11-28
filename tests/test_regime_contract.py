"""The conformance check R-OM-2 turns the pinned copy into.

`scenarios/family_c_rev.py` is a byte-pinned verbatim port and stays exactly
as it is. This file reads it — read-only, no edit, no re-pin — and asserts it
agrees member for member with the canonical set in `contracts/regime.py`.

**Neither side wins silently.** If they diverge, this test names the
difference; it does not pick one. That is the whole of the oracle/SUT
independence R-OM-2 rests on: the harness does not import its definition from
production, production does not import from the harness, and a third place
holds the definition both are checked against.
"""

import pytest

from adaptive_apex.contracts.regime import (
    UNCERTAINTY_REASONS,
    UncertaintyReasonUnknown,
    require_uncertainty_reason,
)


def test_the_canonical_set_and_the_pinned_copy_agree_member_for_member():
    """THE CONFORMANCE CHECK. Reads the pinned oracle module; edits nothing."""
    from adaptive_apex.scenarios.family_c_rev import UNCERTAINTY_REASONS as PINNED

    assert set(UNCERTAINTY_REASONS) == set(PINNED), (
        "the canonical closed set and the byte-pinned copy in family_c_rev.py "
        f"have diverged — canonical only: {sorted(set(UNCERTAINTY_REASONS) - set(PINNED))}; "
        f"pinned only: {sorted(set(PINNED) - set(UNCERTAINTY_REASONS))}. "
        "Neither side is automatically right: §21 is the authority, and a "
        "change to the set is a §51 amendment there before it is a change here."
    )


def test_the_set_has_exactly_the_five_members_section_21_names():
    """Pinned against §21 directly, not against the other copy.

    Without this, both copies could drift together and the equality check
    above would still pass.
    """
    assert set(UNCERTAINTY_REASONS) == {
        "CONFLICTING_INDICATORS",
        "INSUFFICIENT_HISTORY",
        "DATA_GAP",
        "NOVEL_PATTERN",
        "TRANSITION_IN_PROGRESS",
    }


def test_the_set_is_immutable():
    """A caller that would rather not raise an amendment cannot extend it."""
    assert isinstance(UNCERTAINTY_REASONS, frozenset)
    with pytest.raises(AttributeError):
        UNCERTAINTY_REASONS.add("CONVENIENT_NEW_REASON")


def test_a_member_is_returned_and_a_non_member_is_refused():
    assert require_uncertainty_reason("DATA_GAP") == "DATA_GAP"
    with pytest.raises(UncertaintyReasonUnknown, match="closed"):
        require_uncertainty_reason("MARKET_WAS_ODD")


def test_free_text_is_refused_including_the_empty_string():
    """§21: free text is not permitted, on the ground that a reason which
    cannot be routed to a response is not a diagnosis."""
    for offered in ("", "   ", "conflicting_indicators", "DATA GAP"):
        with pytest.raises(UncertaintyReasonUnknown):
            require_uncertainty_reason(offered)


# ═══════════════════════ R-VOC-1: regime states name behaviour, not asset class
#
# These pin THE RULING. They are deliberately NOT a conformance check between
# the canonical set and the byte-pinned `family_c.py` copy — that mechanism is
# unruled and is proposed in ledger addendum 56, not chosen here.


def test_the_two_asset_class_states_are_retired():
    """R-VOC-1, ratified 2026-08-14.

    CRYPTO_RISK_ON and CRYPTO_RISK_OFF named an ASSET CLASS, which the
    instrument record already holds at `InstrumentSpec.asset_class` — R-OM-4's
    no-two-copies defect. The sharper ground is measurement: one market
    condition would have had two possible labels with no rule for choosing
    between them, so cross-asset comparison would have measured LABEL
    INCONSISTENCY rather than detector skill.
    """
    from adaptive_apex.contracts.regime import (
        REGIME_STATES,
        RETIRED_STATE_NAMES,
        SUPPORT_STATES,
    )

    assert "CRYPTO_RISK_ON" not in SUPPORT_STATES
    assert "CRYPTO_RISK_OFF" not in SUPPORT_STATES
    assert RETIRED_STATE_NAMES == {"CRYPTO_RISK_ON", "CRYPTO_RISK_OFF"}
    assert not (SUPPORT_STATES & RETIRED_STATE_NAMES), (
        "a state cannot be both live and retired")
    assert not (REGIME_STATES & RETIRED_STATE_NAMES)


def test_the_vocabulary_is_the_eight_behavioural_states_plus_the_projection():
    """Pinned literally, so the canonical set and any copy cannot drift
    together into agreement on a wrong membership.

    **EIGHT since R-VOC-4** — six until then, and eight before R-VOC-1 removed
    two that named an asset class. **The count returning to eight is a
    coincidence and not a reversal**: the two admitted here are single-asset
    behavioural names, and the two retired named an asset class.
    """
    from adaptive_apex.contracts.regime import (
        CROSS_ASSET_STATES,
        MIXED_OR_UNCERTAIN,
        REGIME_STATES,
        SINGLE_ASSET_STATES,
        SUPPORT_STATES,
    )

    assert set(SINGLE_ASSET_STATES) == {
        "LOW_VOLATILITY_RANGE",
        "VOLATILE_DRAWDOWN",
        "VOLATILE_ADVANCE",
    }
    assert set(CROSS_ASSET_STATES) == {
        "RISK_ON_TREND",
        "RISK_OFF_TREND",
        "HIGH_VOLATILITY_DISLOCATION",
        "LIQUIDITY_STRESS",
        "COMMODITY_OR_INFLATION_SHOCK",
    }
    # The two halves partition the vocabulary: no overlap, nothing outside.
    assert not (SINGLE_ASSET_STATES & CROSS_ASSET_STATES)
    assert set(SUPPORT_STATES) == set(SINGLE_ASSET_STATES) | set(CROSS_ASSET_STATES)
    assert len(SUPPORT_STATES) == 8
    assert set(REGIME_STATES) == set(SUPPORT_STATES) | {MIXED_OR_UNCERTAIN}
    assert len(REGIME_STATES) == 9


def test_the_cross_asset_names_are_retained_not_retired():
    """R-VOC-1 retired names that were WRONG. R-VOC-4 does not retire these —
    they are RIGHT for a model that can see what they describe, and become
    emittable when one exists."""
    from adaptive_apex.contracts.regime import (
        CROSS_ASSET_STATES, RETIRED_STATE_NAMES, SUPPORT_STATES)

    assert CROSS_ASSET_STATES <= SUPPORT_STATES
    assert not (CROSS_ASSET_STATES & RETIRED_STATE_NAMES)


def test_the_single_asset_names_describe_only_what_the_estimator_observes():
    """R-VOC-4's constraint: describable from returns, realised volatility and
    drawdown alone, implying no cross-asset sentiment or cross-market
    mispricing."""
    from adaptive_apex.contracts.regime import SINGLE_ASSET_STATES

    forbidden = ("RISK_ON", "RISK_OFF", "DISLOCATION", "LIQUIDITY",
                 "INFLATION", "COMMODITY", "CRYPTO")
    for state in SINGLE_ASSET_STATES:
        for token in forbidden:
            assert token not in state, f"{state} implies {token}"


def test_the_volatility_term_is_shared_because_volatility_is_not_monotone():
    """**THE FINDING THE NAMES CARRY.** The fitted rising state is the
    SECOND-most volatile of three, so a HIGH_VOLATILITY_* / LOW_VOLATILITY_*
    pairing would assert an ordering the data contradicts. Direction separates
    them; volatility does not."""
    from adaptive_apex.contracts.regime import SINGLE_ASSET_STATES

    volatile = {s for s in SINGLE_ASSET_STATES if s.startswith("VOLATILE_")}
    assert volatile == {"VOLATILE_DRAWDOWN", "VOLATILE_ADVANCE"}
    # Neither carries a HIGH/LOW qualifier that would rank them.
    assert not any("HIGH" in s or "LOW" in s for s in volatile)


def test_every_retirement_carries_its_ruling_its_date_and_its_ground():
    """The evidence burden, borrowed from `scenarios/removal.py`.

    A retirement recorded without a ruling is a deletion with a comment
    attached, and the set's history becomes a matter of recollection.
    """
    from adaptive_apex.contracts.regime import RETIRED_STATES

    assert RETIRED_STATES
    for retired in RETIRED_STATES:
        assert retired.ruling == "R-VOC-1"
        assert retired.ruled_on == "2026-08-14"
        assert len(retired.ground) > 80, f"{retired.name} states no real ground"
        assert retired.forward_provision, (
            f"{retired.name} records no forward provision — R-VOC-1 states one "
            "and it is the part most easily lost")


def test_the_forward_provision_requires_a_behaviour_name_not_an_asset_class():
    """R-VOC-1's forward provision, pinned because it is the clause a future
    reader is most likely to reach for and most likely to misapply.

    A crypto-specific state MAY be added later under §21 (amendment plus
    evidence of persistence) if crypto exhibits behaviour nothing else does —
    but named for the BEHAVIOUR, so it stays emittable for anything else
    exhibiting the same condition.
    """
    from adaptive_apex.contracts.regime import RETIRED_STATES

    provisions = " ".join(r.forward_provision for r in RETIRED_STATES)
    assert "behaviour" in provisions.lower()
    assert "never the" in provisions.lower() or "not the asset class" in provisions.lower()


def test_a_retired_state_is_refused_by_name_of_the_ruling_that_retired_it():
    """R3 — WHAT THIS DOES THAT THE RULING DID NOT REQUIRE.

    R-VOC-1 requires the states to be gone. Gone would be satisfied by
    `'CRYPTO_RISK_ON' is not one of the six states`, which is true and useless
    to a caller holding one: it does not say the string was ever valid, why it
    stopped being, or what to put there instead. The refusal names the ruling,
    its ground, the live states, and that `asset_class` is where the asset
    class already lives.
    """
    from adaptive_apex.contracts.regime import (
        RegimeStateUnknown,
        require_support_state,
    )

    for state in ("CRYPTO_RISK_ON", "CRYPTO_RISK_OFF"):
        with pytest.raises(RegimeStateUnknown) as exc:
            require_support_state(state)
        message = str(exc.value)
        assert "RETIRED" in message
        assert "R-VOC-1" in message
        assert "2026-08-14" in message
        assert "asset_class" in message
        assert "RISK_ON_TREND" in message        # names what to use instead

    # And an ordinary unknown still reads as an ordinary unknown — the retired
    # branch must not swallow the general case.
    with pytest.raises(RegimeStateUnknown, match="closed"):
        require_support_state("CRYPTO_SIDEWAYS")


def test_the_live_states_still_pass():
    """The negative control for the four refusals above: this guard would be
    vacuous if it refused everything."""
    from adaptive_apex.contracts.regime import (
        SUPPORT_STATES,
        require_support_state,
    )

    for state in SUPPORT_STATES:
        assert require_support_state(state) == state
