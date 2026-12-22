"""F252 / CL-1558, PROVISIONAL on R-CL1558-1 (research/R-CL1558-1-no-source-four-steps.md, READY): an entry that
records no nameSource stays declared (a spare, or a named session moved to the background), but on the routes a
source-less BOARD name is declared only in the worktree the board binds to it (N0+). Plant RED on HEAD ad29a5d2."""
from __future__ import annotations

from adaptive_apex.governance import session_identity as SI

WT = "C:/dev/AdaptiveApex/wt-{}"
SHARED = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
BOUND = {f"A{k}": WT.format(f"A{k}") for k in range(1, 16)}


def E(pid, name, source=None, kind="bg", cwd=None):
    return SI.Entry(f"{pid}.json", pid, name, source, f"s{pid}", None, "cli", kind=kind, cwd=cwd)


def route(entries, actor):
    return SI.reading(actor.name, entries, [actor.pid], lambda e: True, refuse_namesakes=True, bound=BOUND,
                      one_tree=True)


def test_plant_a_source_less_board_name_outside_its_bound_tree_holds_nothing():
    stray = E(9, "A7", cwd=SHARED)
    r = route([stray], stray)
    assert r.refusal and "no name set" in r.refusal


def test_twin_a_source_less_builder_moved_to_the_background_in_its_own_tree_acts():
    a7 = E(9, "A7", cwd=WT.format("A7"))
    assert route([a7], a7).refusal is None


def test_twin_the_assistant_moved_to_the_background_acts():
    ast = E(81736, "amos-assistant", cwd=SHARED)
    r = route([ast], ast)
    assert r.refusal is None and "source unrecorded" in r.trailer()


def test_twin_without_the_board_the_reading_is_as_before():
    stray = E(9, "A7", cwd=SHARED)
    assert SI.reading("A7", [stray], [9], lambda e: True, refuse_namesakes=True).refusal is None
