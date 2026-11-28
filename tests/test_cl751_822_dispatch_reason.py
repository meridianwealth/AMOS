"""F160 / CL-751, CL-822 (session A5, 2026-11-18; research/R-CL751-CL822-dispatch-idle-hands.md).

CL-751: the dispatcher offered a ruling-blocked cluster for RESEARCH ONLY although its research was on record
(F115: CL-401 cited by research/R-F115-basket-paper-route.md, recorded at step 15), so a free session got a hand
with nothing to do. The fix reads, per ROW, whether a recorded note cites it: a row that joined later re-opens the
offer. Buildable clusters outside the batch are NAMED (Pick.outside), never handed: R-CL658-1 is ratified.

CL-822: with an ALONE cluster building, the first ruling-blocked cluster was offered before any READY cluster the
ALONE wave held back, and the hold that stopped the batch was never printed.

Each fault has a RED plant (the HEAD-shaped pick, asserted to fail the invariant) and a GREEN twin (the shipped
pick through the same assertion).
"""
from __future__ import annotations

import inspect

import pytest

from adaptive_apex.governance import dispatcher as D

ONE = {"F115-X": 1, "F08-X": 1, "C-1": 1, "C-2": 1, "AL-1": 1, "OUT-1": 1}


def _batch(keys, bid="B-1"):
    return D.Batch(bid, "2026-11-18", tuple(keys), "yes", D.BATCH_WRITER)


def _pick(batch_keys, waves, *, blocked=None, held=(), alone=(), building=(), **kw):
    return D.pick_next(_batch(batch_keys), waves, blocked=dict(blocked or {}), finished=set(),
                       held={k: "S-X" for k in held}, known=set(ONE), tiers=ONE, alone=set(alone),
                       building=set(building), gate={3: (1, 2)}, **kw)


# ------------------------------------------------------------------ CL-751: research already on record
F115_NOTE = "research/R-F115-basket-paper-route.md"
NOTES = {F115_NOTE: "# R-F115\nCL-401 routes the basket to paper ...\n"}


def _assert_no_research_hand_on_researched(pick, researched):
    assert not (pick.research_only and pick.cluster in researched), pick


def test_cl751_plant_the_head_pick_offers_a_researched_cluster_again():
    """HEAD's shape: no research record reaches the pick, so F115 is handed for research it has done."""
    researched = {"F115-X": [F115_NOTE]}
    p = _pick(["F115-X"], [], blocked={"F115-X": ["CL-401"]})
    with pytest.raises(AssertionError):
        _assert_no_research_hand_on_researched(p, researched)


def test_cl751_twin_a_researched_cluster_is_skipped_and_the_skip_names_its_notes_and_rulings():
    researched = {"F115-X": [F115_NOTE]}
    p = _pick(["F115-X"], [], blocked={"F115-X": ["CL-401"]}, researched=researched)
    _assert_no_research_hand_on_researched(p, researched)
    assert p.cluster is None
    why = dict(p.skipped)["F115-X"]
    assert F115_NOTE in why and "CL-401" in why and D.RESEARCHED in why
    assert "researched and waiting only on rulings" in p.why


def test_cl751_an_unresearched_blocked_cluster_is_still_offered_after_a_researched_one():
    p = _pick(["F115-X", "F08-X"], [], blocked={"F115-X": ["CL-401"], "F08-X": ["CL-22"]},
              researched={"F115-X": [F115_NOTE]})
    assert p.cluster == "F08-X" and p.research_only and p.hold == "ruling"


def test_cl751_researched_is_per_row_a_row_that_joined_later_reopens_the_offer():
    """Measured on the live stores 2026-11-18: F11's notes cite CL-04 and CL-52, not CL-782, which joined later."""
    texts = {"n1": "CL-04 and CL-52 measured", "n2": "see CL-401"}
    got = D.researched_clusters({"F11-X": ["04", "52", "782"], "F115-X": ["401"]},
                                {"F11-X": ["n1"], "F115-X": ["n2"]}, texts.get)
    assert got == {"F115-X": ["n2"]}


def test_cl751_a_note_missing_from_the_tree_counts_as_absent_never_present():
    assert D.researched_clusters({"F115-X": ["401"]}, {"F115-X": ["gone.md"]}, lambda p: None) == {}


def test_cl751_a_cluster_with_no_open_row_or_no_note_is_not_researched():
    assert D.researched_clusters({"A": [], "B": ["1"]}, {"A": ["n"], "B": []}, {"n": "CL-1"}.get) == {}


