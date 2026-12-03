"""CL-1047 (F203, session A2, 2026-12-03; logged through the door, owner A2 by
amos-assistant's word): the ruled-id reader took every R- id anywhere in a
RULINGS segment. On the committed ledger addendum 1542's line, which RATIFIES 18
rows and ends *"Not ruled here: R-CL881-1's refuse switch"*, gave ONE ruling,
R-CL881-1, from the negated clause; none of the 18 rows resolved, nor
R-CL790-1, R-CL958-1, R-CL989-1, R-CL951-1 (measured on 076131f6 before the fix).

Plants carry 1542's shape; twins are shapes the reader already read right.
"""
from __future__ import annotations

from adaptive_apex.governance import adopt_authority as AA

_1542_SHAPE = '''## Addendum 9001 - TWENTY four-step rulings RATIFIED (session amos-assistant; 2026-12-02)

**What is ruled.** Hussain, verbatim: *"the 20 that have gon through th four stp methods are all ratified"*.

2. R-CL790-1 (CL-790, `research/R-F203-arch-ratifications.md`): build D5 as written.
5. R-CL790-2 (CL-790; same note): record the silence as a gap.
9. R-CL881-1 (CL-881, `research/x.md`): choice (1). The separate switch had no recommendation and is NOT ruled.
12. ~~R-CL777-1 (CL-777): struck~~

RULINGS: CL-790, CL-881 and CL-958 RATIFIED by Hussain as recommended, *"the 20 that have gon through th four stp methods are all ratified"*. CL-958 is DEFERRED to an occasion. Not ruled here: R-CL555-1's refuse switch; the CL-789 split.

FILES. `MILESTONE_LEDGER.md` (this addendum only).
'''


def _index(text):
    AA._INDEX_CACHE.clear()
    return AA.ruled_index(text)


# ------------------------------------------------------------------ plants

def test_plant_an_id_in_a_not_ruled_sentence_is_never_indexed_ruled():
    _b, by_id, _a = _index(_1542_SHAPE)
    assert "R-CL555-1" not in by_id
    assert "CL-789" not in by_id


def test_plant_the_rows_a_line_ratifies_resolve_to_it():
    _b, by_id, _a = _index(_1542_SHAPE)
    for row in ("CL-790", "CL-881", "CL-958"):
        assert by_id[row].addendum == 9001, row
        assert by_id[row].quote.startswith("the 20 that have gon")


def test_plant_a_ratified_rows_item_lead_ruling_ids_resolve():
    _b, by_id, _a = _index(_1542_SHAPE)
    for rid in ("R-CL790-1", "R-CL790-2", "R-CL881-1"):
        assert by_id[rid].addendum == 9001, rid


def test_plant_on_the_committed_ledger_1542_resolves_the_f203_rulings():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    _b, by_id, by_add = _index(text)
    for rid in ("R-CL790-1", "R-CL794-1", "R-CL795-1", "R-CL790-2", "CL-790", "CL-794"):
        assert by_id[rid].addendum >= 1542, rid
    assert by_id["R-CL790-1"].quote


# ------------------------------------------------------------- green twins

def test_twin_a_struck_item_and_an_unruled_rows_item_are_not_reached():
    _b, by_id, _a = _index(_1542_SHAPE)
    assert "R-CL777-1" not in by_id, "a struck item is not a ruling"


def test_twin_an_ordinary_rulings_line_reads_as_before():
    text = ('## Addendum 9002 - x\n\nRULINGS: R-F86-1..3 RULED by Hussain, *"yes"*; '
            'R-CL12-4 RULED by Hussain, *"do it"*.\n')
    _b, by_id, _a = _index(text)
    assert {"R-F86-1", "R-F86-2", "R-F86-3", "R-CL12-4"} <= set(by_id)


def test_twin_a_negated_ruled_verb_still_rules_nothing():
    text = '## Addendum 9003 - x\n\nRULINGS: R-CL1-1 not ruled by Hussain, *"later"*.\n'
    _b, by_id, by_add = _index(text)
    assert "R-CL1-1" not in by_id and 9003 not in by_add
