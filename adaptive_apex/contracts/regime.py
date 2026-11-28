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

from dataclasses import dataclass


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
# vocabulary has the IDENTICAL problem and takes the identical remedy: the
# members lived only in `scenarios/family_c.py:24`, a byte-pinned harness
# module, so production either imports its vocabulary from the thing that
# judges it or restates the strings. This is R-OM-2 applied to a second set,
# not a new decision.
#
# **THREE-STATES CAPS THE SUPPORT, NOT THE VOCABULARY.** §21 limits a call to at
# most three states; it does not limit which of the vocabulary a state may be
# drawn from. A call chooses up to three of the substantive members below and
# puts no mass on the rest.
#
# **MIXED_OR_UNCERTAIN IS NOT A SUPPORT MEMBER.** It is in the vocabulary
# because the declared-regime PROJECTION can take it, but no probability is ever
# placed on it: §21 makes uncertainty "a property of the distribution... where no
# state dominates". Putting mass on "I do not know" would state uncertainty twice
# — once in the shape of the distribution and once as a state competing with the
# others — and the two could then disagree.
#
# ─────────────────── R-VOC-1 (ratified Hussain, 2026-08-14) ───────────────────
#
# **REGIME STATES NAME BEHAVIOUR, NOT ASSET CLASS.** `CRYPTO_RISK_ON` and
# `CRYPTO_RISK_OFF` are RETIRED. They named an asset class, which the
# instrument record already holds at `InstrumentSpec.asset_class` — the
# no-two-copies defect R-OM-4 was ruled against.
#
# The sharper ground is what retaining them would have done to measurement:
# **one market condition would have had two possible labels with no rule for
# choosing between them**, so a cross-asset comparison would have measured
# label inconsistency rather than detector skill.
#
# Asset-class analysis is not lost — it is IMPROVED. Every call attaches to an
# instrument carrying its asset class, so results group by asset class after
# the fact against a single shared vocabulary, which is the only way the
# grouping means anything.
#
# ~~WHAT §21 DOES AND DOES NOT SAY — A RECORDED GAP, NOT A RESOLVED ONE.~~
# ~~§21 enumerates no regime states anywhere, and neither does any other
# section; the strings appear nowhere in the vault. So the sentence below about
# a new state being "a §51 amendment" names a route whose target section does
# not yet state the set.~~
#
# **CLOSED 2026-08-14 by R-VOC-3.** The gap above was real when written and is
# now filled: §21 carries the enumeration at line 35, immediately after the
# distribution clause it answers and immediately before the uncertainty closed
# set, and it carries the vocabulary's OBLIGATIONS and not merely its names —
# mass on the six only, MIXED_OR_UNCERTAIN as a derived projection that may not
# carry mass, the support cap as a cap on the SUPPORT and not the VOCABULARY,
# and R-VOC-1's retirement with its forward provision. The struck text is left
# standing because the amendment is only legible against the absence it closed.
#
# **`family_c.py:24` still cites "AMOS §22" for the vocabulary, and §22 is
# resource-allocation.** Byte-pinned; recorded as a defect in the reference
# port, not corrected here.
#
# **THIS MODULE IS A COPY, NOT THE AUTHORITY.** §21 is. R-OM-2's neutral home
# exists so that production and the scenario oracles read one runtime copy
# rather than production reading its vocabulary from the harness that judges
# it; it never made this file the source. A seventh substantive state is a §51
# amendment TO §21 — the route is now real and named, where before it gestured
# at a section that held nothing.

#: The architectural authority for everything in this section of the module.
#: Cited in refusals so a caller is told where the rule lives, not merely that
#: one exists.
ARCHITECTURAL_SOURCE = "ARCH-06 §21"

# ─────────────────── R-VOC-4 (ratified Hussain, 2026-08-14) ───────────────────
#
# **THE VOCABULARY IS DIVIDED, AND THE DIVISION BINDS ON WHAT AN ESTIMATOR MAY
# EMIT.** Two names describing SINGLE-ASSET behaviour are added;
# LOW_VOLATILITY_RANGE joins them, unchanged, because it was already a
# single-asset descriptive claim.
#
# The CROSS-ASSET names remain in the vocabulary and are simply unused by a
# single-asset estimator. They are not retired — R-VOC-1 retired names that
# were WRONG; these are RIGHT for a model that can see what they describe, and
# become emittable when one exists.
#
# Why the division is real rather than tidy: risk-on/risk-off is defined by
# capital rotating BETWEEN asset classes and is measured across many markets
# at once (a Federal Reserve working paper builds its RORO index from multiple
# asset classes; a production regime index tracks 32 markets). "Dislocation"
# in the literature denotes cross-market arbitrage-parity violations, not
# single-asset volatility. Apex's estimator reads ONE instrument's returns,
# realised volatility and drawdown, and **cannot see any of that**.
#
# **THE PAIR'S SYMMETRIC VOLATILITY TERM CARRIES A FINDING.** Volatility is
# not monotone in return: the fitted rising state is the SECOND-most volatile
# of three. A HIGH_VOLATILITY_* against LOW_VOLATILITY_* pairing would have
# asserted an ordering the data contradicts, so what separates the two names
# is DIRECTION — drawdown against advance — and the volatility term is shared.