@pytest.mark.parametrize("text,row,hit", [
    ("CL-401", "401", True), ("CL401", "401", True), ("CL-04 x", "04", True), ("CL-4,", "04", True),
    ("CL-4010", "401", False), ("CL-1401", "401", False), ("XCL-401", "401", False), ("F401", "401", False),
])
def test_cl751_a_row_is_cited_by_its_own_id_only(text, row, hit):
    assert D.cites_row(text, row) is hit


def test_cl751_outside_batch_ready_clusters_are_named_never_handed():
    """R-CL658-1, RATIFIED (note under addendum 1151): 'the dispatcher never hands outside it'."""
    p = _pick(["F115-X"], [["OUT-1", "C-2"]], blocked={"F115-X": ["CL-401"]}, held=["C-2"],
              researched={"F115-X": [F115_NOTE]})
    assert p.cluster is None and p.outside == ["OUT-1"]
    assert "OUT-1" in p.why and "never handed" in p.why


def test_cl751_outside_is_named_beside_a_build_hand_but_not_in_its_why():
    p = _pick(["C-1"], [["C-1", "OUT-1"]])
    assert p.cluster == "C-1" and not p.research_only and p.outside == ["OUT-1"] and "OUT-1" not in p.why


def test_cl751_render_prints_the_outside_line():
    r = D.Reading("A5", True, "free", _batch(["C-1"]), D.Pick(None, outside=["OUT-1"], why="nothing"))
    assert any("OUT-1" in ln and "R-CL658-1" in ln for ln in D.render(r))


def test_cl751_read_world_passes_the_research_record_to_the_pick():
    src = inspect.getsource(D.read_world)
    call = src[src.index("pick = pick_next("):]
    assert "researched=researched" in call[:call.index("\n    out = ")]


def test_cl751_both_tool_routes_give_the_research_record():
    from pathlib import Path
    repo = Path(D.__file__).resolve().parents[2]
    for rel in ("tools/dispatch.py", "tools/close_queue.py"):
        assert "recorded_notes(" in (repo / rel).read_text(encoding="utf-8"), rel


def test_cl751_the_dispatcher_does_not_import_the_fix_loop():
    """The census follows lazy imports, and the dispatcher is in the alerts and executor loops' closure (CL-731):
    the research record is read tool-side and passed in."""
    src = inspect.getsource(D)
    assert "health import fix_loop" not in src and "health.fix_loop" not in src


# ------------------------------------------------------------------ CL-822: the ALONE hold is the reason
def _alone_world(pick_fn=_pick):
    return pick_fn(["F08-X", "C-1"], [["AL-1"], ["C-1"]], blocked={"F08-X": ["CL-22", "CL-76"]},
                   held=["AL-1"], alone=["AL-1"], building=["AL-1"])


def _assert_the_alone_hold_is_named(pick):
    assert pick.cluster == "C-1" and pick.research_only and pick.hold == "order", pick
    assert "AL-1" in pick.why and "ALONE" in pick.why, pick.why


def test_cl822_plant_the_head_order_offers_the_ruling_blocked_cluster():
    """HEAD 31eaf1ab: `if research:` precedes `if held_back:`. Its pick, as the row measured it on 2026-11-17."""
    head = D.Pick("F08-X", research_only=True, blocked_by=["CL-22", "CL-76"],
                  why=f"no approved cluster is ready; {D.RESEARCH_ONLY} by CL-22, CL-76")
    with pytest.raises(AssertionError):
        _assert_the_alone_hold_is_named(head)


def test_cl822_twin_a_held_back_ready_cluster_goes_before_ruling_blocked_research():
    _assert_the_alone_hold_is_named(_alone_world())


def test_cl822_once_alone_closes_the_held_back_cluster_builds_and_research_waits():
    p = _pick(["F08-X", "C-1"], [["C-1"]], blocked={"F08-X": ["CL-22"]})
    assert p.cluster == "C-1" and not p.research_only


def test_cl822_with_nothing_held_back_the_ruling_blocked_research_hand_stands():
    p = _pick(["F08-X"], [["AL-1"]], blocked={"F08-X": ["CL-22"]}, held=["AL-1"], alone=["AL-1"],
              building=["AL-1"])
    assert p.cluster == "F08-X" and p.research_only and p.hold == "ruling"
