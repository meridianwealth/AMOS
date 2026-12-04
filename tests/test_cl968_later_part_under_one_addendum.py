"""CL-968 (F35, session A2): a row ruled in parts across one sitting, each part a dated note under the SAME
addendum, takes every part through the writer.

Measured 2026-11-20 by amos-assistant: CL-910's R-CL99-3 RULED in note 5ab8e3db and R-CL99-1 in note 983df431,
both under addendum 1422. `record_ruling.py --addendum 1422 --rows CL-910 --still-open ... --write` printed
`UNCHANGED (already carries it)`: `ledger_rules(allow_partial=True)` bound the FIRST note, which the cell already
carried, and `build_cell` returned any cell citing N under `--still-open`. Corrected by hand at vault 8de1989c.

Plants are RED on bc581667; twins are GREEN on both sides. Research: `research/R-CL945-note-citation.md`.
"""
from __future__ import annotations

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import ruling_record as RR

N = 990968
LEAD = "**YES** — R-CL99-1 to R-CL99-5 are Hussain's"
BLOCK = (f"## Addendum {N} — fixture\n\nRULINGS: none yet.\nFILES: none.\n\n"
         "*Dated note, 2026-11-20 (session amos-assistant) — CL-910 R-CL99-3 RULED.* Hussain, verbatim: "
         "*\"yes for cl99-3\"*.\n\n"
         "*Dated note, 2026-11-20 (session amos-assistant) — CL-910 R-CL99-1 RULED.* Hussain, verbatim: "
         "*\"yes\"*.\n")
FIRST = (LEAD + f' *Dated note 2026-11-20 (Hussain, via amos-assistant):* RULED (ledger addendum {N}, its note 1 '
         'of 2026-11-20): "yes for cl99-3"; R-CL99-1, R-CL99-2, R-CL99-4 and R-CL99-5 still open.')


# ------------------------------------------------------------------ PLANTS (RED before the fix)
def test_plant_the_newest_part_under_one_addendum_is_the_later_note():
    hit = RR.newest_part(BLOCK, N, "CL-910")
    assert hit is not None and hit.quote == "yes" and hit.source == "NOTE2"


def test_plant_a_later_part_is_appended_to_a_still_open_cell_citing_the_same_addendum():
    out = RR.build_cell(FIRST, addendum=N, quote="yes", on="2026-11-20", by="t",
                        still_open="R-CL99-2, R-CL99-4 and R-CL99-5 still open", adds_part=True)
    assert out != FIRST and out.startswith(FIRST.rstrip("."))
    cls, clause = RL.ruling_cell(out)
    assert cls == RL.OWED and "R-CL99-1" not in out[len(FIRST):]


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_the_same_part_again_leaves_the_cell_unchanged():
    out = RR.build_cell(FIRST, addendum=N, quote="yes for cl99-3", on="2026-11-20", by="t",
                        still_open="R-CL99-1, R-CL99-2, R-CL99-4 and R-CL99-5 still open", adds_part=True)
    assert out == FIRST


def test_twin_a_cell_the_addendum_already_closed_is_not_reopened_by_a_part():
    closed = LEAD + f' *Dated note 2026-11-20 (Hussain, via t):* RULED (ledger addendum {N}): "all of it".'
    assert RR.build_cell(closed, addendum=N, quote="yes", on="2026-11-20", by="t",
                         still_open="R-CL99-2 still open", adds_part=True) == closed


def test_twin_the_first_part_reading_is_unchanged():
    hits = RR.ledger_rules(BLOCK, "CL-910", addendum=N, allow_partial=True)
    assert hits and hits[0].quote == "yes for cl99-3"


def test_break_a_later_note_quoting_only_prose_is_never_written_as_his_part():
    """Found by the ledger measurement: the note reader binds the first plain "..." anywhere in a note, which on 7
    of 16 differing pairs was prose ("didnt get it", addendum 1182). A part is taken only from his MARKED words."""
    prose = BLOCK + ("\n*Dated note, 2026-11-21 (session amos-assistant) - CL-910 R-CL99-2 RULED by Hussain in "
                     "the assistant session.* Re-presented when he said \"didnt get it\"; option (a).\n")
    assert RR.newest_part(prose, N, "CL-910").quote == "yes"
