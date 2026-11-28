"""R-VOC-2 — the vocabulary conformance check: an exact partition.

    set(PINNED) == set(REGIME_STATES) | RETIRED_STATE_NAMES

`scenarios/family_c.py` is a byte-pinned verbatim port of the Meridian
reference. This file READS it — read-only, no edit, no re-pin — and asserts it
equals the canonical live vocabulary plus everything recorded as retired from
it, minus everything recorded as added since it was frozen.

WHY EQUALITY AND NOT CONTAINMENT
---------------------------------
Containment (`canonical ⊆ pinned`) was the obvious shape and it is UNSOUND: it
is satisfied by ANY deletion, so silently dropping `LIQUIDITY_STRESS` would
stay green. It is also directionally wrong for additions — §21's forward
provision anticipates a future behaviour-named state, which would break
containment and redden the suite even though it is the ruled route.

Equality against the register keeps the tripwire loud in both directions. The
check is never softened; the REGISTER absorbs a ruled change, and the register
carries an evidence burden borrowed from `scenarios/removal.py`'s
`RemovalRecord` — ruling, date, ground, and for an addition the §51 amendment
and its evidence of persistence.

THE REGISTER LIVES IN THE CONTRACT AND THIS FILE READS IT, NEVER THE REVERSE
----------------------------------------------------------------------------
`RETIRED_STATES` and `ADDED_STATES` are defined in `contracts/regime.py`
alongside the vocabulary they qualify. If they lived here, the test would BE
the record and the record and the contract would be two places holding one
fact — R-002's shape arriving inside the check that exists to prevent it.

WHAT THE PINNED COPY IS, AND THE COST OF THIS SHAPE, STATED
------------------------------------------------------------
The pinned copy is a HISTORICAL BASELINE, not a live mirror: it is frozen at
the Meridian port and can never track a ruling. So this check asserts
"canonical plus its recorded history equals the frozen snapshot", and as the
register grows it verifies BOOKKEEPING more and MEMBERSHIP less.

That is why it is not the only check. `test_regime_contract.py`'s
`test_the_vocabulary_is_the_six_behavioural_states_plus_the_projection`
asserts membership literally against §21, independent of the pinned copy. The
two together cover what either alone would miss, and neither is redundant.
"""

from __future__ import annotations

import pytest

from adaptive_apex.contracts.regime import (
    ADDED_STATE_NAMES,
    ADDED_STATES,
    REGIME_STATES,
    RETIRED_STATE_NAMES,
    RETIRED_STATES,
    AddedState,
    RetiredState,
)


def _pinned() -> set:
    """The byte-pinned copy. Read; never written, never re-pinned."""
    from adaptive_apex.scenarios.family_c import REGIMES

    return set(REGIMES)


def partition(live, retired, added=frozenset()) -> set:
    """What the pinned copy must equal. **THE CHECK'S ONE IMPLEMENTATION.**

    Every property test below drives THIS function with substituted registers,
    so a defect in the arithmetic fails the live conformance assertion too — a
    separate mock would let the properties pass against a rule the real check
    does not use.

    With `added` empty it reduces to R-VOC-2's ratified form,
    `PINNED == REGIME_STATES | RETIRED_STATE_NAMES`, which is asserted below.
    """
    return (set(live) | set(retired)) - set(added)


# ═══════════════════════════════════ the live check


def test_the_pinned_copy_equals_the_canonical_set_plus_its_recorded_history():
    """THE CONFORMANCE CHECK. Fails naming both sides and the register."""
    expected = partition(REGIME_STATES, RETIRED_STATE_NAMES, ADDED_STATE_NAMES)
    pinned = _pinned()

    assert pinned == expected, (
        "the regime vocabulary and the byte-pinned copy in family_c.py have "
        f"diverged with nothing on the record to explain it.\n"
        f"  pinned only:    {sorted(pinned - expected)}\n"
        f"  unaccounted:    {sorted(expected - pinned)}\n"
        f"  live vocabulary:{sorted(REGIME_STATES)}\n"
        f"  retired:        {sorted(RETIRED_STATE_NAMES)}\n"
        f"  added:          {sorted(ADDED_STATE_NAMES)}\n"
        "Neither side is automatically right, and the pinned copy is never "
        "edited: ARCH-06 §21 is the authority, a change to the vocabulary is a "
        "§51 amendment there first, and it reaches this check as a "
        "RetiredState or AddedState record carrying its ruling — not as a "
        "loosened assertion."
    )


def test_the_added_register_is_now_exercised_and_the_partition_still_holds():
    """**THE FIRST EXERCISE OF THIS HALF OF THE PARTITION.**

    R-VOC-2 ratified `PINNED == REGIME_STATES | RETIRED_STATE_NAMES` at a
    moment when nothing had been added, and the implementation generalised it
    to `(LIVE | RETIRED) - ADDED` so a lawful addition would not have to
    soften the check to land. R-VOC-4 is that addition, and it lands without
    the check being touched — which is the mechanism working as designed
    rather than being worked around.
    """
    assert {a.name for a in ADDED_STATES} == {"VOLATILE_DRAWDOWN",
                                              "VOLATILE_ADVANCE"}
    assert partition(REGIME_STATES, RETIRED_STATE_NAMES,
                     ADDED_STATE_NAMES) == _pinned()
    # And WITHOUT subtracting the additions it would NOT hold — so the added
    # register is genuinely load-bearing now, not decorative.
    assert (set(REGIME_STATES) | set(RETIRED_STATE_NAMES)) != _pinned()


