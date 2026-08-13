"""The regime contract — the closed uncertainty set, in a neutral home.

R-OM-2, ratified 2026-08-13.

THE DEFECT THIS CLOSES
----------------------
The five-member closed set existed in exactly ONE place in the estate:
`scenarios/family_c_rev.py`, a byte-pinned verbatim port of the Meridian
reference. Production had no copy at all, so any production code needing the
set had two options — import from the harness, which makes the system under
test read its definition from the thing that judges it, or restate the five
members, which is a second source for one fact.

**The pinned copy is not moved and not edited.** It stays exactly where it is,
byte-identical, and becomes a CONFORMANCE CHECK: one equality test asserts
this module and the pinned copy agree member for member. If they ever diverge,
the test says so; neither side silently wins.

WHY §21 IS THE AUTHORITY AND NOT family_c_rev
----------------------------------------------
§21 states the set and states why it is closed: *"Each implies a different
response - wait for resolution, accept that this regime may never resolve on
the data held, repair the feed rather than the model, or escalate - so an
uncertainty declared without a reason cannot be acted on and cannot be
improved. Free text is not permitted: a reason that cannot be routed to a
response is not a diagnosis."*

The members below are transcribed from §21, and were checked member for member
against both §21 and `family_c_rev.py:21-27` on 2026-08-13.

ADDING A MEMBER IS AN AMENDMENT, NOT AN EDIT
--------------------------------------------
The set is closed. A sixth reason is a §51 amendment to §21, and it lands
there first — not here, and not in a caller that finds the five insufficient.
"""

from __future__ import annotations


#: Why the system does not know which regime it is in. Each member routes to a
#: DIFFERENT response, which is what makes the set closed rather than a
#: vocabulary — see the module docstring.
#:
#: A frozenset because membership is the only question anyone asks of it, and
#: because an immutable set cannot be extended by a caller that would rather
#: not raise an amendment.
UNCERTAINTY_REASONS: frozenset[str] = frozenset({
    # signals disagree -> wait for resolution
    "CONFLICTING_INDICATORS",
    # too little data -> may never resolve on the data held
    "INSUFFICIENT_HISTORY",
    # inputs missing -> repair the feed, not the model
    "DATA_GAP",
    # matches no known regime -> escalate
    "NOVEL_PATTERN",
    # between regimes -> expect resolution
    "TRANSITION_IN_PROGRESS",
})


class UncertaintyReasonUnknown(ValueError):
    """A reason outside the closed set was offered.

    Raised rather than accepted: §21 forbids free text on the ground that a
    reason which cannot be routed to a response is not a diagnosis. Accepting
    an unknown string would record an uncertainty nobody can act on, which is
    the state the closed set exists to prevent.
    """


def require_uncertainty_reason(reason: str) -> str:
    """Return `reason` if it is a member of the closed set, else raise.

    A function rather than a bare `in` check at each call site, so that the
    refusal and its wording live in one place — the same reasoning
    `cost_registry` records for `CostScheduleAbsent`.
    """
    if reason not in UNCERTAINTY_REASONS:
        raise UncertaintyReasonUnknown(
            f"{reason!r} is not one of the five reasons §21 permits: "
            f"{sorted(UNCERTAINTY_REASONS)}. The set is closed; a sixth "
            "reason is a §51 amendment to §21, not a new string here."
        )
    return reason


# ═════════════════════ THE REGIME STATE VOCABULARY (Step 5, 2026-08-13)
#
# R-OM-2 ruled the uncertainty closed set into a neutral home. The regime state
# vocabulary has the IDENTICAL problem and takes the identical remedy: the nine
# members live only in `scenarios/family_c.py:24`, a byte-pinned harness module,
# so production either imports its vocabulary from the thing that judges it or
# restates nine strings. This is R-OM-2 applied to a second set, not a new
# decision.
#
# **THREE-STATES CAPS THE SUPPORT, NOT THE VOCABULARY.** §21 limits a call to at
# most three states; it does not limit which nine a state may be drawn from. A
# call chooses up to three of the substantive members below and puts no mass on
# the rest.
#
# **MIXED_OR_UNCERTAIN IS NOT A SUPPORT MEMBER.** It is in the vocabulary
# because the declared-regime PROJECTION can take it, but no probability is ever
# placed on it: §21 makes uncertainty "a property of the distribution... where no
# state dominates". Putting mass on "I do not know" would state uncertainty twice
# — once in the shape of the distribution and once as a state competing with the
# others — and the two could then disagree.

#: The eight states a distribution may place mass on.
SUPPORT_STATES: frozenset[str] = frozenset({
    "RISK_ON_TREND",
    "RISK_OFF_TREND",
    "LOW_VOLATILITY_RANGE",
    "HIGH_VOLATILITY_DISLOCATION",
    "LIQUIDITY_STRESS",
    "COMMODITY_OR_INFLATION_SHOCK",
    "CRYPTO_RISK_ON",
    "CRYPTO_RISK_OFF",
})

#: The declared-regime projection where no state dominates. Derived, never a
#: support member — see above.
MIXED_OR_UNCERTAIN = "MIXED_OR_UNCERTAIN"

#: The full nine-member vocabulary, for conformance against the pinned copy.
REGIME_STATES: frozenset[str] = SUPPORT_STATES | {MIXED_OR_UNCERTAIN}

#: §21: a call carries at most three states. A cap and not a target — two
#: states, or one, are ordinary.
MAX_SUPPORT_STATES = 3


class RegimeStateUnknown(ValueError):
    """A state outside the nine-member vocabulary was offered."""


def require_support_state(state: str) -> str:
    """Return `state` if a distribution may place mass on it, else raise.

    Refuses MIXED_OR_UNCERTAIN specifically, and the message says why: it is a
    projection of the distribution's shape, not something the distribution can
    contain.
    """
    if state == MIXED_OR_UNCERTAIN:
        raise RegimeStateUnknown(
            f"{MIXED_OR_UNCERTAIN!r} is a projection of a distribution in which "
            "no state dominates, not a state a distribution may place mass on. "
            "Leave the mass on the substantive states and let the flag derive."
        )
    if state not in SUPPORT_STATES:
        raise RegimeStateUnknown(
            f"{state!r} is not one of the eight states §21's vocabulary permits "
            f"mass on: {sorted(SUPPORT_STATES)}. The vocabulary is closed; a "
            "ninth substantive state is a §51 amendment."
        )
    return state
