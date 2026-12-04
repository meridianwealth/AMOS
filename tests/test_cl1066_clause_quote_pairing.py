"""CL-1066 (F35, session A2): a many-row RULINGS line pairs each row with the quote of ITS OWN clause.

Addendum 1609's RULINGS line rules ten rows in ten sentences, each with Hussain's own words, and no `;`
between them, so the reader saw one segment and bound every row to that segment's FIRST quote (CL-695 read
"yes" for "dont adopt it, so your recommendation basically"; CL-989 read CL-935's "keep it same as night").
A one-row dated note for a partly ruled row ("R-CL616-4 ... stay open") was read as ruling the row WHOLE, so
the writer, run without `--still-open`, would have closed CL-616.

Plants are RED on the commit before the fix (890d20ab); twins are GREEN on both sides.
The fixture below is 1609's RULINGS line VERBATIM (ledger, commit 675ca109), under a fixture number, so the
test reads code and never live state. Research: `research/R-CL1066-clause-quote-pairing.md`.
"""
from __future__ import annotations

from adaptive_apex.governance import ruling_record as RR

N = 991066

LINE_1609 = (
    'RULINGS: CL-955 RULED by Hussain, *"yes"* (R-CL955-1: re-measure the six run-start entries, labelled, '
    'with the trace test, no schedule). CL-780 RULED by Hussain, *"yes."* (R-CL780-1 (d): D1). CL-748 and '
    'CL-781 RULED by Hussain, *"yes"* and *"recommendation taken"* (R-F193-1 C\', R-F193-2 A\'). CL-695 RULED '
    'by Hussain, *"dont adopt it, so your recommendation basically"* and *"that is clear yes"* (R-CL695-1: no '
    'core-plus-overlay; the question answered on point-in-time replay in a new note). CL-1057 RULED by '
    'Hussain, *"recommendation taken"* (R-CL1057-1 (A), with its re-open conditions). CL-616 RULED in part by '
    'Hussain, *"D with a fix so you can ask one at a time but the queue should update with the second one '
    'right after than jumping onto the third"* (R-CL616-7: D after a deferred-ask tracker is built); '
    'R-CL616-4, R-CL616-5 and R-CL616-6 still open. CL-935 RULED by Hussain, *"keep it same as night"* '
    '(R-CL935-1\'s day window: 2 launches per session). CL-989 RULED by Hussain, *"yes"* (R-CL989-1\'s '
    'trial-2 window: 7 days). CL-1021 RULED by Hussain, *"yes"* (R-CL1021-1 (a)). R-CL22-1 HELD by Hussain, '
    'NOT ruled.')

NOTE_616 = ('*Dated note, 2026-12-04 (session amos-assistant) — CL-616 RULED by Hussain, "D with a fix so you '
            'can ask one at a time but the queue should update with the second one right after than jumping '
            'onto the third".* R-CL616-7 only, as item 7 above: D, after a deferred-ask tracker is built; '
            'R-CL616-4, R-CL616-5 and R-CL616-6 stay open.')

D616 = ("D with a fix so you can ask one at a time but the queue should update with the second one right "
        "after than jumping onto the third")


def _block(line: str = LINE_1609, notes: str = "") -> str:
    return f"## Addendum {N} — fixture\n\n{line}\nFILES: none.\n\n" + (notes + "\n" if notes else "")


def _whole(row: str, block: str = None):
    hits = RR.ledger_rules(block or _block(), row, addendum=N)
    return hits[0] if hits else None


def _part(row: str, block: str = None):
    hits = RR.ledger_rules(block or _block(), row, addendum=N, allow_partial=True)
    return hits[0] if hits else None


# ------------------------------------------------------------------ PLANTS (RED before the fix)
def test_plant_each_row_of_a_many_row_line_binds_its_own_quote():
    want = {"CL-955": "yes", "CL-780": "yes.", "CL-1057": "recommendation taken",
            "CL-935": "keep it same as night", "CL-989": "yes", "CL-1021": "yes"}
    got = {r: (_whole(r).quote, _whole(r).quote_refused) for r in want}
    assert got == {r: (q, "") for r, q in want.items()}