def test_every_added_state_carries_its_amendment_and_evidence():
    """§21 requires a §51 amendment WITH EVIDENCE OF PERSISTENCE. Both are
    mandatory on `AddedState`, and both are checked to be substantive rather
    than merely present."""
    for added in ADDED_STATES:
        assert added.ruling == "R-VOC-4"
        assert "§21" in added.amendment and "§51" in added.amendment
        assert "diagonal" in added.evidence_of_persistence
        assert "0.80" in added.evidence_of_persistence or \
               "floor" in added.evidence_of_persistence


# ═══════════════════════════════════ the four properties


def test_an_unruled_deletion_fails():
    """PROPERTY 1. Dropping a live state without recording it shrinks the
    union below the pinned copy, and the check fails.

    This is the case containment could not catch, and it is the reason
    containment was rejected.
    """
    mutilated = set(REGIME_STATES) - {"LIQUIDITY_STRESS"}

    assert partition(mutilated, RETIRED_STATE_NAMES,
                     ADDED_STATE_NAMES) != _pinned()

    # And green is available only by RECORDING it — the check is not softened,
    # the register absorbs it, and the register has an evidence burden.
    recorded = RETIRED_STATE_NAMES | {"LIQUIDITY_STRESS"}
    assert partition(mutilated, recorded, ADDED_STATE_NAMES) == _pinned()


def test_a_laundered_deletion_fails():
    """PROPERTY 2. A retirement invented for a name that was NEVER pinned
    cannot cover a different member's disappearance: it enlarges the union
    while the deletion shrinks it, so the two do not cancel.

    Without this, the register would be a way to buy silence rather than a way
    to record a decision.
    """
    mutilated = set(REGIME_STATES) - {"LIQUIDITY_STRESS"}
    laundered = RETIRED_STATE_NAMES | {"A_STATE_NEVER_IN_THE_PINNED_COPY"}

    result = partition(mutilated, laundered)
    assert result != _pinned()
    # Specifically: the invented name is present and the real one is missing.
    assert "A_STATE_NEVER_IN_THE_PINNED_COPY" in result - _pinned()
    assert "LIQUIDITY_STRESS" in _pinned() - result


def test_an_unruled_addition_fails_until_an_added_state_record_carries_it():
    """PROPERTY 3. §21's forward provision anticipates a behaviour-named
    state. It must not land quietly.
    """
    widened = set(REGIME_STATES) | {"FUNDING_RATE_STRESS"}

    assert partition(widened, RETIRED_STATE_NAMES,
                     ADDED_STATE_NAMES) != _pinned()

    # Ruled: an AddedState record makes the check pass again, and only then.
    assert partition(widened, RETIRED_STATE_NAMES,
                     ADDED_STATE_NAMES | {"FUNDING_RATE_STRESS"}) == _pinned()


def test_editing_the_pinned_copy_fails():
    """PROPERTY 4. The check catches a change on the pinned side too, and the
    byte-pin catches it independently — two mechanisms, neither relied on
    alone.
    """
    expected = partition(REGIME_STATES, RETIRED_STATE_NAMES, ADDED_STATE_NAMES)

    assert (_pinned() - {"RISK_ON_TREND"}) != expected      # a member removed
    assert (_pinned() | {"SMUGGLED_STATE"}) != expected     # a member added

    # The independent mechanism: family_c.py is byte-pinned, so an edit fails
    # `test_scenario_oracle_fidelity.py` regardless of what this file asserts.
    from adaptive_apex.scenarios import family_c
    assert "family_c" in family_c.__name__


# ═══════════════════════════════════ the register's evidence burden


def test_the_register_is_never_defined_in_this_file():
    """The record lives in the contract; this file reads it.

    Asserted rather than trusted to convention: if the registers were ever
    moved or shadowed here, record and check would be two copies of one fact.
    """
    import adaptive_apex.contracts.regime as contract
    import tests.test_regime_vocabulary_conformance as check

    assert contract.RETIRED_STATES is RETIRED_STATES
    assert contract.ADDED_STATES is ADDED_STATES
    for name in ("RETIRED_STATES", "ADDED_STATES", "REGIME_STATES"):
        assert name not in vars(check) or getattr(check, name) is getattr(
            contract, name), f"{name} is redefined in the check"


def test_every_retirement_cites_the_section_that_now_holds_the_vocabulary():
    """R-VOC-3 gave §21 the enumeration, so a retirement finally has a section
    to cite. Before 2026-08-14 there was none — which is why this assertion
    could not have been written last turn.
    """
    assert RETIRED_STATES
    for retired in RETIRED_STATES:
        assert isinstance(retired, RetiredState)
        assert retired.architectural_source.startswith("ARCH-06 §21"), (
            f"{retired.name} cites {retired.architectural_source!r}")


def test_an_added_state_cannot_be_recorded_without_its_amendment():
    """§21 requires a §51 amendment WITH EVIDENCE OF PERSISTENCE for a new
    substantive state, so `AddedState` makes both mandatory positionally.

    A dataclass with defaults would let the first lawful addition be recorded
    with less than §21 asks, and the register would then be a weaker record
    than the ruling it exists to carry.
    """
    with pytest.raises(TypeError):
        AddedState(name="FUNDING_RATE_STRESS", ruling="R-?", ruled_on="2026-01-01")

    complete = AddedState(
        name="FUNDING_RATE_STRESS", ruling="R-EXAMPLE", ruled_on="2026-01-01",
        amendment="§21 via §51", evidence_of_persistence="…", ground="…")
    assert complete.name == "FUNDING_RATE_STRESS"
