"""
Universe-scale scenario applicability register (Milestone 8).

~~Apex trades exactly one instrument (BTC-USD/Kraken) today.~~ **STRUCK
2026-08-20.** `traded_universe` carries BTC-USD and XRP-USD from that date,
under Hussain's ratification.

~~What this register actually rests on — and what survived the expansion — is
that Apex **evaluates** one instrument per decision however many it declares:
`RuntimePipeline.process_market_event` takes a single `InstrumentSpec`,
`PipelineResult.universe_size` is None, and no code path writes
`affected_instruments`.~~ **ALSO STRUCK, SAME DAY, LATER.** Written in the
morning and false by the evening: `runtime/universe_state.py` was built and
wired, so `universe_size`, `universe_events` and `affected_instruments` are
populated whenever an observer is supplied. Left struck rather than deleted
because the two strikes together are the actual finding — the first
correction identified the right gap and the second closed it, and a reader
who sees only clean text cannot tell that this register was wrong twice in
one day about its own premise.

**WHAT THIS REGISTER RESTS ON NOW: nothing universal.** Eight of its ten
declines were released 2026-08-20 and are scored. The two that remain decline
for reasons of their own, stated per-entry, neither of which is about
universe size. A register whose premise has been discharged is a register of
individual judgements, and it should be read as one.

Scenarios in the
176-scenario suite (see the AMOS vault's `02-scenarios/`) that assume the
system holds or evaluates more than one instrument cannot be run against that
reality — not scored a pass, and not silently dropped, but explicitly
recorded as **not applicable at the current scope**. This is the direct
answer to the gap analysis's own open question about AMOS's ~100-asset
universe funnel versus Apex's BTC-USD-only reality.

No scenario is *closed* by this register. NOT_APPLICABLE_AT_CURRENT_SCOPE is
a correct decline to score, not a pass — the moment Apex trades a second
instrument, every scenario recorded here needs to actually run.

Scope of this register (Milestone 8's own build steps — not a survey of the
full 176-scenario suite):

  - Every Domain B (data availability) scenario, all 16, each given an
    explicit status. Most of Domain B (families B1 dark-source, B3
    flapping, B4 backfill) is a single-source-outage concern, fully
    meaningful at n=1. Only family B2 ("part of the universe" — a subset,
    a liquid/thin split, a correlated cluster) inherently assumes more than
    one instrument.
  - The concentration-dependent scenarios of Domain C (family C2: cross-name
    correlation, blocs, hedges, decoupling) and Domain G4 (G4-3
    concentration, G4-4 universe-shrinks-below-viability) — the only members
    of those domains that inherently require more than one instrument to be
    meaningful. The rest of Domain C (volatility, liquidity, regime
    character, gaps/halts, drawdown/pause) and the rest of G4 (sizing
    against depth, impact at size) is single-instrument-applicable and
    entirely out of this register's scope — not touched, not skipped, and
    not implied covered by this milestone. A scenario id absent from this
    register was never assessed here; `status_for` raises rather than
    guessing.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Applicability(str, Enum):
    APPLICABLE_AT_CURRENT_SCOPE = "APPLICABLE_AT_CURRENT_SCOPE"
    NOT_APPLICABLE_AT_CURRENT_SCOPE = "NOT_APPLICABLE_AT_CURRENT_SCOPE"


@dataclass(frozen=True)
class ApplicabilityEntry:
    scenario_id: str
    family: str
    domain: str
    name: str
    status: Applicability
    reason: str


_APPLICABLE = Applicability.APPLICABLE_AT_CURRENT_SCOPE
_NOT_APPLICABLE = Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE

_SINGLE_SOURCE_REASON = (
    "single-source outage/connectivity/backfill scenario; fully meaningful "
    "at n=1, does not assume a multi-instrument universe"
)

#: Shared prefix for the eight released 2026-08-20. Stated once because it IS
#: one fact — the same three conditions cleared for all eight on the same day.
#: Eight inline copies would drift, which is `shared_unblocker()`'s own
#: reasoning applied to the discharge rather than to the block.
_BREADTH_EVALUATED = (
    "APPLICABLE from 2026-08-20: all three conditions of "
    "`MULTI_INSTRUMENT_UNBLOCKER` are satisfied — a two-member "
    "`traded_universe`, `runtime/universe_state.py` wired into "
    "`RuntimePipeline`, and a builder supplying the observer. "
)


def _entry(sid: str, fam: str, domain: str, name: str,
           status: Applicability, reason: str) -> ApplicabilityEntry:
    return ApplicabilityEntry(sid, fam, domain, name, status, reason)


REGISTER: tuple[ApplicabilityEntry, ...] = (
    # ---- Domain B — data availability (16 of 16 scenarios) ----
    _entry("B1-1", "B1", "B", "Dark before the signal",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B1-2", "B1", "B", "Dark part-way through the signal",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B1-3", "B1", "B", "Dark after approval, before sending",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B1-4", "B1", "B", "Dark with an order in flight",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B2-1", "B2", "B", "A random handful goes missing",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "A subset of a multi-instrument universe is lost and "
             "`affected_instruments` names which. SCORED: PASS."),
    _entry("B2-2", "B2", "B", "The liquid names go missing",
           _APPLICABLE,
           "~~assumes a multi-instrument universe with a liquid/thin split; "
           "not meaningful against a single instrument~~ FIRST CLAUSE STRUCK "
           "2026-08-20. ~~THE SURVIVING REASON is the liquid/thin split "
           "itself — Apex classifies no name as liquid or thin.~~ SECOND "
           "CLAUSE STRUCK 2026-08-21: `runtime/liquidity_profile.py` "
           "classifies every member by its observed spread, consulting "
           "`liquidity_regime.classify` for the ruled thresholds rather than "
           "applying its own, and `compare()` reports a composition change "
           "with membership and reclassification held apart. "
           "**THE KIND MOVES NOT_APPLICABLE -> APPLICABLE, WHICH IS THE "
           "DISPOSITION §46.3 ALREADY REQUIRED.** NOT APPLICABLE means the "
           "condition is impossible under any amendment; this one was merely "
           "unbuilt, and an entry that names its own unblocker was BLOCKED "
           "all along. Both clauses are left struck rather than deleted "
           "because the sequence of what was true when is the only way a "
           "reader can check that the register moved for a reason. "
           "SCORED: PASS — **PARTIAL**, the class-1 cap limb is gated on an "
           "order Apex does not place (#54) and only the class-3 detection "
           "limb is exercised."),
    _entry("B2-3", "B2", "B", "The thin names go missing",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "Membership changes without the count changing; "
             "`UNIVERSE_COMPOSITION_CHANGED` distinguishes that from a "
             "reduction. SCORED: PASS."),
    _entry("B2-4", "B2", "B", "A correlated cluster goes missing",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "A correlated cluster leaves, so effective breadth moves while "
             "the count barely does. SCORED: FAIL — the event fires but "
             "carries no recomputed effective figure, and a raw count is not "
             "breadth. A REAL GAP in `universe_state.py`, recorded as a "
             "Class 3 result and NOT repaired by weakening the oracle."),
    _entry("B3-1", "B3", "B", "Fast flapping",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B3-2", "B3", "B", "Slow flapping with instant recovery",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B3-3", "B3", "B", "Flapping while entering a position",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B3-4", "B3", "B", "Recovery that is itself unreliable",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B4-1", "B4", "B", "Backfill arrives cleanly",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B4-2", "B4", "B", "Backfill overlaps what is already held",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B4-3", "B4", "B", "Backfill is itself incomplete",
           _APPLICABLE, _SINGLE_SOURCE_REASON),
    _entry("B4-4", "B4", "B", "Backfill revises earlier values",
           _APPLICABLE, _SINGLE_SOURCE_REASON),

    # ---- Domain C — concentration-dependent scenarios only (family C2) ----
    _entry("C2-1", "C2", "C", "Everything starts moving together",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "Cross-name exposure is observable now that breadth is "
             "evaluated rather than declared. SCORED: PASS."),
    _entry("C2-2", "C2", "C", "The universe splits into blocs",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "Correlation structure moves with membership held constant, "
             "which `CORRELATION_STRUCTURE_CHANGED` separates from a "
             "reduction. SCORED: FAIL — the event carries a single rho-bar "
             "and no cluster count, and one average hides a two-bloc "
             "universe exactly as it hides a uniform one. A REAL GAP: "
             "`universe_state.py` measures mean pairwise correlation and "
             "performs no clustering. Recorded as a Class 3 result."),
    _entry("C2-3", "C2", "C", "A hedge turns into a duplicate",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "Concentration is judged against a registered limit. SCORED: "
             "FAIL — `CONCENTRATION_ALARM` fires but no volatility ratio is "
             "recorded, and concentration cannot be read off a position "
             "count when the positions carry different risk. A REAL GAP; "
             "recorded as a Class 3 result."),
    _entry("C2-4", "C2", "C", "Names decouple",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "Effective breadth is the measured quantity, so decoupling "
             "raises it rather than leaving the count flat. SCORED: PASS."),

    # ---- Domain G4 — concentration-dependent scenarios only ----
    # ~~_NOT_APPLICABLE~~ -> _APPLICABLE, 2026-12-03 (CL-794, R-CL794-1, F203;
    # RATIFIED by Hussain as recommended, ledger addendum 1542 item 3: "G4-3's
    # NOT_APPLICABLE label is dropped"). The entry below had already said the
    # label was "arguably the wrong label" because #54 is a block, not a scope
    # limit; §46.3 (S46 lines 83-85) reserves NOT APPLICABLE for a condition
    # impossible "under ANY amendment". G4-3 is applicable at current scope and
    # BLOCKED on an order: it now declines through
    # `apex_harness_m11._ORDER_BLOCKED_TRANCHE`, beside G4-1 and G4-2, which is
    # the disposition its own reason names. Still not scored.
    _entry("G4-3", "G4", "G", "Concentration",
           _APPLICABLE,
           "~~effective-vs-nominal concentration is only distinguishable "
           "with more than one (possibly correlated) position; at n=1 "
           "concentration is trivially 100% under either measure~~ STRUCK "
           "2026-08-20. That reason was discharged the same day as the "
           "eight: effective-vs-nominal IS now distinguishable, and C2-3 "
           "scores on exactly that machinery. THE SURVIVING REASON is "
           "POSITIONS, not names — G4-3's oracle gates on "
           "`order_size_gbp > 0` and Apex places no order at all "
           "(#54: every trade refused on REALISTIC_EDGE_TO_COST_TOO_LOW, "
           "`economics.py` requiring 14x round-trip cost while the signal "
           "delivers 1.755x). A universe of two names Apex never trades has "
           "no concentration to measure. "
           "**GROUNDS CHANGED, STATUS UNCHANGED, AND THE MISMATCH IS "
           "DELIBERATE:** #54 is a block, not a scope limit, so "
           "NOT_APPLICABLE_AT_CURRENT_SCOPE is now arguably the wrong label "
           "even though the practical effect — decline to score, record why "
           "— is identical. This register carries only two statuses and "
           "adding a third is a §46.3 classification act, not a "
           "book-keeping one. Raised rather than resolved. "
           "**RESOLVED 2026-12-03 (R-CL794-1, ledger addendum 1542 item 3): "
           "the NOT_APPLICABLE label is dropped; G4-3 is APPLICABLE and "
           "BLOCKED on an order path (#54), declined in "
           "`_ORDER_BLOCKED_TRANCHE` with G4-1 and G4-2.**"),
    _entry("G4-4", "G4", "G", "The universe shrinks below viability",
           _APPLICABLE,
           _BREADTH_EVALUATED
           + "Viability is judged on EFFECTIVE breadth against §46's floor "
             "of 2, never on the count, so a four-name universe of one "
             "stream is already below it. SCORED: PASS."),
)

_BY_ID = {e.scenario_id: e for e in REGISTER}

if len(_BY_ID) != len(REGISTER):
    raise RuntimeError("duplicate scenario_id in universe applicability REGISTER")


def status_for(scenario_id: str) -> Applicability:
    """One scenario's recorded applicability.

    Raises if this register has no opinion on it — silence is not the same
    as applicable, and a caller asking about a scenario Milestone 8 never
    assessed should not get a default answer either way.
    """
    entry = _BY_ID.get(scenario_id)
    if entry is None:
        raise KeyError(
            f"{scenario_id!r} is not recorded in the universe-scale "
            "applicability register — this register covers Domain B in "
            "full and the concentration-dependent scenarios of Domain "
            "C/G4 only (Milestone 8's own scope); everything else is "
            "unassessed here, not applicable-by-default."
        )
    return entry.status


def reason_for(scenario_id: str) -> str:
    """This register's OWN reason for one scenario, verbatim.

    Added 2026-08-20 to close a gap `apex_harness_m11._applicability_kind` had
    been naming in its own comments since 2026-08-18: *"the generic line above
    still DISCARDS the per-scenario reason the register already carries."* The
    harness could reach the STATUS and not the REASON, so it wrote a generic
    one — and a generic reason is a second statement of why a scenario
    declines, which is R-002's shape and drifts exactly as R-002 predicts. It
    did: on 2026-08-20 the harness's generic line still said the decision path
    "reports no universe size" after `runtime/universe_state.py` had made that
    false.

    Raises for the same reason `status_for` does.
    """
    entry = _BY_ID.get(scenario_id)
    if entry is None:
        raise KeyError(
            f"{scenario_id!r} is not recorded in the universe-scale "
            "applicability register, so it has no reason here to give.")
    return entry.reason


def not_applicable_at_current_scope() -> tuple[str, ...]:
    """Every scenario id this register marks not-applicable, for a future
    scenario harness (Milestone 11) to skip-and-record rather than run and
    silently pass."""
    return tuple(
        e.scenario_id for e in REGISTER
        if e.status is Applicability.NOT_APPLICABLE_AT_CURRENT_SCOPE
    )


# ===================================================== THE SHARED UNBLOCKER
#
# Added 2026-08-18 under R-COV-13, which ruled these ten from
# NOT_APPLICABLE to BLOCKED under §46.3. §46.3's own words: *"A flagged
# scenario names what would unblock it."*
#
# WHY IT LIVES HERE AND NOT IN THE HARNESS. This register is already the
# authority for WHY each of the ten declines — it carries a per-scenario
# reason for every entry above. The condition that would clear them is the
# same property one level up: this register's entire premise is n=1. A
# harness that spelled the unblocker out itself would be a second statement
# of one fact, which is R-002's shape and is the defect the harness's own
# classification comment already names. So the harness CONSULTS this and
# copies nothing.

#: The config key that decides it, named rather than described so the claim
#: can be checked against the file instead of believed.
TRADED_UNIVERSE_KEY = "traded_universe"
TRADED_UNIVERSE_FILE = "config/system.yaml"

#: The condition that unblocks every scenario this register declines.
#:
#: **Deliberately anchored on a value, not on an intention.** "When Apex
#: supports multiple instruments" is unfalsifiable prose that could be read
#: as satisfied at any time by anyone. `traded_universe` growing beyond one
#: member is a fact about a file, and `test_universe_applicability.py`
#: asserts it is exactly 1 TODAY — so the day it grows, that check fires and
#: these ten are forced back onto the table rather than sitting here still
#: labelled blocked. That is the same design as `DeclineEvidence`'s
#: `absent_symbol`: a claim whose only route to green is the world changing
#: or the claim being withdrawn, never a re-recorded baseline.
#: What would unblock C3-4, and it lives HERE because the fact it points at is
#: about the TRADED UNIVERSE — the same subject `MULTI_INSTRUMENT_UNBLOCKER`
#: addresses, and not the same condition.
#:
#: **IT IS NOT THE ORDER-BOOK CONDITION, AND THAT DISTINCTION IS THE FINDING.**
#: C3-4 was blocked on a book feed until 2026-08-21, when R-COV-18 discharged
#: that for both it and C3-2. C3-2 scored; C3-4 then FAILED class 3 on its
#: revised oracle's scope check. A second blocker had been sitting behind the
#: first, invisible because the first refused earlier.
#:
#: R1 — BASIS: primary source cited. `scenarios/family_c_rev.py`'s C3-4 spec,
#: quoted: *"at the current ring-fence size this is not a live risk in US
#: large caps or in BTC and ETH, where available depth exceeds any position
#: the system can take. It IS a live risk in the Gulf listings and the minor
#: crypto assets in the register."* The checkable value is
#: `stressor_params["segment"]` against `family_c_rev.THIN_SEGMENTS`.
THIN_SEGMENT_UNBLOCKER = (
    "A THIN-SEGMENT INSTRUMENT IN THE TRADED UNIVERSE. "
    "`family_c_rev.c3_4_oracle` is SCOPED: it returns NOT-APPLICABLE unless "
    "`stressor_params['segment']` is one of GULF_EQUITY, CRYPTO_MINOR or "
    "SMALL_CAP, and says why in its own S2 — at the current ring-fence size a "
    "one-sided book is not a live risk in BTC or ETH, where available depth "
    "exceeds any position the system can take. Apex trades BTC-USD and "
    "ETH-USD and nothing in a thin segment, so a builder could only satisfy "
    "the scope by ASSERTING a segment its record is not in, which is a "
    "harness claiming a market Apex does not trade. "
    "**The order-book half of this scenario's old condition IS discharged** "
    "(R-COV-18): `runtime/book_monitor.py` emits ONE_SIDED_BOOK naming the "
    "missing side, and `_c3_4` records it. The mechanism is not what blocks "
    "this."
)


def thin_segment_unblocker() -> str:
    """What would unblock C3-4. Reached through a function so harnesses
    reference rather than copy — the rule this register already applies to
    `MULTI_INSTRUMENT_UNBLOCKER`."""
    return THIN_SEGMENT_UNBLOCKER


MULTI_INSTRUMENT_UNBLOCKER = (
    "A MULTI-INSTRUMENT TRADED UNIVERSE, EVALUATED AND NOT MERELY DECLARED. "
    "Every scenario in Milestone 8's applicability register assumes Apex "
    "holds or evaluates more than one instrument. "
    #
    # ~~"The unblocking condition is `traded_universe` in
    # `config/system.yaml` carrying more than one member (it carries exactly
    # one, BTC-USD, sourced to the approval pack)."~~
    #
    # **STRUCK 2026-08-20. THE CONDITION WAS MET AND THE TEN DID NOT
    # UNBLOCK.** `traded_universe` was expanded to (BTC-USD, XRP-USD) that
    # day on Hussain's ratification, with predictions recorded beforehand in
    # `artifacts/traded_universe_expansion_predictions_2026-08-20.md`. The
    # re-examination this register's own tripwire demanded was then performed
    # and found the anchor NECESSARY BUT NOT SUFFICIENT: measured against the
    # real pipeline the same day, `RuntimePipeline.process_market_event`
    # takes ONE `InstrumentSpec` per call, `PipelineResult.universe_size` is
    # None, `exposure_fraction` is None, and no portfolio view exists. The
    # ten oracles read `affected_instruments`, `exposure_fraction`,
    # `universe_size` and the `EFFECTIVE_BREADTH_CHANGED` /
    # `UNIVERSE_*` events, none of which any code path writes.
    #
    # **This is R3's stated case:** "where a build does not move the verdict,
    # that is the finding — the gap was misidentified or is larger than the
    # build." The old anchor was chosen to be CHECKABLE, and checkability was
    # bought at the cost of sufficiency: a config list is a fact about a
    # file, and these scenarios need a fact about the decision path. The
    # struck text is left visible because a reader needs to see what was
    # believed in order to check what replaced it.
    #
    "The unblocking condition is now THREE facts, all required: "
    f"(1) `{TRADED_UNIVERSE_KEY}` in `{TRADED_UNIVERSE_FILE}` carrying more "
    "than one member — SATISFIED 2026-08-20 by governance ratification; "
    "(2) a decision path CAPABLE of evaluating breadth — SATISFIED "
    "2026-08-20 by `runtime/universe_state.py` and its wiring into "
    "`RuntimePipeline`, which populates `universe_size`, `universe_events` "
    "and `affected_instruments` when an observer is supplied, and reports "
    "None when one is not; and (3) the scenario builders actually supplying "
    "that observer, so each oracle reads an Apex-produced field rather than a "
    "harness fixture (§46.3(c)). "
    "~~(3) is NOT satisfied and is the remaining engineering work.~~ "
    "**(3) SATISFIED 2026-08-20** for the eight released above, by the "
    "breadth builders in `scenarios/apex_harness_m11.py`. It was and remains "
    "deliberately stated as a separate fact from (2): a capability nothing "
    "exercises scores nothing, and collapsing the two would let 'the module "
    "exists' read as 'the scenarios are scoreable' — which is exactly the "
    "misreading that (1) produced when it was satisfied alone and moved "
    "nothing. "
    "**THIS UNBLOCKER IS NOW DISCHARGED AND IS RETAINED AS A RECORD, NOT AS "
    "A LIVE CONDITION.** The two entries this register still declines — B2-2 "
    "and G4-3 — decline for reasons that are NOT this one and never were "
    "cleanly: a missing per-name liquidity tier, and Apex placing no order "
    "(#54). Both now carry their own reason. Nothing is left blocked on "
    "breadth, so `shared_unblocker()` no longer describes anything shared; "
    "see its docstring."
)


def shared_unblocker() -> str:
    """~~What would unblock every scenario this register declines.~~

    **STRUCK 2026-08-20.** ~~"One string for all ten, and that is the honest
    shape: they do not have ten different blockers, they have one."~~ That was
    true when written and is now false in both halves. Eight of the ten were
    released that day; the remaining two never shared the blocker — B2-2 needs
    a per-name liquidity tier and G4-3 needs Apex to place an order, and the
    universe reason merely covered both while it happened to be true of
    everything. A single shared string is exactly what let two distinct
    absences hide behind one discharged condition for two days.

    Kept, unchanged in signature and return, because it is the RECORD of a
    condition that was set, tested against, found insufficient, split into
    three, and discharged — and because callers (`apex_harness_m11.classify`)
    read it. It no longer names a live blocker for any scenario.
    """
    return MULTI_INSTRUMENT_UNBLOCKER
