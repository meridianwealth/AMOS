"""CL-1082 (F35, session A2; R-CL1082-1 C', PROVISIONAL; `research/R-CL1082-1-answered-later.md`).

A sitting raise whose every question id a LATER addendum rules WHOLE is REPORTED: its `waits_on` is prefixed
"ANSWERED LATER? ...". Nothing is retired: the queue's membership is unchanged. Plants P1, P3, P6 and P7 are the
gate's (scripts/mc_r_cl1082_1_run2.py); plant ids are assembled at run time (the citation census reads tests/).
"""
from __future__ import annotations

from adaptive_apex.alerts import rulings as RL

X1 = "R-" + "PLT" + "-1"
X2 = "R-" + "PLT" + "-2"


def _items(tmp_path, later: str, *, two_ids: bool = False, note: str = ""):
    ask = f"One raised for Hussain: {X1}" + (f" and {X2}" if two_ids else "") + "."
    led = (f"## Addendum 9001 — fixture\n\nRULINGS: {ask}\nFILES: none.\n\n"
           f"## Addendum 9006 — fixture\n\nRULINGS: {later.replace('X1', X1)}\nFILES: none.\n"
           + (f"\n{note.replace('X1', X1)}\n" if note else ""))
    (tmp_path / "MILESTONE_LEDGER.md").write_text(led, encoding="utf-8")
    return [i for i in RL._ledger_items(str(tmp_path)) if i.id.startswith("ADD-9001")]


def test_plant_a_raise_ruled_whole_later_is_reported(tmp_path):
    items = _items(tmp_path, 'X1 RULED by Hussain, *"yes"* (option A).')
    assert [i.id for i in items] == ["ADD-9001"]
    assert items[0].waits_on.startswith("ANSWERED LATER? ")
    assert "9006" in items[0].waits_on and X1 in items[0].waits_on


def test_plant_a_note_head_ruling_later_is_reported(tmp_path):
    items = _items(tmp_path, "none.", note='*Dated note, 2026-12-10: X1 RULED by Hussain.* His answer, verbatim: '
                                           '"yes, take it".')
    assert items and items[0].waits_on.startswith("ANSWERED LATER? ")


def test_plant_none_self_resolved_qualifies_nothing(tmp_path):
    items = _items(tmp_path, 'X1 RULED by Hussain, *"yes"*; None self-resolved.')
    assert items and items[0].waits_on.startswith("ANSWERED LATER? ")


def test_twin_an_idless_partial_after_the_ruling_is_not_reported(tmp_path):
    items = _items(tmp_path, 'X1 RULED by Hussain, *"yes"*; part 2 still open.')
    assert items and not items[0].waits_on.startswith("ANSWERED LATER?")


def test_twin_one_of_two_ids_ruled_is_not_reported(tmp_path):
    items = _items(tmp_path, 'X1 RULED by Hussain, *"yes"* (option A).', two_ids=True)
    assert items and not items[0].waits_on.startswith("ANSWERED LATER?")


def test_twin_negated_and_held_are_not_reported(tmp_path):
    for later in ("X1 NOT ruled by Hussain.", "X1 HELD by Hussain, not ruled."):
        items = _items(tmp_path, later)
        assert items and not items[0].waits_on.startswith("ANSWERED LATER?"), later


def test_the_finder_retires_nothing(tmp_path):
    reported = _items(tmp_path, 'X1 RULED by Hussain, *"yes"* (option A).')
    unruled = _items(tmp_path, "none.")
    assert [i.id for i in reported] == [i.id for i in unruled] == ["ADD-9001"]
