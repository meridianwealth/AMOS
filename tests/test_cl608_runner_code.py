"""F140 / CL-608: the close queue's runner picks up its own new code safely, by the standing loops' own rule
(`deploy_gate.restart_decision`): onto committed code only, preflight clean, make before break. Every store and
repository here is a temporary one."""
from __future__ import annotations

import subprocess
import sys
import types
from pathlib import Path

import pytest

from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import deploy_gate as DG
from adaptive_apex.governance import git_env
from tools import close_queue as TCQ


def _g(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env=git_env.scratch_env(repo))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(k, raising=False)
    r = tmp_path / "r"
    (r / "pkg").mkdir(parents=True)
    _g(r, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _g(r, "config", k, v)
    (r / "pkg" / "a.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
    _g(r, "add", ".")
    _g(r, "commit", "-q", "-m", "one")
    return r


def _mods(root, *rels):
    return {rel: types.SimpleNamespace(__file__=str(root / rel)) for rel in rels}


def test_the_watch_takes_a_lazily_loaded_module_as_the_bytes_it_had_when_first_seen(repo):
    known = TCQ.watch(repo, {}, _mods(repo))
    assert "pkg/a.py" not in known
    known = TCQ.watch(repo, known, _mods(repo, "pkg/a.py"))
    first = known["pkg/a.py"]
    (repo / "pkg" / "a.py").write_text("X = 2\n", encoding="utf-8", newline="\n")
    assert TCQ.watch(repo, known, _mods(repo, "pkg/a.py"))["pkg/a.py"] == first


def test_unchanged_code_asks_nothing(repo):
    known = TCQ.watch(repo, {}, _mods(repo, "pkg/a.py"))
    assert TCQ.code_decision(repo, known, None, record=False) is None


def test_an_uncommitted_change_is_deferred_and_the_loaded_code_is_kept(repo):
    known = TCQ.watch(repo, {}, _mods(repo, "pkg/a.py"))
    (repo / "pkg" / "a.py").write_text("X = 2\n", encoding="utf-8", newline="\n")
    d = TCQ.code_decision(repo, known, _g(repo, "rev-parse", "HEAD"), record=False)
    assert d.action == DG.DEFER and d.uncommitted == ["pkg/a.py"]


def test_a_committed_clean_change_restarts(repo):
    launch = _g(repo, "rev-parse", "HEAD")
    known = TCQ.watch(repo, {}, _mods(repo, "pkg/a.py"))
    (repo / "pkg" / "a.py").write_text("X = 2\n", encoding="utf-8", newline="\n")
    _g(repo, "commit", "-qam", "two")
    assert TCQ.code_decision(repo, known, launch, record=False).action == DG.RESTART


def test_a_committed_change_that_fails_the_preflight_is_refused(repo):
    launch = _g(repo, "rev-parse", "HEAD")
    known = TCQ.watch(repo, {}, _mods(repo, "pkg/a.py"))
    (repo / "pkg" / "a.py").write_text("def f():\n    return undefined_name\n", encoding="utf-8", newline="\n")
    _g(repo, "commit", "-qam", "two")
    assert TCQ.code_decision(repo, known, launch, record=False).action == DG.REFUSE


def test_a_restart_hands_over_the_lock_and_leaves_the_running_close_on_the_record(tmp_path, monkeypatch):
    path = tmp_path / CQ.RECORD_REL
    CQ.write(path, {"event": "submitted", "id": "F1-x-1", "cluster": "F1-X", "session": "S", "at_head": None,
                    "t": "2026-11-10T00:00:00Z"})
    child_code = "import time; time.sleep(30)"
    calls = []
    monkeypatch.setattr(TCQ, "code_decision",
                        lambda *a, **k: DG.Decision(DG.RESTART, TCQ.RUNNER_LOOP, note="planted"))

    def successor(live):
        fh = TCQ._try_runner_lock(Path(live))      # the lock must be free for the successor
        calls.append(fh is not None)
        if fh is not None:
            fh.close()
    try:
        assert TCQ.run_runner(tmp_path, poll=0, argv_for=lambda j: [sys.executable, "-c", child_code],
                              successor=successor) == 0
        j = CQ.fold(CQ.read(path))["F1-x-1"]
        assert calls == [True] and j.state == CQ.RUNNING and j.outcome is None
    finally:
        j = CQ.fold(CQ.read(path))["F1-x-1"]
        if j.pid:
            subprocess.run(["taskkill", "/PID", str(j.pid), "/F"], capture_output=True)


def test_twin_without_the_watch_the_runner_keeps_its_code(tmp_path, monkeypatch):
    path = tmp_path / CQ.RECORD_REL
    CQ.write(path, {"event": "submitted", "id": "F1-x-1", "cluster": "F1-X", "session": "S", "at_head": None,
                    "t": "2026-11-10T00:00:00Z"})
    monkeypatch.setattr(TCQ, "code_decision", lambda *a, **k: pytest.fail("asked with the watch off"))
    code = "print('HANDOFF CHECK F1: PASS'); print('CLOSED F1-X (s, d); the nightly re-verifies it')"
    assert TCQ.run_runner(tmp_path, poll=0.05, argv_for=lambda j: [sys.executable, "-c", code],
                          watch_code=False) == 0
    assert CQ.fold(CQ.read(path))["F1-x-1"].outcome == CQ.CLOSED


def test_the_runner_is_launched_from_the_main_tree_not_the_calling_tree(tmp_path, monkeypatch):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "close_queue.py").write_text("# main tree copy\n", encoding="utf-8")
    CQ.write(tmp_path / CQ.RECORD_REL, {"event": "submitted", "id": "F1-x-1", "cluster": "F1-X", "session": "S",
                                        "at_head": None, "t": "2026-11-10T00:00:00Z"})
    got = []
    monkeypatch.setattr(TCQ, "launch", lambda home, script: got.append((Path(home), Path(script))))
    assert TCQ.ensure_runner(tmp_path) is True
    assert got == [(tmp_path, tmp_path / "tools" / "close_queue.py")]
