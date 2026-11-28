"""F140 / CL-573: check G runs what its reading uses, for this cluster's commits, and keeps what it finished."""
from __future__ import annotations

import contextlib
import inspect
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import gate_slots as GS
from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import release_gates as RG


def _c(sha, message="", paths=(), day="2026-11-05"):
    return {"sha": sha, "message": message, "paths": list(paths), "day": day}


OTHER = {"cluster": "F2-OTHER", "rows": ["CL-20"], "closed_on": None}


def _keep(commits, others=(OTHER,), rows=("CL-10",), files=("mine.py",), cluster="F1-MINE"):
    return HC.own_commits(cluster, rows, files, commits, list(others))


def test_a_commit_naming_only_another_open_cluster_is_set_aside_and_named():
    keep, aside = _keep([_c("a", "F2 / CL-20: other work", ["z.py"])])
    assert keep == [] and aside == [{"commit": "a", "covered_by": "F2-OTHER"}]


@pytest.mark.parametrize("c", [
    _c("a", "F1 and F2: both", ["z.py"]),
    _c("a", "CL-10 and F2", ["z.py"]),
    _c("a", "F2 touches my file", ["mine.py"]),
    _c("a", "no cluster named", ["z.py"]),
    _c("a", "F999 is nobody's", ["z.py"]),
])
def test_anything_short_of_positive_evidence_stays(c):
    assert _keep([c])[0] == ["a"]


def test_a_cluster_closed_before_the_commit_answers_for_nothing():
    closed = {**OTHER, "closed_on": "2026-11-01"}
    assert _keep([_c("a", "F2 late fix", ["z.py"], day="2026-11-05")], others=[closed])[0] == ["a"]


def test_a_cluster_closed_on_or_after_the_commit_read_it():
    closed = {**OTHER, "closed_on": "2026-11-05"}
    assert _keep([_c("a", "F2 fix", ["z.py"], day="2026-11-05")], others=[closed])[0] == []


def test_a_name_inside_a_longer_word_is_not_a_cluster():
    assert _keep([_c("a", "see OF2 and F2x", ["z.py"])])[0] == ["a"]


def test_a_gate_green_at_the_head_runs_no_base_and_one_with_no_head_still_does():
    sel = {"gates": {"g1": ["m"], "g2": ["m"], "g3": ["m"], "g4": ["m"]}}
    head = {"g1": {"verdict": RG.GREEN}, "g2": {"verdict": RG.RED}, "g3": {"verdict": RG.TIMEOUT}}
    with contextlib.redirect_stdout(None):
        assert sorted(HC._base_selection(sel, head)["gates"]) == ["g2", "g3", "g4"]


def test_one_word_reverts_to_both_sides(monkeypatch):
    monkeypatch.setattr(HC, "BASE_RUNS", "all")
    sel = {"gates": {"g1": ["m"]}}
    assert HC._base_selection(sel, {"g1": {"verdict": RG.GREEN}}) is sel


def test_a_green_gate_reads_green_with_no_base_and_a_red_is_still_judged_against_its_base():
    head = {"g": {"verdict": RG.GREEN}, "r": {"verdict": RG.RED}}
    ok, _why, d = HC.read_fold_gates(["g", "r"], head, {"r": {"verdict": RG.RED}}, {}, {}, {})
    assert ok and d["green"] == ["g"] and d["named"]
    ok, _why, d = HC.read_fold_gates(["g", "r"], head, {"r": {"verdict": RG.GREEN}}, {}, {}, {})
    assert not ok and d["blocks"]


def test_run_gates_tells_each_result_as_it_is_known_and_a_broken_record_stops_nothing(tmp_path):
    (tmp_path / "scripts").mkdir()
    src = "import sys\ndef main():\n    return 1\nsys.exit(main())\n"
    (tmp_path / "scripts" / "mc_a.py").write_text(src, encoding="utf-8")
    sel = {"gates": {"scripts/mc_a.py": ["m"], "scripts/mc_absent.py": ["m"]}}
    told = []

    def on_result(g, res):
        told.append((g, res["verdict"]))
        raise ValueError("a broken record")

    with contextlib.redirect_stdout(None):
        out = RG.run_gates(tmp_path, sel, python="py", on="2026-11-06",
                           runner=lambda *a: {"rc": 0, "seconds": 1.0}, workers=1, on_result=on_result)
    assert out["scripts/mc_a.py"]["verdict"] == RG.GREEN
    assert sorted(told) == [("scripts/mc_a.py", RG.GREEN), ("scripts/mc_absent.py", RG.ERROR)]


def test_the_wait_line_default_is_unchanged_and_quiet_is_a_separate_bound():
    p = inspect.signature(GS.gate_slot).parameters
    assert p["line_every"].default == GS.WAIT_LINE_S == 60.0
    assert p["quiet_every"].default == GS.WAIT_QUIET_S > GS.WAIT_LINE_S


