"""F236 / CL-1518 and CL-1551: a graded leg stands on a source READ IN FULL, and a declared exception ENDS.

PROVISIONAL R-CL1518-1. Note research/R-CL1518-graded-leg-full-text.md, gate scripts/mc_cl1518_graded_leg.py.
Each RED plant failed on the base before the build (b9b6bbc9 reader); each GREEN twin is the same path, healthy.
"""
import datetime as dt
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import r24_conformance as R  # noqa: E402
from adaptive_apex.health import declared_exceptions as DX  # noqa: E402

GATE = "scripts/mc_plant_leg.py"
GATE_SRC = ('R24 = {"red": ["--plant-x: P must fail"], "green": ["no plant: P holds"], '
            '"same_path": "same notes", "seeds": {"fixed": [1], "fresh": "--fresh"}}\n')
REST = f"measured on this tree (derived from data).\n\n**Simulation leg:** {GATE}\n\n**Agreement:** they agree.\n"
READ = "| A | Author (2020), read in full, https://example.org/a | finding | scope |"
UNREAD = "| A | Author (2021), NOT USED (403), https://example.org/b | finding | scope |"
TREE = {GATE: GATE_SRC}


def note(*rows, decl=False, prose=False):
    head = "# R-x\n\n"
    if decl:
        head += f"{R.EMPTY_LEG_LINE} (the source returned 403; asked of Hussain)\n\n"
    if prose:
        head += f"A note may declare `{R.EMPTY_LEG_LINE}` beside its NOT USED rows.\n\n"
    return head + "| Grade | Source | Finding | Scope |\n|---|---|---|---|\n" + "\n".join(rows) + "\n\n" + REST


def findings(text, name="R-new.md"):
    return R.note_findings(name, text, TREE.get, frozenset())[0]


def landing(text, name="R-new.md"):
    path = f"research/{name}"
    read = lambda p: json.dumps({"notes_before": []}) if p == R.CUTOVER_REL else TREE.get(p)  # noqa: E731
    return R.landing_reasons({path: None}, {path: text}, read)


# ---- CL-1518 -------------------------------------------------------------------------------------------
def test_plant_a_row_saying_not_used_is_not_a_graded_leg():
    assert any(w.startswith("no graded") for w in findings(note(UNREAD)))


def test_twin_a_row_read_in_full_is_the_graded_leg():
    assert findings(note(READ)) == []
    assert findings(note(READ, UNREAD)) == []


def test_plant_an_unread_only_note_is_refused_at_landing():
    why = landing(note(UNREAD))
    assert why and R.EMPTY_LEG_LINE in why[0]        # the refusal names the honest route


def test_twin_the_empty_leg_declared_beside_its_unread_source_is_admitted():
    assert landing(note(UNREAD, decl=True)) == []


def test_plant_the_declaration_with_no_unread_row_is_refused_with_the_form():
    why = landing(note(decl=True))
    assert why and "stands beside no unread A/B row" in why[0]


def test_plant_k8_the_form_quoted_in_prose_is_not_a_declaration():
    assert R.empty_leg(note(UNREAD, prose=True)) is None
    assert landing(note(UNREAD, prose=True))             # refused: it declares nothing


def test_the_old_unread_only_notes_keep_the_word_reading_and_the_list_only_shrinks():
    assert len(R.GRADED_LEG_BEFORE) <= 5
    name = R.GRADED_LEG_BEFORE[0]
    assert not any(w.startswith("no graded") for w in findings(note(UNREAD), name))
    assert R.unread_only(note(UNREAD)) and not R.unread_only(note(READ, UNREAD))


def test_a_refetch_verdict_does_not_strip_a_row_the_author_read():
    # O4 refuted (note section 7): the checker's UNFETCHABLE is ITS reach, not the author's reading
    from adaptive_apex.governance import refetch_record as RR
    rec = json.dumps({"rows": [{"key": RR.row_key(READ), "verdict": "UNFETCHABLE"}]})
    tree = dict(TREE, **{"research/R-new.refetch.json": rec})
    assert R.note_findings("R-new.md", note(READ), tree.get, frozenset())[0] == []


# ---- CL-1551 -------------------------------------------------------------------------------------------
RUN_ON = dt.date(2026, 12, 22)


def aged(text, days, name="R-d.md"):
    return R.declared_exceptions([(name, text, RUN_ON - dt.timedelta(days=days))], TREE.get, frozenset(), RUN_ON)


def test_plant_a_declared_note_past_its_line_is_stale():
    four = "**Four-step: step 1 of 4**\n\n" + note(UNREAD)
    assert aged(four, 31)[0]["stale"] and aged(note(UNREAD, decl=True), 31)[0]["stale"]


def test_twin_inside_its_line_or_conforming_is_not_stale():
    assert not aged("**Four-step: step 1 of 4**\n\n" + note(UNREAD), 29)[0]["stale"]
    assert aged("**Four-step: step 1 of 4**\n\n" + note(READ), 90) == []     # conforms: not read


def test_the_receipt_is_amber_past_the_line_green_inside_it_and_shadow_never_raises():
    stale = aged(note(UNREAD, decl=True), 31)
    assert DX.receipt_from("2026-12-22", stale, 30).outcome == "AMBER"
    assert DX.receipt_from("2026-12-22", aged(note(UNREAD, decl=True), 29), 30).outcome == "GREEN"
    assert DX.receipt_from("2026-12-22", stale, 30, shadow=True).outcome == "SKIPPED"
    assert "R-d.md" in DX.receipt_from("2026-12-22", stale, 30).detail
