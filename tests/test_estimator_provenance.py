r"""REG-35c: provenance back-propagates, and the grade is FREQUENCY-CONDITIONED.

Register row F03. The pin: **"a figure citing a refuted estimator goes RED;
and the grade the check reads is the FREQUENCY-CONDITIONED one, so a sound
estimator at the frequency actually used is never flagged."**

THE HALF THAT WOULD HAVE BEEN WORSE THAN NO CHECK
===================================================
Addendum 409 found the dependency by reading code: the grades are
frequency-conditional. A check built against an unconditioned note would
correctly flag the three CS-daily fx figures **and would FALSE-FLAG
Abdi-Ranaldo at 15 minutes**, where it matches Roll to 1%. The row states
the consequence: *"a check that encodes a wrong grade is worse than no
check: it teaches the next reader the wrong thing with a green tick."*

WHAT WAS FOUND BY READING THE REGISTRY RATHER THAN THE ROW
============================================================
The **US-equity** provenance note is already correctly conditioned — it
names the daily refutation and the 15-minute recovery. The **fx-cross**
note was not: *"spread is a Corwin-Schultz estimate from daily OHLC"*,
with no mention that CS at daily is the refuted configuration. Those are
the row's three figures, and the fix is a DISCLOSURE — the number is
unchanged, which is what keeps this out of the re-scoring stage.
"""

from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.execution.estimator_grades import (
    DAILY, GRADES, INTRADAY_15M, REFUTED, SOUND, UNTESTED,
    FigureProvenance, audit, grade_for, provenance_line,
)

FX = ("CHFSGD.FOREX", "CHFZAR.FOREX", "MXNZAR.FOREX")


def _resolve(instrument, venue="ibkr", size=100000.0):
    return build_default_registry().resolve(
        instrument_id=instrument, venue_id=venue,
        account_class="retail_spot", side="BUY", size_usd=size,
        as_of_timestamp=dt.date(2026, 9, 26))


# --------------------------------------------------------------------------
# THE FALSE FLAG THE ROW WARNS ABOUT
# --------------------------------------------------------------------------

def test_abdi_ranaldo_at_15_minutes_is_sound_and_is_not_flagged():
    """**The false flag an unconditioned check would have produced.**

    Recorded as "refuted" without its frequency, AR would be flagged
    everywhere. At 15 minutes it matches Roll to 1%.
    """
    assert grade_for("abdi-ranaldo", INTRADAY_15M).verdict == SOUND
    assert audit([FigureProvenance("x", "abdi-ranaldo", INTRADAY_15M,
                                   "")]) == []


def test_the_same_estimator_is_refuted_at_daily():
    """Same method, different verdict — which is why the grade cannot be
    keyed on the estimator alone."""
    assert grade_for("abdi-ranaldo", DAILY).verdict == REFUTED
    assert grade_for("corwin-schultz", DAILY).verdict == REFUTED
    assert grade_for("corwin-schultz", INTRADAY_15M).verdict == SOUND


def test_no_grade_exists_without_a_frequency():
    """An estimator does not have a grade; an (estimator, frequency) pair
    does. Asserted over the whole table so a future unconditioned row
    cannot be added quietly."""
    for g in GRADES:
        assert g.frequency, g
        assert g.evidence.strip(), g


def test_an_untested_pair_is_not_sound():
    """**Returning SOUND would launder an absence of evidence into
    evidence.** Nobody planted a world for this pair."""
    g = grade_for("edge", DAILY)
    assert g.verdict == UNTESTED
    assert "no planted world" in g.evidence


# --------------------------------------------------------------------------
# THE CHECK
# --------------------------------------------------------------------------

def test_a_figure_on_a_refuted_pair_is_flagged():
    flagged = audit([FigureProvenance("fx spread", "corwin-schultz",
                                      DAILY, "")])
    assert len(flagged) == 1
    assert flagged[0][1].verdict == REFUTED
    assert "93 bps" in flagged[0][1].evidence