# ---- the range on a real repository ------------------------------------------------------------------------
def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True,
                          env=git_env.scratch_env(repo)).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q")
    _git(r, "config", "user.email", "t@example.invalid")
    _git(r, "config", "user.name", "t")

    def commit(path, message, session="s1"):
        (r / path).write_text(message, encoding="utf-8")
        _git(r, "add", path)
        _git(r, "commit", "-q", "-m", f"{message}\n\nCommit-Session: {session}")
        return _git(r, "rev-parse", "HEAD")

    return r, commit


def _assignment(cluster="F1-MINE", session="s1", rows=("CL-10",), close_only=False):
    return AS.Assignment(cluster=cluster, session=session, handed_on="2000-01-01", handed_by="t", rows=list(rows),
                         number=1, close_only=close_only)


class _C:
    files = ("mine.py",)


def _state(*others):
    return {o.cluster: [o] for o in others}


def _range(r, a=None, at=None, others=()):
    return HC.close_range(a or _assignment(), repo=r, at=at, state=_state(*others),
                          clusters={"F1-MINE": _C()})


def test_the_range_keeps_this_clusters_commits_and_moves_the_base_up_to_them(repo):
    r, commit = repo
    commit("seed.py", "seed", session="peer")
    first = commit("other.py", "F2 / CL-20: another cluster's work")
    parent = first
    mine = commit("mine.py", "F1 / CL-10: this cluster's work")
    rng = _range(r, others=[_assignment("F2-OTHER", rows=["CL-20"])])
    assert rng["commits"] == [mine] and rng["changed"] == ["mine.py"] and rng["base"] == parent
    assert rng["set_aside"] == [{"commit": first, "covered_by": "F2-OTHER"}]


def test_a_narrowing_that_would_leave_nothing_reads_the_whole_range(repo):
    r, commit = repo
    commit("seed.py", "seed", session="peer")
    only = commit("other.py", "F2: all of it")
    rng = _range(r, others=[_assignment("F2-OTHER", rows=["CL-20"])])
    assert rng["commits"] == [only] and "set_aside" not in rng


def test_a_close_only_hand_reads_the_whole_range(repo):
    r, commit = repo
    commit("seed.py", "seed", session="peer")
    a = commit("other.py", "F2: theirs")
    b = commit("mine.py", "F1: mine")
    rng = _range(r, a=_assignment(close_only=True), others=[_assignment("F2-OTHER", rows=["CL-20"])])
    assert rng["commits"] == [b, a]


def test_a_pin_holds_while_it_covers_the_fold_and_is_ignored_and_said_when_it_does_not(repo):
    r, commit = repo
    commit("seed.py", "seed", session="peer")
    mine = commit("mine.py", "F1: mine")
    newer = commit("peer.py", "a peer", session="peer")
    rng = _range(r, at=mine)
    assert rng["head"] == mine and rng["pinned"] == mine, "a peer's later commit does not move the pin"
    second = commit("mine.py", "F1: mine again")
    rng = _range(r, at=mine)
    assert second.startswith(rng["head"]) and "pin_ignored" in rng, "the fold moved past the pin: the newest head is read"
    assert newer != second
    rng = _range(r, at="0" * 40)
    assert second.startswith(rng["head"]) and "pin_ignored" in rng


def test_the_raised_cap_leaves_a_closes_other_gates_their_workers(tmp_path):
    """Ruled 2 to 4 on 2026-11-06 (dated note under addendum 984). The budgeted pool comes out of `WORKERS`, so at the
    new cap it must not take a close's plain gates down to one worker."""
    assert RG.BUDGETED_CONCURRENCY == 4 and RG.BUDGETED_PER_RUN == 2
    (tmp_path / "scripts").mkdir()
    src = "import sys\ndef main():\n    return 1\nsys.exit(main())\n"
    budgeted = sorted(RG.GATE_BUDGETS_S)[:4]
    names = budgeted + [f"scripts/mc_plain_{i}.py" for i in range(4)]
    for g in names:
        (tmp_path / g).write_text(src, encoding="utf-8")
    import threading
    import time
    lock, now, most = threading.Lock(), set(), {"plain": 0}

    def runner(argv, _cwd, _budget):
        with lock:
            now.add(argv[1])
            most["plain"] = max(most["plain"], sum(g not in budgeted for g in now))
        time.sleep(0.15)
        with lock:
            now.discard(argv[1])
        return {"rc": 0, "seconds": 0.15}

    with contextlib.redirect_stdout(None):
        RG.run_gates(tmp_path, {"gates": {g: ["m"] for g in names}}, python="py", on="2026-11-06", runner=runner,
                     slots=tmp_path / "slots")
    assert most["plain"] == RG.WORKERS - RG.BUDGETED_PER_RUN
