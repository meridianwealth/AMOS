"""F252 / CL-1553, PROVISIONAL on R-CL643-1's extension (research/R-CL643-1-peer-name-four-steps.md, READY):
a "peer"-named background session in the worktree the board binds to its name is declared (O2), and the claim,
commit and close routes refuse while more than one live NON-SPARE session has that worktree as its cwd (C3,
Hussain's condition). Plants RED on HEAD 1e18faf7 (no `bound` / `one_tree` in `reading`), twins GREEN."""
from __future__ import annotations

from adaptive_apex.governance import session_identity as SI

WT = "C:/dev/AdaptiveApex/wt-{}"
SHARED = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
BOUND = {f"A{k}": WT.format(f"A{k}") for k in range(1, 16)}


def E(pid, name, source="user", kind="bg", cwd=None, spare=False):
    return SI.Entry(f"{pid}.json", pid, name, source, f"s{pid}", None, "cli", kind=kind,
                    cwd=cwd if cwd is not None else WT.format(name), spare=spare)


def alive(_e):
    return True


def route(entries, actor, bound=BOUND):
    return SI.reading(actor.name, entries, [actor.pid], alive, refuse_namesakes=True, bound=bound, one_tree=True)


def test_plant_a_peer_named_bg_session_in_its_bound_tree_holds_its_name():
    a12 = E(20560, "A12", source="peer")
    r = route([a12], a12)
    assert r.refusal is None, r.refusal
    assert "peer" in r.trailer() and "bound tree" in r.trailer()


def test_plant_two_live_sessions_in_one_worktree_are_refused_whatever_their_names():
    a7 = E(1, "A7")
    other = E(2, "fix-flaky-build", source="derived", kind="interactive", cwd=WT.format("A7"))
    r = route([a7, other], a7)
    assert r.refusal and "one builder in one worktree" in r.refusal and "pid 2" in r.refusal


def test_plant_a_second_user_named_builder_in_the_tree_is_refused_too():
    a7 = E(1, "A7")
    a9 = E(3, "A9", kind="interactive", cwd=WT.format("A7"))
    assert route([a7, a9], a7).refusal


def test_twin_a_lone_builder_beside_a_daemon_spare_acts_and_the_spare_is_named():
    a14 = E(77816, "A14")
    spare = E(76164, "ab7af9ff", source=None, cwd=WT.format("A14"), spare=True)
    r = route([a14, spare], a14)
    assert r.refusal is None, r.refusal
    assert any("spare" in d and "76164" in d for d in r.detections)


def test_twin_a_namesake_in_another_tree_is_still_refused_cl656():
    a7 = E(1, "A7")
    twin = E(4, "A7", kind="interactive", cwd=SHARED)
    r = route([a7, twin], a7)
    assert r.refusal and "CL-656" in r.refusal


def test_twin_a_peer_name_outside_its_bound_tree_or_a_generated_title_holds_nothing():
    stray = E(5, "A12", source="peer", cwd=WT.format("A3"))
    assert route([stray], stray).refusal
    title = E(6, "f327-cluster-ruling-review", source="peer", cwd=WT.format("A14"))
    assert route([title], title).refusal
    interactive_peer = E(7, "A12", source="peer", kind="interactive")
    assert route([interactive_peer], interactive_peer).refusal


def test_twin_the_board_unread_vouches_nothing_and_says_so():
    a12 = E(20560, "A12", source="peer")
    r = SI.reading("A12", [a12], [a12.pid], alive, refuse_namesakes=True, bound=None, one_tree=True)
    assert r.refusal and "nameSource 'peer'" in r.refusal


def test_twin_the_shared_tree_roles_are_outside_the_one_tree_rule():
    ast = E(18340, "amos-assistant", kind="interactive", cwd=SHARED)
    lr = E(28808, "live-review", kind="interactive", cwd=SHARED)
    assert route([ast, lr], ast).refusal is None


def test_twin_the_recipient_acts_keep_no_one_tree_rule():
    a7 = E(1, "A7")
    other = E(2, "A9", kind="interactive", cwd=WT.format("A7"))
    r = SI.reading(None, [a7, other], [a7.pid], alive, bound=BOUND)
    assert r.refusal is None
