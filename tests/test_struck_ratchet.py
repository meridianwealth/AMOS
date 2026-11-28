r"""HC-39f and HC-41: the struck list is readable, and it ratchets both ways.

Register rows C05 and C07. Pins: **"reasoned-only entries reopen on lighter
recurrence than measured; nothing silently withheld"** and **"the
do-not-re-propose table becomes machine-readable."**

THE DESIGN THIS REFUSES
=========================
A struck list used as a suppression FILTER is a one-way ratchet: a wrong
refutation becomes permanent AND invisible. Hussain saw it before it was
built — *"it could be so we were wrongy refuting as well"* — and the estate
has already been caught by that shape twice, at the relook's one-way look
and the intraday probe's permanent verdict.

So **nothing is ever suppressed**, and `RatchetVerdict` refuses at
construction to be built with `files=False`.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health import struck_list as sl
from adaptive_apex.health.struck_list import (
    STRUCK_HEADER, StruckEntry, StruckListUnreadable, basis_of,
    defect_keys_for, entry_for_defect, load, struck_line, unmapped,
)
from adaptive_apex.health.struck_ratchet import (
    RATCHET_STATES, RatchetVerdict, assess,
)
from adaptive_apex.health.work_orders import STANDING_RUN_DAYS


def _entry(item: str = "The broker-paper twin") -> StruckEntry:
    return StruckEntry(item=item, why="the quote sampler yields more",
                       source="405", line=1)


# --------------------------------------------------------------------------
# HC-41 — machine-readable, and loudly so
# --------------------------------------------------------------------------

def test_the_struck_table_is_read_as_records():
    rows = load()
    assert len(rows) >= 6
    assert any("square-root" in e.key for e in rows)
    assert all(e.item and e.why and e.source for e in rows)


def test_a_missing_table_raises_rather_than_reading_empty(tmp_path):
    """An empty parse reports "nothing is struck" and reads exactly like a
    clean estate. That is the silent-pass shape, refused here."""
    (tmp_path / "05-build").mkdir()
    with pytest.raises(StruckListUnreadable):
        load(tmp_path)


def test_a_reshaped_table_raises_too(tmp_path):
    src = (sl.DEFAULT_VAULT.joinpath(*sl.STRUCK_SOURCE)
           .read_text(encoding="utf-8"))
    dst = tmp_path / "05-build"
    dst.mkdir()
    (dst / sl.STRUCK_SOURCE[1]).write_text(
        src.replace("| Item | Why | From |", "| Thing | Why | From |"),
        encoding="utf-8")
    with pytest.raises(StruckListUnreadable):
        load(tmp_path)
    assert STRUCK_HEADER == ("Item", "Why", "From")


def test_every_entry_is_reported_as_unmapped_while_nothing_is_declared():
    """**The honest state, made visible rather than inert.**

    A finding cannot be matched to a struck entry from prose — the entries
    describe PROPOSALS and a finding carries a symptom, and matching those
    is the language judgement REG-35e's break-test refuted. So matching is
    declared, the declaration is empty, and every entry says so.
    """
    rows = load()
    assert unmapped(rows) == rows
    assert all(defect_keys_for(e) == () for e in rows)
    line = struck_line()
    assert "UNMAPPED" in line and "declared, never inferred" in line


def test_an_undeclared_entry_defaults_to_reasoned():
    """The fail-safe direction: REASONED reopens on the LIGHTER evidence.

    The hazard is a wrong refutation becoming permanent, so an entry whose
    basis nobody declared leans toward being re-examined, not toward
    surviving.
    """
    assert basis_of(_entry()) == "REASONED"


def test_basis_is_not_sniffed_out_of_the_why_prose():
    """A number in a sentence is not proof a refutation was measured.

    Reading one as proof would hand the STRICTER reopen threshold to
    whichever entry happened to quote a figure.
    """
    numeric = StruckEntry(item="x", why="median error 4.56x out of sample",
                          source="405", line=1)
    assert basis_of(numeric) == "REASONED"


def test_nothing_is_declared_so_nothing_matches():
    assert entry_for_defect("CAPABILITY:CAP.G5.anything") is None


# --------------------------------------------------------------------------
# HC-39f — the four rules
# --------------------------------------------------------------------------

def test_a_finding_with_no_struck_entry_is_untouched():
    v = assess(None, recurrence=9)
    assert v.state == "NOT_STRUCK"
    assert v.files is True and v.rung_held is False


def test_rule_1_nothing_is_ever_suppressed():
    """Asserted at the type level, not just in the happy path."""
    for rec in (None, 0, 1, STANDING_RUN_DAYS, 99):
        assert assess(_entry(), rec).files is True
    with pytest.raises(ValueError):
        RatchetVerdict(state="STRUCK_ANNOTATED", files=False,
                       rung_held=True, entry=_entry(), annotation="",
                       reexamine_refutation=False)


def test_rule_1_the_annotation_names_the_entry_and_its_source():
    v = assess(_entry(), recurrence=1)
    assert "broker-paper twin" in v.annotation
    assert "from 405" in v.annotation
    assert "not suppressed" in v.annotation


def test_rule_2_the_rung_is_held():
    """We do not re-litigate a killed item at boiling point."""
    assert assess(_entry(), recurrence=1).rung_held is True
    assert assess(_entry(), recurrence=99).rung_held is True


def test_rule_3_recurrence_attacks_the_refutation_not_the_finding():
    """**The reverse direction — what makes a wrong refutation
    self-correcting, caught by the very thing it was suppressing.**"""
    v = assess(_entry(), recurrence=STANDING_RUN_DAYS)
    assert v.state == "REFUTATION_CONTESTED"
    assert v.reexamine_refutation is True
    assert v.rung_held is True, "the FINDING still does not escalate"


def test_a_reasoned_refutation_reopens_on_recurrence_alone():
    """Lighter: recurrence is measurement and reasoning is not."""
    assert assess(_entry(), STANDING_RUN_DAYS - 1).state == "STRUCK_ANNOTATED"
    assert assess(_entry(), STANDING_RUN_DAYS).state == "REFUTATION_CONTESTED"


def test_a_measured_refutation_never_reopens_on_recurrence_alone(monkeypatch):
    """Heavier, and heavier in KIND rather than by a second constant.

    A measured refutation was itself evidence, so overturning it needs
    evidence of the same kind — bearing 3, not a bigger count.
    """
    e = _entry()
    monkeypatch.setitem(sl.DECLARED_MATCHES, e.key, (("k",), "MEASURED"))
    v = assess(e, recurrence=99)
    assert v.state == "REFUTATION_NEEDS_REMEASUREMENT"
    assert v.reexamine_refutation is False
    assert "standoff" in v.annotation


def test_rule_4_the_third_bearing_is_the_verdict(monkeypatch):
    e = _entry()
    monkeypatch.setitem(sl.DECLARED_MATCHES, e.key, (("k",), "MEASURED"))
    stands = assess(e, 99, remeasured_still_refuted=True)
    assert stands.state == "STRUCK_ANNOTATED"
    assert stands.reexamine_refutation is False
    assert "STANDS" in stands.annotation

    broke = assess(e, 99, remeasured_still_refuted=False)
    assert broke.state == "REFUTATION_CONTESTED"
    assert broke.reexamine_refutation is True
    assert "DID NOT HOLD" in broke.annotation


def test_an_absent_remeasurement_agrees_with_neither_side():
    """None is not False. A re-measurement nobody ran must not be read as
    the refutation failing, nor as it holding."""
    v = assess(_entry(), recurrence=1, remeasured_still_refuted=None)
    assert v.state == "STRUCK_ANNOTATED"
    assert v.reexamine_refutation is False


def test_uncounted_recurrence_is_not_evidence():
    assert assess(_entry(), recurrence=None).state == "STRUCK_ANNOTATED"


def test_every_declared_state_is_reachable(monkeypatch):
    """A state nothing can produce is a comment pretending to be code."""
    e = _entry()
    seen = {assess(None, 1).state,
            assess(e, 1).state,
            assess(e, STANDING_RUN_DAYS).state}
    monkeypatch.setitem(sl.DECLARED_MATCHES, e.key, (("k",), "MEASURED"))
    seen.add(assess(e, 99).state)
    assert seen == set(RATCHET_STATES)
