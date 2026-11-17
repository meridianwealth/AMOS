"""CL-676 step 1: the fold note and its reader (F140; research/R-CL676-close-does-the-fold.md, "RULED and the build design").

Plants (RED before the build, by the reader's absence and then by each refusal): a row of another cluster, a
value that is no disposition, a re-fold to a different value, a stray key, a note filed under another cluster.
Twins (GREEN): a valid note reads clean; re-applying a note whose ids are already folded the same way is not refused;
`render` round-trips through `parse` byte for byte.
"""
from __future__ import annotations

import json


def _fn():
    from adaptive_apex.governance import fold_note
    return fold_note


ROWS = ["CL-676", "CL-754", "CL-756"]
DONE = "DONE"


def _note(**over):
    d = {"schema": "fold-note-1", "cluster": "F140-CLOSE-COST", "session": "A9", "addendum": 1281,
         "dispositions": {"754": "DONE", "756": "CR-HARNESS-HYGIENE"}}
    d.update(over)
    return json.dumps(d)


def _judge(text, disposition=None, filed_as="F140-CLOSE-COST", cr_rows=None):
    fn = _fn()
    note, why = fn.parse(text)
    if note is None:
        return why
    return fn.refusals(note, filed_as=filed_as, cluster_rows=ROWS, disposition=disposition or {},
                       folded_done=DONE, cr_rows=cr_rows)


# ------------------------------------------------------------------ plants
def test_plant_a_row_of_another_cluster_is_refused():
    why = _judge(_note(dispositions={"754": "DONE", "999": "DONE"}))
    assert why == ["CL-999 is not a row of F140-CLOSE-COST's current hand"]


def test_plant_a_value_that_is_no_disposition_is_refused():
    why = _judge(_note(dispositions={"754": "FOLDED"}))
    assert len(why) == 1 and "neither 'DONE' nor a register cluster row" in why[0]
    assert _judge(_note(dispositions={"754": "CR-NOT-A-ROW"}), cr_rows={"CR-HARNESS-HYGIENE"}) == \
        ["CL-754: 'CR-NOT-A-ROW' is not a register cluster row"]


def test_plant_a_refold_to_a_different_value_is_refused():
    why = _judge(_note(dispositions={"754": "DONE"}), disposition={"754": "CR-GATES-CAN-FAIL"})
    assert why == ["CL-754 is already folded as 'CR-GATES-CAN-FAIL'; the note says 'DONE'"]


def test_plant_a_stray_or_missing_key_is_refused():
    d = json.loads(_note())
    d["ratchet"] = 52
    assert _judge(json.dumps(d)) == ["unknown key 'ratchet'"]
    del d["ratchet"], d["addendum"]
    assert _judge(json.dumps(d)) == ["missing key 'addendum'"]
    assert _judge(_note(addendum=True)) == ["addendum True is not a ledger addendum number"]


def test_plant_a_note_filed_under_another_cluster_is_refused():
    why = _judge(_note(), filed_as="F27-FAULT-INTAKE")
    assert why[0] == "the note names 'F140-CLOSE-COST' but is filed as 'F27-FAULT-INTAKE'"
    assert _judge(_note(dispositions={})) == ["no dispositions: a fold note folds at least one row"]


# ------------------------------------------------------------------- twins
def test_twin_a_valid_note_reads_clean():
    assert _judge(_note()) == []


def test_twin_reapplying_the_same_fold_is_not_refused():
    assert _judge(_note(), disposition={"754": "DONE", "756": "CR-HARNESS-HYGIENE"}) == []


def test_twin_render_round_trips():
    fn = _fn()
    note, why = fn.parse(_note(dispositions={"756": "DONE", "754": "DONE"}))
    assert why == []
    text = fn.render(note)
    again, why2 = fn.parse(text)
    assert why2 == [] and again == note and fn.render(again) == text
    assert list(json.loads(text)["dispositions"]) == ["754", "756"]


def test_check_reads_the_note_where_the_runner_will_look(tmp_path):
    fn = _fn()
    note, missing = fn.check("F140-CLOSE-COST", root=tmp_path, state={})
    assert note is None and missing == ["no fold note at adaptive_apex/governance/fold_notes/F140-CLOSE-COST.json"]
