"""F118 / CL-550, CL-627: a harness's OWN scratch git, retried on a held file, and a gate's harness failure
read as HARNESS (`release_gates.HARNESS_ERROR_RC`, read ERROR), never a code RED.

The plants are REAL git on a REAL held file: holding `.git/index` open makes `git add` exit 128 with
"unable to write new index file" (measured 2026-11-17, research/R-CL550-627-scratch-git-retry.md section 2),
the same act as CL-627's `git add` 128. The hold is released by the injected `sleep`, so no test depends on
timing.
"""
from __future__ import annotations

import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import release_gates as RG

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture()
def repo():
    d = Path(tempfile.mkdtemp(prefix="c550_"))
    env = git_env.scratch_env(d, GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s",
                              GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")
    subprocess.run(["git", "init", "-q", "-b", "main", str(d)], env=env, check=True, capture_output=True)
    (d / "a.txt").write_text("a\n")
    subprocess.run(["git", "-C", str(d), "add", "a.txt"], env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", str(d), "commit", "-q", "-m", "a"], env=env, check=True, capture_output=True)
    (d / "a.txt").write_text("b\n")
    yield d, env
    shutil.rmtree(d, onerror=lambda f, p, e: (Path(p).chmod(0o666), f(p)))


class Hold:
    """`.git/index` held open the way an on-access scanner holds a fresh file; `release` is the sleep."""

    def __init__(self, d: Path, releases_after: int):
        self.fh = open(d / ".git" / "index", "rb")
        self.left, self.slept = releases_after, []

    def sleep(self, s):
        self.slept.append(s)
        self.left -= 1
        if self.left == 0:
            self.close()

    def close(self):
        if self.fh:
            self.fh.close()
            self.fh = None


def _add(d, env, **kw):
    return git_env.run_scratch(["git", "-C", str(d), "add", "a.txt"], text=True, env=env, **kw)


def test_plant_a_held_index_fails_a_plain_call_and_run_scratch_recovers(repo):
    d, env = repo
    h = Hold(d, releases_after=1)
    try:
        plain = subprocess.run(["git", "-C", str(d), "add", "a.txt"], capture_output=True, text=True, env=env)
        assert plain.returncode == 128 and git_env.is_transient(plain.stderr), plain.stderr   # the fault, real
        log = io.StringIO()
        r = _add(d, env, sleep=h.sleep, log=log)
    finally:
        h.close()
    assert r.returncode == 0
    assert h.slept == [git_env.SCRATCH_RETRY_DELAYS_S[0]]
    assert "SCRATCH GIT RETRY 1 of 4" in log.getvalue()                                    # never silent


def test_twin_an_unheld_repository_runs_once_and_logs_nothing(repo):
    d, env = repo
    slept, log = [], io.StringIO()
    r = _add(d, env, sleep=slept.append, log=log)
    assert r.returncode == 0 and slept == [] and log.getvalue() == ""


def test_a_hold_outlasting_every_retry_raises_transient_even_when_unchecked(repo):
    d, env = repo
    h = Hold(d, releases_after=99)
    try:
        with pytest.raises(git_env.ScratchGitError) as e:
            _add(d, env, check=False, sleep=h.sleep, log=io.StringIO())
    finally:
        h.close()
    assert e.value.transient and e.value.attempts == len(git_env.SCRATCH_RETRY_DELAYS_S) + 1
    assert isinstance(e.value, subprocess.CalledProcessError)        # old `except` clauses still catch it
    assert str(e.value).startswith("HARNESS: scratch git")


def test_a_failure_that_is_not_a_held_file_is_never_retried(repo):
    d, env = repo
    slept = []
    with pytest.raises(git_env.ScratchGitError) as e:
        git_env.run_scratch(["git", "-C", str(d), "rev-parse", "no-such-ref"], text=True, env=env,
                            sleep=slept.append, log=io.StringIO())
    assert slept == [] and e.value.attempts == 1 and not e.value.transient
    r = git_env.run_scratch(["git", "-C", str(d), "rev-parse", "no-such-ref"], check=False, text=True,
                            env=env, sleep=slept.append, log=io.StringIO())
    assert r.returncode != 0 and slept == []                          # unchecked and not transient: returned


def test_a_second_git_in_the_same_repository_is_not_retried(repo):
    """`index.lock': File exists` is differential (b), two processes in one scratch repository: a retry
    would hide it, so it is not a mark."""
    d, env = repo
    (d / ".git" / "index.lock").write_bytes(b"")
    slept = []
    with pytest.raises(git_env.ScratchGitError) as e:
        _add(d, env, sleep=slept.append, log=io.StringIO())
    assert "File exists" in e.value.stderr and slept == [] and not e.value.transient


def _gate(name):
    spec = importlib.util.spec_from_file_location(f"_c550_{name}", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: Each carried gate, and the function its `main` calls that drives the harness.
GATES = {"mc_cl368_nightly_backup": "run", "mc_f21_commit_route": "_main",
         "mc_f66_artifact_records": "arm_sim", "mc_git_promotion": "run"}


def _boom(exc):
    def f(*a, **k):
        raise exc
    return f


@pytest.mark.parametrize("name", sorted(GATES))
def test_each_gate_reads_a_spent_scratch_git_as_harness_never_red(name, monkeypatch, capsys):
    mod = _gate(name)
    monkeypatch.setattr(mod, GATES[name], _boom(git_env.ScratchGitError(
        128, ["git", "add", "-A"], "", "error: unable to write file x: Permission denied", 5, True)))
    monkeypatch.setattr(sys, "argv", [name])
    rc = mod.main() if name == "mc_f66_artifact_records" else mod.main([])
    out = capsys.readouterr().out
    assert rc == RG.HARNESS_ERROR_RC and "HARNESS: scratch git" in out      # the cause is printed
    assert RG.read_run({"rc": rc, "tail": out}) == RG.ERROR


@pytest.mark.parametrize("name", sorted(GATES))
def test_twin_the_code_under_tests_own_git_failure_is_not_converted(name, monkeypatch):
    """A plain CalledProcessError (the code under test's git, or any other) is never read as HARNESS."""
    mod = _gate(name)
    monkeypatch.setattr(mod, GATES[name], _boom(subprocess.CalledProcessError(128, ["git", "tag"])))
    monkeypatch.setattr(sys, "argv", [name])
    with pytest.raises(subprocess.CalledProcessError) as e:
        mod.main() if name == "mc_f66_artifact_records" else mod.main([])
    assert not isinstance(e.value, git_env.ScratchGitError)
