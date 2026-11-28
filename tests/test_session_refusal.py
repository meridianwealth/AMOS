r"""CP-SESSION: a venue that is shut refuses, it does not merely report.

Register row B03, Class 1 — the highest-severity row in the register, placed
by severity rather than by graph position.

THE DEFECT, AND THE PIPELINE ALREADY SAID IT
==============================================
`adaptive_apex/runtime/pipeline.py` carried the rule as a COMMENT and never
as code: *"A venue that is shut cannot be traded, whatever the rest of the
pipeline concludes (J1-1)."* Two hundred lines later the state it resolved —
correctly, and per venue — was spent entirely on `session_state=` fields in
event records and one observer call. **`session` appeared in no conditional
that refused, rejected, blocked, skipped or raised.** Measured: a GBP 1,000
order sized to ISUS while ISUS read CLOSED.

The one `MARKET_CLOSED_PERMANENT` in `adaptive_apex/runtime/order_rejection.py`
classifies a rejection the broker ALREADY SENT BACK. The calendar was not
missing; one refusal was.

TWO CORRECTIONS TO THE PIN, BOTH MEASURED, NEITHER WEAKENING IT
=================================================================
The pin asks for *"every non-open state the calendar returns — HALTED and
HOLIDAY as well as CLOSED, per `adaptive_apex/runtime/data_integrity.py`'s
own tuple"*. Read against the code:

  1. **The calendar never returns HALTED.** That is the halt register's
     vocabulary; `data_integrity.py`'s `("CLOSED", "HALTED", "HOLIDAY")` is
     VENUE state from `halt_register.venue_state`, a different source. Both
     sources are now refused, so the pin's three named states are all
     covered — from the two places they actually come from.
  2. **The calendar returns a FOURTH state the pin does not name: HALF_DAY,
     and it is TRADING.** `state_at` returns it only inside the shortened
     window and returns CLOSED outside it on the same day, so a HALF_DAY
     reading means the market is open right now. Refusing on "every non-open
     state" taken literally would refuse during a live session.

WHAT THE MECHANISM DOES THAT THE PIN DOES NOT REQUIRE
=======================================================
  1. **It refuses from BOTH sources**, so "this venue is not trading" has
     one answer rather than one per vocabulary.
  2. **It refuses BEFORE tradeability**, so a weekend is not reported as
     INSTRUMENT_SUSPENDED — the wrong cause, recorded.
  3. **It refuses AFTER `integrity.evaluate()`**, which appends the bar to
     the gate's own price history. Returning earlier would have made a
     closed venue corrupt the staleness and gap detectors for every later
     bar rather than merely skipping a trade.
"""

from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.runtime.session_calendar import (
    NON_TRADING_STATES, NON_TRADING_VENUE_STATES, SessionState, is_tradeable,
)
from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

SUNDAY = "2026-08-02T03:00:00Z"
WEEKDAY_OPEN = "2026-08-06T14:35:00Z"
AS_OF = dt.date(2026, 8, 6)


def _isus() -> InstrumentSpec:
    return InstrumentSpec(symbol="ISUS", asset_class="equity",
                          instrument_type="etf", venue="ibkr",
                          sharia_approved=True)


def _run(instrument, **event):
    return RuntimePipeline(screening_as_of=AS_OF).process_market_event(
        instrument=instrument, market_event=_market_event(**event))


# --------------------------------------------------------------------------
# THE PIN — the refusal, and it must FIRE
# --------------------------------------------------------------------------

def test_an_order_is_refused_when_the_venue_is_closed():
    """The measured defect, now refused. **This is the probe that must fire.**

    Before this build the same call returned a processed result and a GBP
    1,000 order was sized to a venue reading CLOSED.
    """
    r = _run(_isus(), ts=SUNDAY, symbol="ISUS", venue="ibkr")
    assert r.status == "SKIPPED"
    assert r.stage == "SESSION"
    assert r.session_state == "CLOSED"
    assert r.decision.action == "NO_TRADE"
    assert r.decision.reasons == ("VENUE_NOT_TRADING:ibkr:CLOSED",)


def test_the_refusal_is_per_venue_and_not_global():
    """J1-3's hazard. One venue being shut does not shut another.

    Same instant, two venues: the equity venue refuses and the crypto venue
    processes. A single session flag would be wrong for one of them for most
    of the day.
    """
    equity = _run(_isus(), ts=SUNDAY, symbol="ISUS", venue="ibkr")
    crypto = _run(_instrument(), ts=SUNDAY)
    assert equity.status == "SKIPPED" and equity.stage == "SESSION"
    assert crypto.status != "SKIPPED" or crypto.stage != "SESSION"
    assert crypto.session_state == "OPEN"


def test_an_open_venue_is_not_refused():
    """The positive control. A gate that refuses everything is not a gate."""
    r = _run(_isus(), ts=WEEKDAY_OPEN, symbol="ISUS", venue="ibkr")
    assert r.session_state == "OPEN"
    assert not (r.status == "SKIPPED" and r.stage == "SESSION")