#: States describable from ONE instrument's returns, realised volatility and
#: drawdown. What the current estimator may place mass on.
SINGLE_ASSET_STATES: frozenset[str] = frozenset({
    "LOW_VOLATILITY_RANGE",
    "VOLATILE_DRAWDOWN",
    "VOLATILE_ADVANCE",
})

#: States whose evidence is cross-market. Emittable only by a model that reads
#: cross-asset inputs; unused by the current estimator, and NOT retired.
CROSS_ASSET_STATES: frozenset[str] = frozenset({
    "RISK_ON_TREND",
    "RISK_OFF_TREND",
    "HIGH_VOLATILITY_DISLOCATION",
    "LIQUIDITY_STRESS",
    "COMMODITY_OR_INFLATION_SHOCK",
})

#: The eight states a distribution may place mass on. Was six until R-VOC-4,
#: and eight before R-VOC-1 removed two that named an asset class — the count
#: returning to eight is a coincidence, not a reversal.
SUPPORT_STATES: frozenset[str] = SINGLE_ASSET_STATES | CROSS_ASSET_STATES

#: The declared-regime projection where no state dominates. Derived, never a
#: support member — see above.
MIXED_OR_UNCERTAIN = "MIXED_OR_UNCERTAIN"

#: The full seven-member vocabulary. Was nine until R-VOC-1.
REGIME_STATES: frozenset[str] = SUPPORT_STATES | {MIXED_OR_UNCERTAIN}

#: §21: a call carries at most three states. A cap and not a target — two
#: states, or one, are ordinary.
MAX_SUPPORT_STATES = 3


@dataclass(frozen=True)
class RetiredState:
    """A state that WAS in the vocabulary and deliberately no longer is.

    Modelled on `scenarios/removal.py`'s `RemovalRecord`, and for the same
    reason: a thing leaving a closed set must carry its ground, its ruling and
    its date, or the set's history becomes a matter of recollection. Sharing
    that shape means a vocabulary retirement cannot be recorded with less
    rigour than a scenario removal.

    **This is the ruling written down, not a conformance mechanism.** Every
    proposal for reconciling the canonical set with the byte-pinned copy needs
    this record; none of them is chosen by its existence.
    """

    name: str
    ruling: str
    ruled_on: str
    ground: str
    forward_provision: str = ""
    #: Where the retirement is written into the architecture. Empty until
    #: R-VOC-3 (2026-08-14) gave §21 the vocabulary; before that there was no
    #: section to cite, which is the gap R-VOC-3 closed.
    architectural_source: str = ""


#: Retired members, each with the ruling that authorises its absence.
RETIRED_STATES: tuple[RetiredState, ...] = (
    RetiredState(
        name="CRYPTO_RISK_ON",
        ruling="R-VOC-1",
        ruled_on="2026-08-14",
        ground=("Named an asset class, not a market behaviour. The asset class "
                "is already held on InstrumentSpec.asset_class (R-OM-4's "
                "no-two-copies defect), and retaining it would give one market "
                "condition two possible labels with no rule for choosing "
                "between them — so cross-asset comparison would measure label "
                "inconsistency rather than detector skill."),
        forward_provision=(
            "A crypto-specific state may be added later under §21 (amendment "
            "plus evidence of persistence) IF crypto exhibits behaviour "
            "nothing else does — but it must be named for the BEHAVIOUR "
            "(funding-rate stress, weekend liquidity collapse), never the "
            "asset class, so it stays emittable for anything else exhibiting "
            "the same condition."),
        architectural_source="ARCH-06 §21, regime state vocabulary clause",
    ),
    RetiredState(
        name="CRYPTO_RISK_OFF",
        ruling="R-VOC-1",
        ruled_on="2026-08-14",
        ground=("The same defect inverted. Asset class may CONDITION "
                "decisions; it does not NAME states."),
        forward_provision=(
            "As CRYPTO_RISK_ON: behaviour-named, never asset-class-named."),
        architectural_source="ARCH-06 §21, regime state vocabulary clause",
    ),
)

#: Just the names, for set arithmetic against the pinned copy.
RETIRED_STATE_NAMES: frozenset[str] = frozenset(r.name for r in RETIRED_STATES)


