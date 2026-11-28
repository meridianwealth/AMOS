"""F140 / CL-609 and CL-610: a cause label names the commit that really turned a red, and a red the close's own
linked layout makes reads ENV. Every repository here is a temporary one."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import red_cause as RC

NODE = "tests/test_x.py::test_y"


def _code(n, who):
    return [RC.Event("code", f"k{i}", 100 + i, who[i]) for i in range(n)]


# ------------------------------------------------------------------ CL-610: the layout reads ENV
def test_a_red_only_the_linked_layout_makes_reads_ENV():
    ev = _code(4, ["S-A"] * 4)
    c = RC.locate_test_red(NODE, closer="S-ME", before=("k-", "v0"), events=ev, probe=lambda n, c, v: True,
                           cluster_of=lambda s, t: None, layout_probe=lambda n, c, v: False)
    assert c.label == RC.ENV and "layout" in c.evidence and c.probes == ["4:red", "4:unlinked green"]


def test_twin_without_the_unlinked_probe_the_same_red_reads_UNKNOWN():
    ev = _code(4, ["S-A"] * 4)
    c = RC.locate_test_red(NODE, closer="S-ME", before=("k-", "v0"), events=ev, probe=lambda n, c, v: True,
                           cluster_of=lambda s, t: None)
    assert c.label == RC.UNKNOWN and "already red" in c.evidence


def test_a_red_in_both_layouts_is_still_located():
    ev = _code(4, ["S-A", "S-B", "S-C", "S-D"])
    idx = {e.sha: i for i, e in enumerate(ev)}
    red = lambda n, c, v: idx.get(c, -1) >= 2                                               # noqa: E731
    c = RC.locate_test_red(NODE, closer="S-ME", before=("k-", "v0"), events=ev, probe=red,
                           cluster_of=lambda s, t: None, layout_probe=red)
    assert (c.label, c.commit, c.session) == (RC.PEER, "k2", "S-C")


# ------------------------------------------------------------------ CL-609: the true commit, or a hold
def _world(culprit, who, selected):
    full = _code(len(who), who)
    idx = {e.sha: i for i, e in enumerate(full)}
    pos = idx

    def between(a, b):
        return full[pos.get(a, -1) + 1:pos[b] + 1]
    return [full[i] for i in selected], (lambda n, c, v: idx.get(c, -1) >= culprit), between


def test_the_refinement_names_the_unselected_commit_that_turned_it():
    """CL-601's shape: the code commit is outside the test's selection and a later selected commit is not it."""
    ev, red, between = _world(3, ["S-A", "S-A", "S-A", "S-P", "S-ME", "S-ME"], [0, 1, 5])
    c = RC.locate_test_red(NODE, closer="S-ME", before=("k-", "v0"), events=ev, probe=red,
                           cluster_of=lambda s, t: "F-P" if s == "S-P" else None, between=between)
    assert (c.label, c.commit, c.session, c.cluster) == (RC.PEER, "k3", "S-P", "F-P")
    assert "refined from the selected commit k5" in c.evidence


def test_twin_without_refinement_the_label_names_the_wrong_session():
    ev, red, _between = _world(3, ["S-A", "S-A", "S-A", "S-P", "S-ME", "S-ME"], [0, 1, 5])
    c = RC.locate_test_red(NODE, closer="S-ME", before=("k-", "v0"), events=ev, probe=red,
                           cluster_of=lambda s, t: None)
    assert (c.label, c.commit) == (RC.OWN, "k5")             # the old reading: wrong, and confident


def test_a_refinement_over_its_budget_returns_no_commit_and_says_why():
    ev, red, between = _world(3, ["S-A", "S-A", "S-A", "S-P", "S-P", "S-P"], [0, 1, 5])
    found, probes, note, cands = RC.refine_code_turn(NODE, "k1", ev[-1], "v0", between=between, probe=red,
                                                     budget=0)
    assert found is None and probes == [] and "over the budget" in note and len(cands) == 4
    found, _p, _n, _c = RC.refine_code_turn(NODE, "k1", ev[-1], "v0", between=between, probe=red)
    assert found.sha == "k3"                                 # within REFINE_PROBES it refines


def test_an_unrefinable_turn_across_sessions_reads_UNKNOWN_with_its_candidates(monkeypatch):
    ev, red, between = _world(3, ["S-A", "S-A", "S-A", "S-P", "S-Q", "S-ME"], [0, 1, 5])
    real = RC.refine_code_turn
    monkeypatch.setattr(RC, "refine_code_turn",
                        lambda *a, **k: (None, [], "not refined: planted", list(between("k1", "k5"))))
    c = RC.locate_test_red(NODE, closer="S-ME", before=("k-", "v0"), events=ev, probe=red,
                           cluster_of=lambda s, t: None, between=between)
    assert c.label == RC.UNKNOWN and c.candidates == ["k2", "k3", "k4", "k5"] and c.commit is None
    monkeypatch.setattr(RC, "refine_code_turn", real)


def test_an_unrefinable_turn_by_one_session_names_that_session_and_no_commit(monkeypatch):
    ev, red, between = _world(3, ["S-A", "S-A", "S-P", "S-P", "S-P", "S-P"], [0, 1, 5])
    monkeypatch.setattr(RC, "refine_code_turn",
                        lambda *a, **k: (None, [], "not refined: planted", list(between("k1", "k5"))))
    c = RC.locate_test_red(NODE, closer="S-ME", before=("k-", "v0"), events=ev, probe=red,
                           cluster_of=lambda s, t: None, between=between)
    assert (c.label, c.session, c.commit) == (RC.PEER, "S-P", None) and len(c.candidates) == 4


# ------------------------------------------------------------------ the unlinked tree, for real
def _g(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env=git_env.scratch_env(repo))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_an_unlinked_head_worktree_checks_out_data_and_links_nothing(tmp_path, monkeypatch):
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import release as RL
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(k, raising=False)
    repo = tmp_path / "r"
    (repo / "data").mkdir(parents=True)
    _g(repo, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _g(repo, "config", k, v)
    (repo / "data" / "fixture.txt").write_text("tracked\n", encoding="utf-8", newline="\n")
    (repo / "a.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
    _g(repo, "add", ".")
    _g(repo, "commit", "-q", "-m", "one")
    with HC.HeadWorktree(repo, "HEAD", link=False) as wt:
        assert not RL._is_junction(wt / "data")
        assert (wt / "data" / "fixture.txt").read_text(encoding="utf-8") == "tracked\n"
    with HC.HeadWorktree(repo, "HEAD") as wt:
        assert RL._is_junction(wt / "data")