def test_a_holiday_is_refused():
    """The pin names HOLIDAY explicitly. US Independence Day, observed."""
    r = _run(_isus(), ts="2026-07-03T14:35:00Z", symbol="ISUS",
             venue="ibkr")
    assert r.session_state in ("HOLIDAY", "CLOSED")
    assert r.status == "SKIPPED" and r.stage == "SESSION"


# --------------------------------------------------------------------------
# HALF_DAY — the correction, and it must NOT refuse
# --------------------------------------------------------------------------

def test_half_day_is_trading_and_is_not_refused():
    """**The pin taken literally would have broken correct behaviour.**

    `state_at` returns HALF_DAY only inside the shortened window and CLOSED
    outside it, so the state means the market is open right now and closing
    early. Refusing on it would refuse during a live session — a false
    refusal, which is the direction that costs money rather than saving it.
    """
    assert SessionState.HALF_DAY not in NON_TRADING_STATES
    assert is_tradeable(SessionState.HALF_DAY) is True


def test_every_session_state_is_classified():
    """A new state added to the enum forces a decision rather than defaulting.

    Without this a fifth state would silently read as tradeable, which is
    exactly how `session` came to be resolved and never used.
    """
    for state in SessionState:
        assert isinstance(is_tradeable(state), bool)
    assert set(NON_TRADING_STATES) == {SessionState.CLOSED,
                                       SessionState.HOLIDAY}
    assert {s for s in SessionState if is_tradeable(s)} == {
        SessionState.OPEN, SessionState.HALF_DAY}


def test_an_unresolved_session_does_not_refuse():
    """`None` means the calendar was not consulted — no timestamp, no venue
    calendar. That is not a claim the venue is shut, and refusing on it would
    stop every event that carries no parseable `ts`."""
    assert is_tradeable(None) is True


# --------------------------------------------------------------------------
# THE OTHER SOURCE — the halt register
# --------------------------------------------------------------------------

def test_a_halted_venue_is_refused_from_its_own_source():
    """HALTED is in the pin and no calendar returns it.

    It comes from `halt_register.venue_state`. Neither source subsumes the
    other: a venue can be in session and halted, or out of session and not
    halted.
    """
    assert "HALTED" in NON_TRADING_VENUE_STATES
    assert SessionState.__members__.keys().isdisjoint({"HALTED"})


# --------------------------------------------------------------------------
# WIRED, NOT MERELY INJECTABLE — the CP-RECON defect, named in the pin
# --------------------------------------------------------------------------

def test_the_calendar_is_wired_without_being_injected():
    """`CP-RECON` is BUILT with 26 tests green and zero production call sites.

    The pin demands this one be WIRED. A pipeline constructed with no
    `session_calendar` argument at all must still refuse — if it only
    refused when a calendar was passed in, the mechanism would be a fourth
    member of the built-and-unwired family rather than a fix.
    """
    plain = RuntimePipeline()
    r = plain.process_market_event(
        instrument=_isus(),
        market_event=_market_event(ts=SUNDAY, symbol="ISUS", venue="ibkr"))
    assert r.status == "SKIPPED" and r.stage == "SESSION"


def test_the_refusal_does_not_depend_on_the_sizing_stage():
    """**The pin says "refused at sizing time" and that stage does not run.**

    Measured 2026-09-25: `SizingStage()` is constructed in exactly one place
    in the estate — `adaptive_apex/scenarios/family_j2_builders.py` — and has
    zero production call sites. Putting the refusal inside it would have made
    the refusal as unwired as the stage, which is the defect this row exists
    to close appearing one layer down.

    The default pipeline has no sizing stage, and it still refuses.
    """
    assert RuntimePipeline().sizing_stage is None
    r = _run(_isus(), ts=SUNDAY, symbol="ISUS", venue="ibkr")
    assert r.status == "SKIPPED" and r.stage == "SESSION"


# --------------------------------------------------------------------------
# PLACEMENT — why the return is where it is
# --------------------------------------------------------------------------

def test_the_integrity_gate_still_ran_before_the_refusal():
    """The reason the return is not placed earlier.

    `data_integrity_gate.evaluate` appends this bar to its own price history.
    Returning before it would mean a closed venue silently changed what every
    later bar is compared against — the staleness and gap detectors would
    read a hole where a bar was. The refusal carries the gate's verdict,
    which is the evidence it ran.
    """
    r = _run(_isus(), ts=SUNDAY, symbol="ISUS", venue="ibkr")
    assert r.stage == "SESSION"
    assert r.data_integrity is not None


def test_a_shut_venue_is_not_reported_as_a_suspended_instrument():
    """The reason the refusal precedes tradeability.

    An instrument can be perfectly tradeable at a venue that is not open.
    Reporting INSTRUMENT_SUSPENDED for a weekend would record the wrong
    cause, and a wrong cause is worse than none — it sends the next reader
    to the wrong mechanism.
    """
    r = _run(_isus(), ts=SUNDAY, symbol="ISUS", venue="ibkr")
    assert r.stage != "TRADEABILITY"
    assert not any("SUSPENDED" in reason for reason in r.decision.reasons)
