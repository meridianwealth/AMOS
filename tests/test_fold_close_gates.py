"""F118 / CL-421 (RULED by Hussain, ledger addendum 937): the fold's close
reruns the gates its changed paths select, at the fold's head and at its base.

RED on both sides is NAMED with the fault that owns it and never blocks; RED at
the head and GREEN at the base blocks the close as the fold's own regression.
G runs at `--close` only, and reads None ("not run", never a pass) elsewhere.
`research/R-CL421-fold-close-gates.md` carries the design; D1-D4 and P1-P3
below are its refutation thresholds and plants. Every git process goes through
`git_env` (CL-358).
"""
from __future__ import annotations

import subprocess
from types import SimpleNamespace

from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import release_gates as RG

G1, G2, G3 = "scripts/mc_one.py", "scripts/mc_two.py", "scripts/mc_three.py"
ROWS = {"CL-990": "| **CL-990** | `scripts/mc_two.py` reads a live store | ... |"}
A = SimpleNamespace(session="s1", handed_on="2026-10-28")


def _v(verdict, why=""):
    return {"verdict": verdict, "why": why}


def _check(head, base, selected=(G1, G2)):
    rng = {"commits": ["c2", "c1"], "changed": ["adaptive_apex/x.py"], "base": "b", "head": "h"}
    index = {g: {"adaptive_apex/x.py"} for g in selected}
    return HC.check_gates(A, range_f=lambda s, d: rng, index_f=lambda: index,
                          gates_f=lambda r, s, d: (head, base), rows_f=lambda: ROWS, on="2026-10-28")


def test_d1_gates_green_on_both_sides_pass():
    ok, why, d = _check({G1: _v(RG.GREEN), G2: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)})
    assert ok and d["green"] == [G1, G2] and not d["blocks"] and not d["named"], why


def test_d2_red_at_base_and_head_is_named_with_its_fault_and_never_blocks():
    ok, why, d = _check({G1: _v(RG.GREEN), G2: _v(RG.RED)}, {G1: _v(RG.GREEN), G2: _v(RG.RED)})
    assert ok and d["named"] == [f"{G2} (RED at base and head; CL-990)"], why


def test_d2_a_red_no_fault_row_names_is_said_so():
    ok, why, d = _check({G1: _v(RG.RED), G2: _v(RG.GREEN)}, {G1: _v(RG.TIMEOUT), G2: _v(RG.GREEN)})
    assert ok and "NO fault row names it" in d["named"][0]


def test_d3_red_at_head_and_green_at_base_blocks_as_the_folds_own_regression():
    ok, why, d = _check({G1: _v(RG.RED), G2: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)})
    assert not ok and d["blocks"] == [f"{G1}: RED at the fold's head, GREEN at its base"]
    assert "FOLD'S OWN regression" in why


def test_a_gate_new_in_the_fold_is_read_at_head_alone():
    absent = _v(RG.ERROR, "selected but absent from the release")
    ok, _, d = _check({G1: _v(RG.GREEN), G3: _v(RG.RED)}, {G1: _v(RG.GREEN), G3: absent},
                      selected=(G1, G3))
    assert not ok and d["blocks"] == [f"{G3}: RED at the fold's head, new in the fold at its base"]
    ok2, _, _ = _check({G1: _v(RG.GREEN), G3: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G3: absent},
                       selected=(G1, G3))
    assert ok2


def test_plant_p2_reading_one_side_twice_is_caught():
    """P2: an implementation that read the base side for both would pass a fold
    whose head broke a gate; the reading takes the two sides apart."""
    head, base = {G1: _v(RG.RED), G2: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)}
    assert _check(base, base)[0] and not _check(head, base)[0]


def test_plant_p3_a_selected_gate_missing_from_the_head_run_blocks():
    ok, _, d = _check({G1: _v(RG.GREEN)}, {G1: _v(RG.GREEN), G2: _v(RG.GREEN)})
    assert not ok and d["blocks"] == [f"{G2}: no result at the fold's head"]


def test_no_fold_commit_reads_false_and_no_selected_gate_reads_nothing_to_rerun():
    empty = {"commits": [], "changed": [], "base": None, "head": "h"}
    ok, why, _ = HC.check_gates(A, range_f=lambda s, d: empty, index_f=lambda: {},
                                gates_f=lambda *a: ({}, {}), rows_f=lambda: {})
    assert not ok and "no commit" in why
    rng = {"commits": ["c1"], "changed": ["README.md"], "base": "b", "head": "h"}
    ok, why, _ = HC.check_gates(A, range_f=lambda s, d: rng, index_f=lambda: {G1: {"adaptive_apex/x.py"}},
                                gates_f=lambda *a: ({}, {}), rows_f=lambda: {})
    assert ok and "nothing to rerun" in why


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          env=git_env.scratch_env(cwd), check=True).stdout


def test_the_folds_commits_are_read_by_the_commit_routes_session_trailer(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    for i, (who, path) in enumerate([("other", "a.py"), ("s1", "b.py"), ("other", "c.py"),
                                     ("s1", "d.py")]):
        (repo / path).write_text(f"{i}\n", encoding="utf-8")
        _git(repo, "add", path)
        _git(repo, "commit", "-q", "-m", f"c{i}\n\nCommit-Session: {who}")
    first = _git(repo, "rev-list", "--max-parents=0", "HEAD").strip()
    rng = HC.fold_range("s1", "2000-01-01", repo)
    assert rng["changed"] == ["b.py", "d.py"] and len(rng["commits"]) == 2
    assert rng["base"] == first, "the base is the first parent of the fold's OLDEST commit"


def test_d4_verify_never_runs_the_gates_unless_asked(tmp_path, monkeypatch):
    """The nightly and `--closed` call verify for every cluster: G reads None
    there and is not counted missing; `run_gates` is the --close flag's."""
    called = []
    monkeypatch.setattr(HC, "check_gates", lambda *a, **k: called.append(1) or (False, "x", {}))
    from adaptive_apex.governance import assignments as AS
    key = "F118-X"
    AS.hand(key, "s1", by="a", on="2026-10-28", rows=[], root=tmp_path)
    clusters = {key: SimpleNamespace(key=key, rows=(), files=("adaptive_apex/x.py",))}
    kw = dict(state=AS.load(tmp_path), clusters=clusters, open_rows=set(), ledger="",
              handoff_rows=[], known_cl=lambda i: False, is_commit_f=lambda t: False,
              is_ancestor_f=lambda t: False, head="h", run_tests=False)
    v = HC.verify(key, **kw)
    assert not called and "G" not in v["checks"] and set(v["checks"]) == set(HC.CHECKS)
    assert not any(m.startswith("G:") for m in v["missing"])
    assert "G" not in HC.CHECKS and HC.CLOSE_CHECKS == HC.CHECKS + ("G",)
    import inspect
    assert inspect.signature(HC.verify).parameters["run_gates"].default is False
    v = HC.verify(key, run_gates=True, **kw)
    assert called and v["checks"]["G"] == (False, "x") and "G: x" in v["missing"]
    assert list(v["checks"]) == list(HC.CLOSE_CHECKS)
