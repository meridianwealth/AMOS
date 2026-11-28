"""F118 / CL-425 (ledger addendum 938): the release gate's simulation gates
run in a throwaway export that carries its commit's history.

Measured on r20261027-21e165f: 26 of the 72 RED gate readings were gates that
read repository history and found no `.git` in the export, each GREEN in a
private clone at the same commit on the same estate copy. The build carries
history into the THROWAWAY export only (`sealed_suite.carry_history`, CL-411's
carry through `git_env.private_clone`), never into the candidate release a loop
runs. Every git process goes through `git_env` (CL-358).
"""
from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

from adaptive_apex.governance import git_env

REPO = Path(__file__).resolve().parents[1]


def _git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          env=git_env.scratch_env(cwd), check=check)


def _scratch_repo(tmp_path):
    live = tmp_path / "live"
    live.mkdir()
    _git(live, "init", "-q")
    _git(live, "config", "user.email", "t@t")
    _git(live, "config", "user.name", "t")
    (live / "a.txt").write_text("one\n", encoding="utf-8")
    _git(live, "add", "-A")
    _git(live, "commit", "-q", "-m", "first")
    first = _git(live, "rev-parse", "HEAD").stdout.strip()
    (live / "a.txt").write_text("two\n", encoding="utf-8")
    _git(live, "commit", "-q", "-am", "second")
    second = _git(live, "rev-parse", "HEAD").stdout.strip()
    return live, first, second


def _export(live, commit, root):
    """A stand-in for `release.export`: the commit's files and no `.git`."""
    root.mkdir(parents=True)
    for rel in _git(live, "ls-tree", "-r", "--name-only", commit).stdout.splitlines():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=str(live),
                                     capture_output=True, env=git_env.scratch_env(live),
                                     check=True).stdout)


def _tool(monkeypatch, live, herm, head, *, carry=True):
    spec = importlib.util.spec_from_file_location("release_tool_cl425", REPO / "tools" / "release.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    monkeypatch.setattr(rt, "_compared_suite", lambda live, root, base, python, on: {
        "status": "PASS", "regressions": [], "collected": {"base": 0, "candidate": 0},
        "runs": {"candidate": {"exit": 0}}, "candidate_outcomes": {}})
    monkeypatch.setattr(rt.LR, "release_state", lambda l: {"current": "r-old"})
    monkeypatch.setattr(rt.LR, "stamp", lambda p: {"commit": "old" if "r-old" in str(p) else head})
    monkeypatch.setattr(rt, "_hermetic_release", lambda commit, on, with_artifacts=False: herm)
    if not carry:                                   # plant P1: the carry skipped
        from adaptive_apex.governance import sealed_suite as SS
        monkeypatch.setattr(SS, "carry_history", lambda *a, **k: None)
    from adaptive_apex.governance import release_gates as RG
    seen = {}

    def history_reading_gate(l, where, **k):
        """A gate that reads history: GREEN only where `git log` answers."""
        r = _git(where, "log", "-1", "--format=%H", check=False)
        seen.update(where=where, head=r.stdout.strip(), rc=r.returncode)
        return {"status": "PASS" if r.returncode == 0 else "FAIL"}
    monkeypatch.setattr(RG, "gate_release", history_reading_gate)
    return rt, seen


def test_a_history_reading_gate_reads_green_in_the_carried_export_at_its_own_commit(tmp_path, monkeypatch):
    live, first, second = _scratch_repo(tmp_path)
    herm = tmp_path / "herm" / "export"
    _export(live, first, herm)
    rt, seen = _tool(monkeypatch, live, herm, first)
    g = rt.gate(live, tmp_path / "candidate", python="py", run_tests=True)
    assert seen["rc"] == 0 and g["mc_gates"]["status"] == "PASS", seen
    assert seen["head"] == first, "plant P2: the carry is the COMMIT's history, never the live HEAD's"
    assert g["mc_gates"]["history"]["commit"] == first and g["mc_gates"]["history"]["clean"]
    assert _git(live, "rev-parse", "HEAD").stdout.strip() == second, "the live repository is untouched"


def test_plant_without_the_carry_the_same_gate_reads_red(tmp_path, monkeypatch):
    """Plant P1: the export with no `.git` is exactly the RED the build removes."""
    live, first, _ = _scratch_repo(tmp_path)
    herm = tmp_path / "herm" / "export"
    _export(live, first, herm)
    rt, seen = _tool(monkeypatch, live, herm, first, carry=False)
    g = rt.gate(live, tmp_path / "candidate", python="py", run_tests=True)
    assert seen["rc"] != 0 and g["mc_gates"]["status"] == "FAIL" and g["status"] == "FAIL"


def test_plant_the_candidate_release_is_never_given_a_git_dir(tmp_path, monkeypatch):
    """Plant P3: with no previous release the gates run in the candidate, and
    the candidate is what a loop runs - it gets no history, and none is recorded."""
    live, first, _ = _scratch_repo(tmp_path)
    cand = tmp_path / "candidate"
    _export(live, first, cand)
    rt, seen = _tool(monkeypatch, live, tmp_path / "unused", first)
    monkeypatch.setattr(rt.LR, "release_state", lambda l: {})
    monkeypatch.setattr(rt, "run_suite", lambda root, python: {"failed_names": [], "exit": 0})
    g = rt.gate(live, cand, python="py", run_tests=True)
    assert seen["where"] == cand and not (cand / ".git").exists()
    assert g["mc_gates"]["history"] is None


def test_a_carry_that_fails_is_recorded_and_the_gates_still_run(tmp_path, monkeypatch):
    """The carry can only remove a no-`.git` RED: a source that is not a
    repository records the error, and the gates run exactly as before."""
    not_a_repo = tmp_path / "nothing"
    not_a_repo.mkdir()
    herm = tmp_path / "herm" / "export"
    herm.mkdir(parents=True)
    rt, seen = _tool(monkeypatch, not_a_repo, herm, "0" * 40)
    g = rt.gate(not_a_repo, tmp_path / "candidate", python="py", run_tests=True)
    assert "error" in g["mc_gates"]["history"] and seen["where"] == herm