def test_a_figure_citing_no_estimator_is_not_flagged():
    """A primary-sourced fee is not an estimate and has no estimator to
    refute. Flagging it would make the check about figures rather than
    about provenance."""
    assert audit([FigureProvenance("IBKR published tier", None, None,
                                   "primary")]) == []


def test_the_line_names_the_estimator_the_frequency_and_the_evidence():
    flagged = audit([FigureProvenance("fx spread", "corwin-schultz",
                                      DAILY, "")])
    line = provenance_line(flagged, total=7)
    assert "1 of 7" in line
    assert "corwin-schultz@daily" in line
    assert "93 bps" in line
    clean = provenance_line([], total=7)
    assert "none resting on a refuted" in clean
    assert "FREQUENCY-CONDITIONED" in clean


# --------------------------------------------------------------------------
# THE DISCLOSURE — the registry now says what it rests on
# --------------------------------------------------------------------------

@pytest.mark.parametrize("instrument", FX)
def test_each_fx_cross_discloses_its_refuted_configuration(instrument):
    """The three figures the row counts. The note said *"a Corwin-Schultz
    estimate from daily OHLC"* and did not say that is the refuted
    configuration."""
    gaps = " ".join(_resolve(instrument).stated_gaps)
    assert "ESTIMATOR REFUTED AT THIS FREQUENCY" in gaps
    assert "DAILY inputs" in gaps
    assert "93 bps" in gaps


def test_the_disclosure_says_the_method_is_not_refuted():
    """**FREQUENCY-CONDITIONAL cuts both ways.** A gap that read
    "Corwin-Schultz is refuted" would be wrong, and would be quoted back
    later as if it were a finding about the method."""
    gaps = " ".join(_resolve("CHFSGD.FOREX").stated_gaps)
    assert "sound at 15-minute inputs" in gaps
    assert "not about the method" in gaps


def test_the_disclosure_changed_no_number():
    """**This is what keeps the row out of the re-scoring stage.**
    Correcting the number is a cost act; recording the gap is not.
    """
    assert _resolve("CHFSGD.FOREX").total_bps > 0
    # **KEYED ON (instrument, VERSION) since 2026-09-26, and the change is a
    # STRENGTHENING not an accommodation** (addendum 441, `G16 CP-FX-MXNZAR`).
    # This read `{s.instrument_id: s}`, which silently keeps the LAST schedule
    # for an instrument — so the moment any cross gained a dated v2 it asserted
    # against the wrong row. `G16` exposed that by registering MXNZAR v2; the
    # weakness was latent for every cross before it.
    #
    # **THE CRITERION IS UNCHANGED AND STILL TRUE: REG-35c's disclosure moved no
    # number.** These are the v1 figures exactly as they stood when it was
    # written. `G16` DID move MXNZAR's figure, by opening a v2 — that is a COST
    # ACT, it is in the re-scoring stage's scope, and it is recorded as such in
    # addendum 441 and flagged as `X21`. This test is what made the distinction
    # visible rather than letting the two blur.
    schedules = {(s.instrument_id, s.version): s
                 for s in build_default_registry()._schedules}
    assert schedules[("CHFSGD.FOREX", "1")].spread_bps == pytest.approx(11.51)
    assert schedules[("CHFZAR.FOREX", "1")].spread_bps == pytest.approx(20.37)
    assert schedules[("MXNZAR.FOREX", "1")].spread_bps == pytest.approx(29.25)


def test_the_us_equity_note_was_already_conditioned_and_is_untouched():
    """Found by reading the registry rather than trusting the row: only
    the fx note lacked its frequency. Flagging the US equities too would
    have been the false positive.
    Read off the SCHEDULE rather than a resolved estimate: the per-share
    schedules refuse to resolve without a share price, which is the
    no-silent-zero rule working and not an obstacle to route around.
    """
    schedules = {s.instrument_id: s
                 for s in build_default_registry()._schedules}
    gaps = " ".join(schedules["AMD.US"].stated_gaps)
    assert "15-minute" in gaps or "15m" in gaps
    assert "ESTIMATOR REFUTED AT THIS FREQUENCY" not in gaps
