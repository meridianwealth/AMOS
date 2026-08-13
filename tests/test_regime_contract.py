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
