"""F233 / CL-1348: a red in a test that did not exist at the window's start is located, not read UNKNOWN.

A probe at a state where the failing node does not exist cannot read red there, so the turn is at or after the commit
that added it. Before this build `default_probe` returned None for such a state ("could not run") and `find_turn`
stopped at state 0 with UNKNOWN: 19 causes in 17 NOT_CLOSED runs of the live record, every one a census test added
after its window opened (research/R-CL1348-absent-node-window.md, Measured).

Plants RED on the code before the build (26d5ab34), twins GREEN on it and after.
"""
from __future__ import annotations

import subprocess
import pytest

from adaptive_apex.governance import red_cause as RC


def world(added_at, red_from=None, red_until=None):
    """The node is absent before `added_at`, red on [red_from, red_until), green otherwise."""
    def red_at(i):
        if i < added_at:
            return RC.ABSENT
        return red_from is not None and red_from <= i and (red_until is None or i < red_until)
    return red_at


# ------------------------------------------------------------------ find_turn (pure)
def test_plant_absent_at_the_start_then_green_then_red_names_the_later_turn():
    """CL-1348's six repinned runs: the census test arrived green (1490f7b5) and a peer turned it red (6c153f5f)."""
    r = RC.find_turn(100, world(30, red_from=70))
    assert r.get("turn") == 70 and not r.get("arrived"), r


def test_plant_a_node_that_arrived_red_names_the_commit_that_added_it():
    r = RC.find_turn(100, world(50, red_from=50))
    assert r.get("turn") == 50 and r.get("arrived") is True, r
    assert "49:absent" in r["probes"], r


def test_plant_absence_is_recorded_as_absent_not_as_no_run():
    r = RC.find_turn(100, world(30, red_from=70))
    assert r["probes"][:3] == ["100:red", "0:absent", "50:green"], r
    assert not any(p.endswith("no run") for p in r["probes"]), r


def test_plant_a_hint_whose_parent_state_is_absent_is_re_proved():
    r = RC.find_turn(600, world(337, red_from=337), hint=337)
    assert r.get("turn") == 337 and r.get("hinted") and r.get("arrived") is True, r


def test_plant_absent_at_mid_states_reads_as_before_the_turn():
    """Every state before the add is absent, so bisection's mid probes land there too and move `lo`, never stop."""
    r = RC.find_turn(1000, world(900, red_from=950))
    assert r.get("turn") == 950, r


def test_twin_a_start_probe_that_cannot_run_is_still_unknown():
    r = RC.find_turn(100, lambda i: None if i == 0 else i >= 70)
    assert r.get("label") == RC.UNKNOWN and "window's start could not run" in r["why"], r


def test_plant_a_node_that_is_absent_at_the_head_is_unknown_never_env():
    r = RC.find_turn(100, lambda i: RC.ABSENT)
    assert r.get("label") == RC.UNKNOWN and "does not exist at the head" in r["why"], r


def test_twin_a_node_present_throughout_bisects_exactly_as_before():
    r = RC.find_turn(100, lambda i: i >= 70)
    assert r == {"turn": 70, "probes": ["100:red", "0:green", "50:green", "75:red", "62:green", "68:green",
                                        "71:red", "69:green", "70:red", "69:green", "70:red"]}, r


def test_twin_red_at_the_start_is_still_older_than_the_close():
    r = RC.find_turn(100, lambda i: True)
    assert r.get("label") == RC.UNKNOWN and "already red at the window's start" in r["why"], r


# ------------------------------------------------------------------ locate_test_red names the session
def events(n, who="A10", turn_session="A4"):
    return [RC.Event("code", f"{i:040x}", 1000 + i, turn_session if i == n - 1 else who) for i in range(n)]


def test_plant_locate_names_the_peer_that_turned_a_test_absent_at_the_start():
    ev = events(40)
    shas = ["base"] + [e.sha for e in ev]
    added, turn = 10, 40

    def probe(node, code, vault):
        i = shas.index(code)
        return RC.ABSENT if i < added else i >= turn
    c = RC.locate_test_red("tests/test_x.py::test_y", closer="A11", before=("base", "v0"), events=ev,
                           probe=probe, cluster_of=lambda s, t: None)
    assert c.label == RC.PEER and c.session == "A4" and c.commit == ev[-1].sha, c
    assert "arrived red" not in c.evidence, c


