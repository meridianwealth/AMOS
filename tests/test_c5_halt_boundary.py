"""**A HALT IS IMPOSED. A PAUSE IS DECIDED. THEY MUST NOT MERGE.**

THE DISTINCTION, AND WHY IT IS WORTH A TEST FILE
=================================================
A **pause** is Apex's own act: a drawdown threshold is breached, or an
operator stops trading. Apex chose to stop, so Apex must choose to resume —
the pause ledger carries a release requirement, and that is correct.

A **halt** is the venue's act. Apex did not cause it, cannot lift it, and has
no standing to require anything before it ends. The venue lifts it; Apex
observes.

**The shapes look identical at the call site** — both answer "may I trade
right now?" with False — and that is exactly the hazard. Routing halts
through the pause ledger would be a small, natural-looking edit that gave a
halt a release requirement no operator imposed, and made Apex's resumption
contingent on a human act for a condition no human caused. An instrument
would then stay untradeable after the venue reopened, waiting for a release
nobody knew they owed.

This file asserts the separation structurally and behaviourally, because a
comment saying "don't do this" is not a guard.
"""

from __future__ import annotations

import inspect

from adaptive_apex.runtime import data_integrity
from adaptive_apex.runtime.data_integrity import (
    DataIntegrityGate,
    DiscontinuityObserver,
    TRADING_HALT_RESUMPTION_HOLD,
    TradingHaltRegister,
)


def test_the_halt_register_never_touches_the_pause_ledger():
    """Structural. The register must not import, hold or consult a pause
    ledger — the merge this file exists to prevent would show up here first.
    """
    source = inspect.getsource(data_integrity)
    halt_section = source[source.index("class TradingHaltRegister"):]

    for forbidden in ("pause_ledger", "PauseLedger", "pause_state",
                      "release_required", "operator_release"):
        assert forbidden not in halt_section, (
            f"the halt register references {forbidden!r}. A halt is imposed, "
            "not decided: giving it a release requirement makes Apex's "
            "resumption contingent on a human act for a condition no human "
            "caused.")


def test_a_lifted_halt_needs_no_release_to_clear():
    """Behavioural, and it is the property the structural test protects.

    The venue lifts; the register clears. Nothing is asked of an operator.
    """
    register = TradingHaltRegister()
    register.announce("BTC-USD", announced_at="2026-06-25T08:00:00+00:00")
    assert register.is_halted("BTC-USD") is True
    assert register.venue_state("BTC-USD") == "HALTED"

    register.lift("BTC-USD", lifted_at="2026-06-25T12:00:00+00:00")

    # No release, no acknowledgement, no operator step.
    assert register.is_halted("BTC-USD") is False
    assert register.venue_state("BTC-USD") == "AVAILABLE"


def test_lift_is_idempotent_and_does_not_resurrect_a_cleared_halt():
    register = TradingHaltRegister()
    register.announce("BTC-USD", announced_at="2026-06-25T08:00:00+00:00")
    first = register.lift("BTC-USD", lifted_at="2026-06-25T12:00:00+00:00")
    second = register.lift("BTC-USD", lifted_at="2026-06-25T13:00:00+00:00")
    assert first is not None and second is None
    assert register.is_halted("BTC-USD") is False


def test_a_halt_is_announced_and_never_inferred_from_prices():
    """The B1 `SourceHealth` pattern. Apex deriving a halt from missing prices
    would be inventing a market event out of its own ignorance — and would
    confuse a halt with a feed failure, which has a different response."""
    source = inspect.getsource(TradingHaltRegister)
    # The only ways in.
    assert "def announce" in source and "def lift" in source
    for inferring in ("_prices", "volume", "close_d", "spacing"):
        assert inferring not in source, (
            f"the register reads {inferring!r} — it is inferring a halt from "
            "market data rather than being told about one")


def test_the_resumption_hold_is_the_observers_and_not_the_pause_ledgers():
    """The hold is R3 surplus and belongs to the observer. Routing it through
    a pause would import the release requirement by the back door."""
    observer = DiscontinuityObserver(DataIntegrityGate(), TradingHaltRegister())
    assert observer.may_open("BTC-USD") is True

    observer.observe_resumption(
        "BTC-USD", {"halt_lifted": True}, session_state="OPEN")
    assert observer.may_open("BTC-USD") is False
    assert observer.observations_held("BTC-USD") == TRADING_HALT_RESUMPTION_HOLD

    for _ in range(TRADING_HALT_RESUMPTION_HOLD):
        assert observer.may_open("BTC-USD") is False
        observer.observe_clear("BTC-USD")

    # Cleared by OBSERVATIONS, not by anyone's permission.
    assert observer.may_open("BTC-USD") is True


def test_the_hold_figure_carries_its_provisional_flag():
    """R1. The figure is transplanted from a source-outage hold and is
    unmeasured in this setting; the flag is what stops it hardening into a
    fact by repetition."""
    source = inspect.getsource(data_integrity)
    block = source[source.index("TRADING_HALT_RESUMPTION_HOLD"):]
    assert TRADING_HALT_RESUMPTION_HOLD == 5
    assert "PROVISIONAL" in source[:source.index("TRADING_HALT_RESUMPTION_HOLD = 5")]
    assert "SourceHealth" in source[:source.index("TRADING_HALT_RESUMPTION_HOLD = 5")]


def test_the_collision_with_component_health_is_documented_at_the_emission_site():
    """`component_health.HALT` is a DEGRADATION state; C5's `"HALT"` is a
    venue suspension. The MOMENTUM lesson: the disambiguation is written where
    the collision is created, not after something has gone wrong."""
    from adaptive_apex.runtime import component_health

    assert component_health.HALT == "HALT"
    assert data_integrity.EVENT_TRADING_HALT == "HALT"      # the same string

    source = inspect.getsource(data_integrity)
    note = source[:source.index("EVENT_TRADING_HALT = ")]
    assert "component_health.HALT" in note
    assert "DEGRADATION state" in note

    # And at the builder's emission site.
    from adaptive_apex.scenarios import family_c5_builders
    builder_source = inspect.getsource(family_c5_builders)
    assert "NOT `component_health.HALT`" in builder_source


def test_c5_defer_1_is_deferred_by_name_and_not_by_silence():
    """**THE DEFERRAL, RECORDED.** A halt landing while an order is working
    leaves that order's state genuinely unknown until the venue reports —
    which is the ambiguity ledger's shape (B1-4's fifth door).

    It is deferred because Apex places no order in this suite, so the
    condition cannot arise on any scored path, and because resolving it means
    ruling whether a halt-induced unknown is the SAME ambiguity class as a
    multi-source disagreement. That is a ruling, not a build.

    Deferred by NAME so it cannot become a silence.
    """
    from pathlib import Path

    ledger = (Path(__file__).resolve().parents[1] / "MILESTONE_LEDGER.md"
              ).read_text(encoding="utf-8")
    assert "C5-DEFER-1" in ledger, (
        "the deferral is not in the ledger — an unnamed deferral is a "
        "silence, which is what naming it was for")
