"""F111 / CL-384 (the reader change APPROVED by Hussain, "yes", dated note under ledger addendum
1007; built by session prod-07): a RULINGS reading whose quote FELL BACK to the block's first
quote is replaced by a structured dated note of the SAME addendum ruling the row. A reading with
its own quote, or with no such note, reads exactly as before.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import ruling_record as RR

QUESTION = '*"was it meant to gate, or only to rank?"*'


def _block(n, rulings, *, notes=(), presented=QUESTION):
    body = [f"## Addendum {n} — a synthetic ruling (session test; 2026-10-30)", "",
            f"**What was presented.** The question, verbatim: {presented}.", ""]
    for note in notes:
        body += [note, ""]
    body += [f"RULINGS: {rulings}", "FILES: none.", ""]
    return "\n".join(body) + "\n"


def _note(n, subj, word):
    return (f"*Dated note 2026-10-30, under addendum {n} (test) — {subj} RULED.* "
            f'Hussain, verbatim: *"{word}"*, his answer in session.')


def test_plant_a_fallback_reading_takes_the_same_addendum_notes_word():
    blk = _block(9001, "CL-9001 RULED by Hussain (option A).", notes=[_note(9001, "CL-9001", "adopt it")])
    hit, = RR.ledger_rules(blk, "CL-9001", addendum=9001)
    assert (hit.source, hit.quote, hit.date) == ("NOTE1", "adopt it", "2026-10-30")
    rr = RR.ruled_rows(blk)["CL-9001"]
    assert (rr.addendum, rr.source, rr.quote) == (9001, "NOTE1", "adopt it")


def test_twin_the_same_block_without_the_note_still_reads_the_fallback():
    blk = _block(9001, "CL-9001 RULED by Hussain (option A).")
    hit, = RR.ledger_rules(blk, "CL-9001", addendum=9001)
    assert (hit.source, hit.quote) == ("RULINGS", "was it meant to gate, or only to rank?")
    assert RR.ruled_rows(blk)["CL-9001"].quote == "was it meant to gate, or only to rank?"


def test_twin_a_segment_with_its_own_quote_is_never_replaced_by_a_note():
    blk = _block(9002, 'CL-9002 RULED by Hussain, *"yes"* (option B).',
                 notes=[_note(9002, "CL-9002", "adopt it")])
    hit, = RR.ledger_rules(blk, "CL-9002", addendum=9002)
    assert (hit.source, hit.quote) == ("RULINGS", "yes")
    assert RR.ruled_rows(blk)["CL-9002"].quote == "yes"


def test_twin_a_note_ruling_another_row_moves_nothing():
    blk = _block(9003, "CL-9003 RULED by Hussain (option A).", notes=[_note(9003, "CL-9999", "adopt it")])
    hit, = RR.ledger_rules(blk, "CL-9003", addendum=9003)
    assert (hit.source, hit.quote) == ("RULINGS", "was it meant to gate, or only to rank?")
    assert RR.ruled_rows(blk)["CL-9003"].source == "RULINGS"


def test_a_partial_note_binds_only_where_a_partial_reading_is_asked_for():
    blk = _block(9004, "CL-9004 RULED by Hussain (option A).",
                 notes=[_note(9004, "CL-9004 part (a)", "adopt")])
    part, = RR.ledger_rules(blk, "CL-9004", addendum=9004, allow_partial=True)
    assert (part.source, part.quote) == ("NOTE1", "adopt")
    whole, = RR.ledger_rules(blk, "CL-9004", addendum=9004)
    assert whole.source == "RULINGS"                     # the partial note never rules the row whole
    assert RR.ruled_rows(blk)["CL-9004"].source == "RULINGS"


def test_a_newer_addendums_binding_is_not_overridden_by_an_older_note():
    old = _block(9005, "CL-9005 RULED by Hussain (option A).", notes=[_note(9005, "CL-9005", "adopt it")])
    new = _block(9006, 'CL-9005 RULED by Hussain, *"revert it"* (option C).')
    rr = RR.ruled_rows(old + new)["CL-9005"]
    assert (rr.addendum, rr.quote) == (9006, "revert it")


def test_the_five_cl384_cells_read_his_word_on_the_committed_ledger():
    text = (Path(RR.__file__).resolve().parents[2] / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    want = {(621, "CL-01", False): "adopt it", (633, "CL-131", False): "adopt it",
            (642, "CL-140", True): "adopt", (643, "CL-140", False): "adopt"}
    for (n, row, part), word in want.items():
        hit, = RR.ledger_rules(text, row, addendum=n, allow_partial=part)
        assert hit.source.startswith("NOTE") and hit.quote == word, (n, row, hit)
    hit, = RR.ledger_rules(text, "CL-65", addendum=624)
    assert hit.source.startswith("NOTE") and hit.quote.startswith("edge has to be tied to capital")