@dataclass(frozen=True)
class AddedState:
    """A state admitted to the vocabulary AFTER the pinned copy was frozen.

    The symmetric half of `RetiredState`, and it carries a heavier burden
    because §21 imposes one: a new substantive state is a §51 amendment WITH
    EVIDENCE OF PERSISTENCE, so `amendment` and `evidence_of_persistence` are
    required rather than optional. A state admitted without either is a
    vocabulary widened by writing a string, which is the act §21's clause
    exists to prevent.

    Empty today. It exists so that the conformance check can distinguish a
    RULED addition from an unruled one — without it, every addition would look
    identical to a defect and the first lawful amendment would have to soften
    the check to land.
    """

    name: str
    ruling: str
    ruled_on: str
    amendment: str                  # the §51 amendment that admitted it
    evidence_of_persistence: str    # §21 requires it; a claim is not evidence
    ground: str


#: Admitted since the pinned copy was frozen. **No longer empty as of
#: R-VOC-4**, which is the first exercise of this half of the partition — and
#: the reason `AddedState` was built before there was anything to put in it.
#:
#: The partition is now `PINNED == (REGIME_STATES | RETIRED) - ADDED`.
ADDED_STATES: tuple[AddedState, ...] = (
    AddedState(
        name="VOLATILE_DRAWDOWN",
        ruling="R-VOC-4",
        ruled_on="2026-08-14",
        amendment=("ARCH-06 §21, regime state vocabulary clause, amended "
                   "2026-08-14 under §51 to divide the vocabulary into "
                   "single-asset and cross-asset names."),
        evidence_of_persistence=(
            "The fitted state it names holds a 0.9665 transition diagonal — "
            "an expected duration of 29.9 bars, the LONGEST of the three — "
            "against R-EST-10's ratified 0.80 floor. It is also the "
            "best-occupied of the three at 0.329 smoothed mass."),
        ground=("Elevated realised volatility while the price sits well below "
                "its recent peak. Describable from returns, realised "
                "volatility and drawdown alone; asserts nothing about "
                "cross-asset rotation or cross-market mispricing."),
    ),
    AddedState(
        name="VOLATILE_ADVANCE",
        ruling="R-VOC-4",
        ruled_on="2026-08-14",
        amendment=("ARCH-06 §21, regime state vocabulary clause, amended "
                   "2026-08-14 under §51."),
        evidence_of_persistence=(
            "0.9567 transition diagonal — 23.1 bars expected duration — "
            "against the 0.80 floor, at 0.363 smoothed mass."),
        ground=("Elevated realised volatility while the price rises and sits "
                "near its recent peak. **The volatility term is shared with "
                "VOLATILE_DRAWDOWN deliberately**: the fitted rising state is "
                "the second-most volatile, so naming it for LOW volatility "
                "would be false and naming its counterpart for HIGH "
                "volatility would assert an ordering the data contradicts."),
    ),
)

ADDED_STATE_NAMES: frozenset[str] = frozenset(a.name for a in ADDED_STATES)


class RegimeStateUnknown(ValueError):
    """A state outside the vocabulary was offered."""


def require_support_state(state: str) -> str:
    """Return `state` if a distribution may place mass on it, else raise.

    Three refusals, each naming its own reason rather than collapsing into one
    "not in the set":

    * MIXED_OR_UNCERTAIN — a projection of the distribution's shape, not
      something the distribution can contain.
    * A RETIRED state — names the ruling that retired it and what to do
      instead, because "CRYPTO_RISK_ON is not a state" is true but useless to
      a caller who has one in hand.
    * Anything else — outside the vocabulary entirely.
    """
    if state == MIXED_OR_UNCERTAIN:
        raise RegimeStateUnknown(
            f"{MIXED_OR_UNCERTAIN!r} is a projection of a distribution in which "
            "no state dominates, not a state a distribution may place mass on. "
            "Leave the mass on the substantive states and let the flag derive."
        )
    retired = {r.name: r for r in RETIRED_STATES}.get(state)
    if retired is not None:
        raise RegimeStateUnknown(
            f"{state!r} was RETIRED from the vocabulary by {retired.ruling} "
            f"({retired.ruled_on}). {retired.ground} Put the mass on the "
            f"behavioural state the condition actually is — one of "
            f"{sorted(SUPPORT_STATES)} — and let the instrument's "
            "`asset_class` carry the asset class, which is where it already "
            f"lives. {retired.forward_provision}"
        )
    if state not in SUPPORT_STATES:
        raise RegimeStateUnknown(
            f"{state!r} is not one of the {len(SUPPORT_STATES)} states the "
            f"vocabulary permits "
            f"mass on: {sorted(SUPPORT_STATES)}. The vocabulary is closed and "
            f"{ARCHITECTURAL_SOURCE} holds it; a seventh substantive state is "
            "a §51 amendment to that section with evidence of persistence, "
            "and it lands there before it lands here."
        )
    return state
