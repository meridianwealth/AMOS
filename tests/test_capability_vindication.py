r"""HC-CAP: the CAPABILITY lens states its vindication ONCE, and can measure it.

Register row C01. The pin: **"the CAPABILITY lens reports a measured
vindication or an explicit unmeasured state ONCE, never per gap class per
night; the findings ledger's nightly volume falls by roughly 96%; and the
~30 real defects become individually addressable."**

WHAT THE MEASUREMENT CORRECTED IN THE ROW
===========================================
The row says of 700 CAPABILITY findings *"That is not 700 problems, it is
one."* Measured 2026-09-25, it is neither: they are **72 distinct defects**
under the stable key, carrying **8 distinct causes**, four of which end in
one repeated sentence — *"(vindication unmeasured — new lens)"*.

**AND THAT SENTENCE WAS SELF-FULFILLING.**
`closure_chain.runbook_entry_of` attributed a finding to a runbook entry by
grepping `"runbook N"` out of its `likely_cause` PROSE, and
`closure_chain` records vindication only for findings it can attribute. The
CAPABILITY disclaimer contains no such token. **So the lens announced its
vindication was unmeasured in the very sentence that guaranteed it could
never be measured.** Measured: 355 of 730 findings — 49% — unattributable,
every one of them a CAPABILITY finding.

NO GOVERNANCE ACT WAS NEEDED, AND THAT WAS CHECKED
====================================================
The scoping note (addendum 420) recorded a decision the build might need:
the lens has no runbook entry, so one might have to be declared. **It does
not.** Runbook entry 19 exists — the module docstring's "18 runbooks" is
stale, there are 21 — and its fix class reads *"by gap class (G1 R / G2 D /
G3-G4 C / G5-G12 G or I)"*. **The entry already declares that it covers G1
through G12.** Attributing gap-class findings to it is reading what is
written, not amending it.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.health.capability import (
    capability_finding, capability_vindication,
)
from adaptive_apex.health.closure_chain import (
    GAP_CLASS_RUNBOOK, runbook_entry_of,
)
from adaptive_apex.health.runbooks import RUNBOOK, VindicationLedger

DECISION = {"choice": "separate", "what": "w", "why": "y", "how": "h",
            "next_test": "t"}


def _finding(gap_class: str = "G5", name: str = "fact:x"):
    return capability_finding("2026-09-25", name, gap_class, "symptom",
                              ["evidence"], DECISION)


# --------------------------------------------------------------------------
# THE PIN, CLAUSE 1 — ONCE, and measured or explicitly unmeasured
# --------------------------------------------------------------------------

def test_the_disclaimer_no_longer_rides_on_every_finding():
    """It was on all 700. The cause stays; the lens-level claim goes."""
    f = _finding()
    assert f.likely_cause == "G5: ownership"
    assert "vindication" not in f.likely_cause


def test_the_lens_states_its_vindication_once(tmp_path):
    """One line, from the ledger, whatever the state."""
    line = capability_vindication(root=str(tmp_path))
    assert line.startswith("CAPABILITY lens vindication:")
    assert line.count("CAPABILITY lens vindication") == 1


def test_unmeasured_is_explicit_and_is_not_zero(tmp_path):
    """"Not a default and not zero" — the same posture `VindicationLedger`
    already takes by returning None rather than 0.0.

    A rate of 0% would say every diagnosis this lens made was wrong. No
    closure has happened; that is a different statement and it must read
    differently.
    """
    line = capability_vindication(root=str(tmp_path))
    assert "UNMEASURED" in line
    assert "0 closure(s) on record" in line
    assert "%" not in line, "an unmeasured lens must not render a rate"


def test_a_measured_vindication_renders_a_rate(tmp_path):
    """The other branch. Without this the UNMEASURED case is untested —
    a function that always says UNMEASURED would pass every check above."""
    ledger = VindicationLedger(root=str(tmp_path))
    ledger.record(GAP_CLASS_RUNBOOK, True)
    ledger.record(GAP_CLASS_RUNBOOK, True)
    ledger.record(GAP_CLASS_RUNBOOK, False)
    line = capability_vindication(root=str(tmp_path))
    assert "UNMEASURED" not in line
    assert "67%" in line
    assert "2 of 3 closures" in line


# --------------------------------------------------------------------------
# THE SELF-FULFILLING CLAIM — attribution by field, not by prose
# --------------------------------------------------------------------------

def test_a_gap_class_finding_is_now_attributable():
    """Unattributable findings can never have their diagnosis vindicated.

    `closure_chain` calls `VindicationLedger.record` only when
    `runbook_entry_of` returns an entry.
    """
    f = _finding("G5")
    assert runbook_entry_of(json.loads(json.dumps(
        {"gap_class": f.gap_class, "likely_cause": f.likely_cause}))) == 19


@pytest.mark.parametrize("gap_class",
                         ["G2", "G5", "G7", "G8", "G11", "G12"])
def test_every_gap_class_that_was_unattributable_now_attributes(gap_class):
    """The five classes that carried the disclaimer, plus G7 which did not.

    Measured before the fix: G8 132, G5 96, G12 88, G2 27, G11 12 were
    unattributable; G7's 345 were attributable only because
    `opportunity_replay` happened to write "runbook 19" into its prose.
    """
    f = _finding(gap_class)
    assert runbook_entry_of({"gap_class": f.gap_class,
                             "likely_cause": f.likely_cause}) == 19


def test_prose_attribution_still_works_for_findings_with_no_gap_class():
    """The fallback is kept, not replaced.

    A finding that cites a runbook and carries no gap class — every
    non-CAPABILITY lens — must still attribute exactly as before.
    """
    assert runbook_entry_of({"likely_cause": "runbook 11; something"}) == 11
    assert runbook_entry_of({"likely_cause": "no citation here"}) is None


def test_the_field_wins_over_the_prose():
    """Ordering asserted, because it is the fix.

    Reading the structured field first and the text second is the same
    ordering `REG-35e`'s break-test forced everywhere else.
    """
    assert runbook_entry_of({"gap_class": "G5",
                             "likely_cause": "runbook 11; stale"}) == 19


# --------------------------------------------------------------------------
# THE ENTRY WAS ALREADY DECLARED — no governance act
# --------------------------------------------------------------------------

def test_runbook_19_exists_and_declares_the_gap_classes_itself():
    """The scoping note asked whether an entry had to be declared. It did not.

    Entry 19's own fix class names G1 through G12, so attributing gap-class
    findings to it reads what is written rather than amending the spec.
    """
    entry = next(e for e in RUNBOOK if e.entry_id == GAP_CLASS_RUNBOOK)
    assert "gap class" in entry.fix_class
    assert "G1" in entry.fix_class and "G12" in entry.fix_class


def test_the_runbook_count_in_the_docstring_is_stale():
    """A small finding, pinned so it is not rediscovered.

    `runbooks.py` opens *"The 18 runbooks"* and carries 21 entries. Nothing
    computes on the docstring, so this is a note rather than a defect — but
    an uncorrected count is what this estate has been bitten by repeatedly,
    and the test is cheaper than the next rediscovery.
    """
    assert len(RUNBOOK) == 21
    assert [e.entry_id for e in RUNBOOK] == list(range(1, 22))


# --------------------------------------------------------------------------
# THE PIN'S OTHER TWO CLAUSES
# --------------------------------------------------------------------------

def test_the_same_defect_on_two_nights_is_one_finding_not_two():
    """Clause 2 — the nightly volume. Delivered by `HC-39a` and asserted
    here because it is this row's pin that names the 96%."""
    a = _finding("G5", "fact:instrument_universe")
    b = _finding("G5", "fact:instrument_universe")
    assert a.finding_id == b.finding_id


def test_the_real_defects_are_not_drowned_by_a_repeated_sentence():
    """Clause 3. The eight distinct causes were four real ones and four
    copies of one disclaimer; removing it leaves the causes."""
    causes = {_finding(g).likely_cause for g in
              ("G2", "G5", "G7", "G8", "G11", "G12")}
    assert len(causes) == 6, causes
    assert not any("unmeasured" in c for c in causes)
