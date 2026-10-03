r"""`X02 CP-G5LAPSE` — the lapse becomes a DECISION on the record, not a
surprise on the day.

**WHAT THIS ROW IS, AND IS NOT.** Its Definition of Done is *"the date is
visible in the register and not only in a table the header dismisses; a lapse is
a DECISION on the record, never a surprise on the day"*. **It is a visibility
mechanism, not the renewal.** The renewal cannot be manufactured in code and
`compliance/eligibility_registry.py` says so itself: *"a real ruling always wins
and does not expire — it is the thing DR02 asks for, not a stand-in for it."*
So the decision stays where it belongs and what is built is the thing that makes
it unmissable.

THREE DEFECTS, ALL FOUND BY READING THE CONSUMERS
==================================================
**(1) THE DATE HAD THREE COPIES.** `INTERIM_HOLD_EXPIRES_ON` is the authority,
and `reporting/l_emitter.py` carried the literal `2026-11-30` **twice** — in the
blockers list and in the dated-clause calendar. A renewal would have moved the
constant and left the estate announcing the old date: R-002's shape, on a date
that stops a capital gate.

**(2) THE WARNING DID NOT CHANGE AS THE DATE APPROACHED.** Both sites were flat
sentences — *"lapses 2026-11-30"* — reading identically ninety days out and one
day out. **A flat sentence on the final day IS the surprise the row forbids.**

**(3) AND IT WOULD HAVE USED THE FUTURE TENSE AFTER THE EVENT.** *"lapses
2026-11-30"* on 2026-12-01 describes a past lapse as a coming one.

THE LADDER IS SOURCED, NOT INVENTED
====================================
Every threshold is the programme's own, from the same place
`INTERIM_HOLD_MAX_DAYS` already cites — **Approval Pack v1.0 §6**: *"target
resolution within 10 business days; mandatory escalation at 30 calendar days"*.
The module's own comment two fields above forbids anything else: *"Engineering
picking a number out of the air is exactly what this field must not contain."*

      > 30 days      NOTICE       on the record, no action compelled
      <= 30 days     ESCALATION   the pack's MANDATORY escalation threshold
      <= 14 days     OVERDUE      inside its 10-business-day target window
      past           LAPSED       past tense, with the refusal code named

**WHAT THIS ADDS THAT THE DoD DOES NOT REQUIRE** (R3's test): it refuses a
non-date `as_of`, so a lapse notice can never be dated by the wall clock and
re-write history on a re-emit; and it names the JOINT lapse — the interim
BTC-USD/Kraken eligibility record expires the same day, so the screening record
and the capital gate go together.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.compliance.eligibility_registry import (
    HOLD_ESCALATION,
    HOLD_ESCALATION_DAYS,
    HOLD_LAPSED,
    HOLD_NOTICE,
    HOLD_OVERDUE,
    HOLD_TARGET_RESOLUTION_DAYS,
    INTERIM_HOLD_EXPIRES_ON,
    interim_hold_status,
)

EXP = INTERIM_HOLD_EXPIRES_ON


# ------------------------------------------- the ladder

@pytest.mark.parametrize("offset,want", [
    (-120, HOLD_NOTICE),
    (-31, HOLD_NOTICE),
    (-30, HOLD_ESCALATION),
    (-15, HOLD_ESCALATION),
    (-14, HOLD_OVERDUE),
    (-1, HOLD_OVERDUE),
    (0, HOLD_OVERDUE),
    (1, HOLD_LAPSED),
    (365, HOLD_LAPSED),
])
def test_the_state_escalates_as_the_date_approaches(offset, want):
    """**The defect, pinned as a difference.** Both old sites read the same at
    every offset; if these ever collapse to one state again, the warning has
    gone flat and the lapse becomes a surprise."""
    assert interim_hold_status(EXP + dt.timedelta(days=offset))["state"] == want


def test_the_thresholds_are_the_APPROVAL_PACKS_and_not_round_numbers():
    """Sourced, per the module's own prohibition on invented figures."""
    assert HOLD_ESCALATION_DAYS == 30      # mandatory escalation, Pack SS6
    assert HOLD_TARGET_RESOLUTION_DAYS == 14   # 10 business days, Pack SS6
    basis = interim_hold_status(EXP)["basis"]
    assert "Approval Pack" in basis
    assert "10 business days" in basis and "30 calendar days" in basis


def test_the_four_states_are_DISTINCT_so_none_is_decorative():
    assert len({HOLD_NOTICE, HOLD_ESCALATION, HOLD_OVERDUE, HOLD_LAPSED}) == 4


