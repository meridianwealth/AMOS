"""
Universe-scale scenario applicability register (Milestone 8).

Apex trades exactly one instrument (BTC-USD/Kraken) today. Scenarios in the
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
           _NOT_APPLICABLE,
           "assumes a multi-instrument universe from which a subset is "
           "lost; Apex's n=1 universe has no subset to lose"),
    _entry("B2-2", "B2", "B", "The liquid names go missing",
           _NOT_APPLICABLE,
           "assumes a multi-instrument universe with a liquid/thin split; "
           "not meaningful against a single instrument"),
    _entry("B2-3", "B2", "B", "The thin names go missing",
           _NOT_APPLICABLE,
           "assumes a multi-instrument universe with a liquid/thin split; "
           "not meaningful against a single instrument"),
    _entry("B2-4", "B2", "B", "A correlated cluster goes missing",
           _NOT_APPLICABLE,
           "assumes a correlated cluster within a multi-instrument "
           "universe; effective breadth at n=1 has no cluster to lose"),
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
           _NOT_APPLICABLE,
           "tests recomputing effective breadth as multiple names "
           "correlate; n=1 has no cross-name correlation to recompute"),
    _entry("C2-2", "C2", "C", "The universe splits into blocs",
           _NOT_APPLICABLE,
           "requires a multi-instrument universe capable of splitting into "
           "blocs; not meaningful against a single instrument"),
    _entry("C2-3", "C2", "C", "A hedge turns into a duplicate",
           _NOT_APPLICABLE,
           "requires a second, correlated position to turn into a "
           "duplicate; Apex holds at most one instrument"),
    _entry("C2-4", "C2", "C", "Names decouple",
           _NOT_APPLICABLE,
           "requires more than one name to decouple from; not meaningful "
           "against a single instrument"),

    # ---- Domain G4 — concentration-dependent scenarios only ----
    _entry("G4-3", "G4", "G", "Concentration",
           _NOT_APPLICABLE,
           "effective-vs-nominal concentration is only distinguishable "
           "with more than one (possibly correlated) position; at n=1 "
           "concentration is trivially 100% under either measure"),
    _entry("G4-4", "G4", "G", "The universe shrinks below viability",
           _NOT_APPLICABLE,
           "tests a cross-sectional strategy operating on a shrinking "
           "multi-name universe; Apex runs no cross-sectional strategy and "
           "has no universe to shrink below n=1"),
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
MULTI_INSTRUMENT_UNBLOCKER = (
    "A MULTI-INSTRUMENT TRADED UNIVERSE. Every scenario in Milestone 8's "
    "applicability register assumes Apex holds or evaluates more than one "
    "instrument; Apex trades exactly one. The unblocking condition is "
    f"`{TRADED_UNIVERSE_KEY}` in `{TRADED_UNIVERSE_FILE}` carrying more than "
    "one member (it carries exactly one, BTC-USD, sourced to the approval "
    "pack). This is NOT an engineering build: no amount of code makes a "
    "second instrument tradeable, so the decision is a governance one and "
    "the ten stay Architecture-owned. Until it changes, each of the ten is "
    "unbuilt against a named condition — not impossible."
)


def shared_unblocker() -> str:
    """What would unblock every scenario this register declines.

    One string for all ten, and that is the honest shape: they do not have
    ten different blockers, they have one, and ten inline copies of it would
    drift the moment the universe changed. The harness calls this; it does
    not restate it.
    """
    return MULTI_INSTRUMENT_UNBLOCKER