def test_plant_a_neighbours_quote_is_never_bound_on_the_part_path_either():
    assert _part("CL-1057").quote == "recommendation taken"
    assert _part("CL-989").quote == "yes" and _part("CL-1021").quote == "yes"


def test_plant_two_rows_with_two_quotes_in_one_sentence_are_refused_not_paired_by_order():
    for r in ("CL-748", "CL-781"):
        h = _whole(r)
        assert h is not None and h.quote == "" and "CL-1066" in h.quote_refused


def test_plant_one_row_with_two_quotes_in_its_sentence_is_refused_without_a_note():
    h = _whole("CL-695")
    assert h is not None and h.quote == "" and h.quote_refused


def test_plant_a_part_ruled_in_its_own_sentence_binds_that_sentence_quote():
    h = _part("CL-616")
    assert h is not None and h.quote == D616 and not h.quote_refused


def test_plant_a_row_ruled_in_part_is_not_read_as_ruled_whole():
    h = _whole("CL-616")
    assert h is None or not h.quote


def test_plant_a_held_ruling_id_never_takes_a_neighbours_quote():
    h = _part("CL-22")
    assert h is None or not h.quote


def test_plant_a_one_row_note_that_leaves_parts_open_is_partial():
    recs = [r for r in RR.note_rulings(_block(notes=NOTE_616), N) if "CL-616" in r.ids]
    assert recs and recs[0].partial


def test_plant_the_writer_never_closes_a_part_ruled_row_from_such_a_note():
    assert RR.newest_ruling(_block(notes=NOTE_616), N, "CL-616") is None


def test_plant_a_refused_rulings_reading_takes_the_same_addendum_one_row_note():
    note = ('*Dated note, 2026-12-04 (session amos-assistant) — CL-695 RULED by Hussain, "dont adopt it, so '
            'your recommendation basically".* As item 5 above.')
    h = _whole("CL-695", _block(notes=note))
    assert h.source.startswith("NOTE") and h.quote == "dont adopt it, so your recommendation basically"


def test_plant_the_sitting_retires_each_row_on_its_own_quote():
    rr = RR.ruled_rows(_block())
    assert rr["CL-1057"].quote == "recommendation taken" and rr["CL-989"].quote == "yes"
    assert rr["CL-1021"].quote == "yes"
    assert "CL-748" not in rr and "CL-781" not in rr


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_a_one_row_line_reads_as_before():
    b = _block('RULINGS: CL-12 RULED by Hussain, *"yes"* (R-CL12-1 (a)).')
    h = _whole("CL-12", b)
    assert h.quote == "yes" and not h.quote_refused and h.source == "RULINGS"


def test_twin_two_rows_under_one_quote_both_read_it():
    b = _block('RULINGS: CL-12 and CL-13 RULED by Hussain, *"recommendation taken"*.')
    assert _whole("CL-12", b).quote == "recommendation taken" == _whole("CL-13", b).quote


def test_twin_rows_split_by_semicolons_read_as_before():
    b = _block('RULINGS: CL-12 RULED by Hussain, *"yes"*; CL-13 RULED by Hussain, *"no, keep it"*.')
    assert _whole("CL-12", b).quote == "yes" and _whole("CL-13", b).quote == "no, keep it"


def test_twin_a_whole_one_row_note_is_not_partial_and_still_closes():
    note = ('*Dated note, 2026-12-04 (session amos-assistant) — CL-989 RULED by Hussain, "yes".* R-CL989-1\'s '
            'trial-2 window as item 9 above: 7 days.')
    recs = [r for r in RR.note_rulings(_block(notes=note), N) if "CL-989" in r.ids]
    assert recs and not recs[0].partial
    assert RR.newest_ruling(_block(notes=note), N, "CL-989").quote == "yes"