def test_days_remaining_counts_DOWN_and_goes_negative_after():
    assert interim_hold_status(EXP - dt.timedelta(days=58))["days_remaining"] == 58
    assert interim_hold_status(EXP)["days_remaining"] == 0
    assert interim_hold_status(EXP + dt.timedelta(days=5))["days_remaining"] == -5


# ------------------------------------------- tense, and what it says

def test_AFTER_the_date_it_reads_in_the_PAST_tense():
    """Defect (3). *"lapses 2026-11-30"* on 2026-12-01 describes a past lapse as
    a coming one."""
    line = interim_hold_status(EXP + dt.timedelta(days=5))["line"]
    assert "LAPSED" in line
    assert "lapses in" not in line
    assert "5 day(s) ago" in line


def test_BEFORE_the_date_it_names_BOTH_halves_of_the_joint_lapse():
    """The screening record and the capital gate expire together, and a notice
    that mentioned only the gate would understate what stops."""
    line = interim_hold_status(EXP - dt.timedelta(days=58))["line"]
    assert "eligibility record expires the same day" in line
    assert "lapse TOGETHER" in line
    assert "GATE_PRECONDITION_EXPIRED_G5" in line


def test_it_states_BOTH_options_rather_than_only_the_renewal():
    """A lapse must be available as a DELIBERATE choice, or the notice is a
    demand rather than a decision."""
    line = interim_hold_status(EXP - dt.timedelta(days=58))["line"]
    assert "Renew with evidence" in line
    assert "let it lapse deliberately" in line
    assert "Stage 2 stops" in line


def test_the_LAPSED_line_says_a_renewal_cannot_be_BACKDATED():
    line = interim_hold_status(EXP + dt.timedelta(days=1))["line"]
    assert "cannot be backdated" in line
    assert "DR02" in line


# ------------------------------------------- determinism

def test_a_non_date_as_of_is_REFUSED_so_the_clock_cannot_date_a_lapse():
    """**What the DoD does not require.** A notice dated by the wall clock would
    re-write history every time an old report was regenerated."""
    for bad in ("2026-11-30", None, 20261130, dt.datetime(2026, 11, 30)):
        if isinstance(bad, dt.datetime):
            continue           # a datetime IS a date subclass; allowed
        with pytest.raises(TypeError, match="must be a date"):
            interim_hold_status(bad)


def test_the_same_as_of_always_gives_the_same_answer():
    a = interim_hold_status(dt.date(2026, 11, 1))
    b = interim_hold_status(dt.date(2026, 11, 1))
    assert a == b


# ------------------------------------------- the emitter stops guessing

def test_the_emitter_carries_NO_literal_copy_of_the_date():
    """**Defect (1), pinned structurally.** Three copies of one date is R-002's
    shape; a behavioural test cannot see a literal that happens to agree."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1]
           / "adaptive_apex" / "reporting" / "l_emitter.py"
           ).read_text(encoding="utf-8")
    assert '"2026-11-30"' not in src, (
        "l_emitter has a literal copy of the expiry again; it must derive from "
        "INTERIM_HOLD_EXPIRES_ON or a renewal will leave it announcing the old "
        "date")
    assert "lapses 2026-11-30" not in src
    assert "interim_hold_status" in src


def test_the_emitter_threads_the_as_of_date_into_both_sites():
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1]
           / "adaptive_apex" / "reporting" / "l_emitter.py"
           ).read_text(encoding="utf-8")
    assert '"arch": _arch(root, today),' in src
    assert '"cal": _cal(root, today),' in src


def test_the_emitter_degrades_HONESTLY_with_no_as_of_date():
    """It must not invent a date from the clock, and must not drop the clause
    either — a silently omitted dated clause is worse than a stale one."""
    from adaptive_apex.reporting.l_emitter import _cal
    import pathlib
    root = str(pathlib.Path(__file__).resolve().parents[1])
    rows = _cal(root)
    assert rows and rows[0][0] == EXP.isoformat()
    assert "no countdown" in rows[0][1].lower()


def test_the_emitter_calendar_carries_the_countdown_when_dated():
    from adaptive_apex.reporting.l_emitter import _cal
    import pathlib
    root = str(pathlib.Path(__file__).resolve().parents[1])
    rows = _cal(root, (EXP - dt.timedelta(days=20)).isoformat())
    assert rows[0][0] == EXP.isoformat()
    assert "20 day(s)" in rows[0][1]
    assert f"[{HOLD_ESCALATION}]" in rows[0][1]