def test_plant_locate_says_when_the_node_arrived_red():
    ev = events(40, who="A10", turn_session="A10")
    shas = ["base"] + [e.sha for e in ev]

    def probe(node, code, vault):
        i = shas.index(code)
        return RC.ABSENT if i < 25 else True
    c = RC.locate_test_red("tests/test_x.py::test_y", closer="A11", before=("base", "v0"), events=ev,
                           probe=probe, cluster_of=lambda s, t: None)
    assert c.label == RC.PEER and c.commit == ev[24].sha, c
    assert "arrived red" in c.evidence, c


def test_plant_refinement_reads_an_absent_unselected_commit_as_before_the_turn():
    cands = [RC.Event("code", f"c{j}", 2000 + j, "A10" if j != 5 else "A4") for j in range(8)]
    e = cands[-1]

    def probe(node, code, vault):
        j = 0 if code == "p" else int(code[1:]) + 1
        return RC.ABSENT if j < 6 else True        # the commit after an absent state is where it arrived red
    found, probes, note, _ = RC.refine_code_turn("tests/test_x.py::test_y", "p", e, "v",
                                                 between=lambda a, b: cands, probe=probe)
    assert found is not None and found.sha == "c5", (found, probes, note)
    assert "refine 5:absent" in probes, probes


# ------------------------------------------------------------------ absence is read from the commit's own text
@pytest.mark.parametrize("node,text,absent", [
    ("tests/test_x.py::test_y", None, True),                               # file not in the commit
    ("tests/test_x.py::test_y", "def test_z():\n    pass\n", True),         # file there, function not yet
    ("tests/test_x.py::test_y", "def test_y():\n    pass\n", False),
    ("tests/test_x.py::test_y[a-1]", "def test_y(p):\n    pass\n", False),  # a parametrised id
    ("tests/test_x.py::TestK::test_y", "class TestK:\n    def test_y(self): pass\n", False),
    ("tests/test_x.py::TestK::test_y", "class TestJ:\n    def test_y(self): pass\n", True),
    ("tests/test_x.py::test_y", "test_y = make_case()\n", False),           # not a def, but named: never absent
    ("tests/test_x.py", "def test_y():\n    pass\n", False),                # a file node present
])
def test_plant_node_absent_in_reads_only_a_missing_name_as_absent(node, text, absent):
    assert RC.node_absent_in(node, text) is absent


def _git(cwd, *a):
    from adaptive_apex.governance import git_env
    env = git_env.scratch_env(cwd, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                              GIT_COMMITTER_EMAIL="t@t")
    subprocess.run(["git", "-C", str(cwd), *a], check=True, capture_output=True, env=env)
    return subprocess.run(["git", "-C", str(cwd), "rev-parse", "HEAD"], capture_output=True, text=True,
                          env=env).stdout.strip()


def test_plant_default_probe_reads_a_missing_file_as_absent_without_a_worktree(tmp_path, monkeypatch):
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import red_cause_probe as RP
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "a.txt").write_text("x\n")
    _git(repo, "add", "a.txt")
    c1 = _git(repo, "commit", "-q", "-m", "one")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_x.py").write_text("def test_y():\n    assert False\n")
    _git(repo, "add", "tests/test_x.py")
    c2 = _git(repo, "commit", "-q", "-m", "two")

    def no_worktree(*a, **k):
        raise AssertionError("an absent node needs no worktree")
    monkeypatch.setattr(HC, "HeadWorktree", no_worktree)
    probe = RP.default_probe(repo, tmp_path / "vault")
    assert probe("tests/test_x.py::test_y", c1, "v") == RC.ABSENT
    assert RP.node_absent_at(repo, c2, "tests/test_x.py::test_y") is False
    assert RP.node_absent_at(repo, c1, "tests/test_x.py::test_y") is True


def test_plant_a_parametrised_id_holding_a_double_colon_is_not_absent():
    """Break test F233#1, B2 (2026-12-21): 9 of 19,656 real node ids read absent at HEAD because a `::` INSIDE the
    `[...]` parameter id was split as a path separator (tests/test_cl1204_credential_law.py's PowerShell ids)."""
    text = "def test_plant_var_reveal_powershell(p):\n    pass\n"
    node = ("tests/test_cl1204_credential_law.py::test_plant_var_reveal_powershell"
            "[[Environment]::GetEnvironmentVariable('KRAKEN_API_KEY')]")
    assert RC.node_absent_in(node, text) is False
    assert RC.node_absent_in("tests/t.py::TestK::test_y[a::b]", "class TestK:\n    def test_y(self): pass\n") is False
