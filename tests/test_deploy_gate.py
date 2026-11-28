"""CL-244 (F22 third fold, 2026-10-16): a running loop is replaced only onto
committed code that passes the preflight; a start is never refused but an
uncommitted one keeps its patch.

Every test builds its own throwaway git repository under tmp_path; nothing
here reads or writes the estate's tree or its daemons.
"""
from __future__ import annotations

import json
import os
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import deploy_gate as dg

GOOD = "import os\n\ndef main():\n    sym = 1\n    return os.sep, sym\n"
# The two recorded crashes, as shapes: a name a function reads as a global
# the module never binds (`sym`, `worker_sender_changed`).
NAMEERROR = "import os\n\ndef main():\n    return os.sep, sym\n"


def _git(root, *a):
    subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True, env=git_env.scrubbed())


@pytest.fixture()
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "loop.py").write_text(GOOD, encoding="utf-8")
    (tmp_path / "lib.py").write_text("X = 1\n", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "c1")
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"],
                          capture_output=True, text=True, env=git_env.scrubbed()).stdout.strip()
    return tmp_path, head


RELS = ["scripts/loop.py", "lib.py"]


def test_a_half_finished_edit_defers_the_restart(repo):
    root, head = repo
    (root / "lib.py").write_text("X = (\n", encoding="utf-8")       # mid-edit
    d = dg.restart_decision(str(root), "creation", RELS, head)
    assert d.action == dg.DEFER and d.uncommitted == ["lib.py"]


def test_an_untracked_watched_file_also_defers(repo):
    root, head = repo
    (root / "new_mod.py").write_text("Y = 2\n", encoding="utf-8")
    d = dg.restart_decision(str(root), "creation", RELS + ["new_mod.py"], head)
    assert d.action == dg.DEFER and d.uncommitted == ["new_mod.py"]


def test_committed_clean_code_restarts(repo):
    root, head = repo
    (root / "lib.py").write_text("X = 2\n", encoding="utf-8")
    _git(root, "commit", "-qam", "c2")
    assert dg.restart_decision(str(root), "creation", RELS, head).action == dg.RESTART


def test_a_committed_new_unbound_global_refuses_the_replacement(repo):
    root, head = repo
    (root / "scripts" / "loop.py").write_text(NAMEERROR, encoding="utf-8")
    _git(root, "commit", "-qam", "broken")
    d = dg.restart_decision(str(root), "creation", RELS, head)
    assert d.action == dg.REFUSE
    assert d.new_findings == [{"file": "scripts/loop.py", "finding":
                               "name 'sym' read in main is bound nowhere in the module"}]


def test_a_committed_syntax_error_refuses_the_replacement(repo):
    root, head = repo
    (root / "lib.py").write_text("def f(:\n", encoding="utf-8")
    _git(root, "commit", "-qam", "broken")
    d = dg.restart_decision(str(root), "creation", RELS, head)
    assert d.action == dg.REFUSE and d.new_findings[0]["finding"].startswith("SyntaxError")


def test_a_finding_the_running_code_already_has_does_not_refuse(repo):
    """The estate's one HEAD finding (a guarded `in globals()` lookup) must
    not freeze the three loops whose closure holds it."""
    root, _ = repo
    (root / "scripts" / "loop.py").write_text(NAMEERROR, encoding="utf-8")
    _git(root, "commit", "-qam", "old finding")
    launch = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                            capture_output=True, text=True, env=git_env.scrubbed()).stdout.strip()
    (root / "lib.py").write_text("X = 3\n", encoding="utf-8")
    _git(root, "commit", "-qam", "unrelated")
    assert dg.restart_decision(str(root), "creation", RELS, launch).action == dg.RESTART


def test_outside_a_repository_the_gate_fails_open(tmp_path):
    (tmp_path / "lib.py").write_text("X = (\n", encoding="utf-8")
    assert dg.restart_decision(str(tmp_path), "creation", ["lib.py"], None).action == dg.NOT_JUDGED


def test_a_start_is_never_refused_and_an_uncommitted_one_keeps_its_patch(repo):
    root, _ = repo
    (root / "lib.py").write_text("X = 99\n", encoding="utf-8")
    d = dg.start_decision(str(root), "creation", RELS)
    assert d.action == dg.START_UNCOMMITTED and d.uncommitted == ["lib.py"]
    rel = dg.save_launch_patch(str(root), "creation", "abc123", d.uncommitted)
    body = (root / rel).read_text(encoding="utf-8")
    assert "+X = 99" in body and "-X = 1" in body
    assert dg.start_decision(str(root), "fabric", ["scripts/loop.py"]).action == dg.START


def test_a_deferral_is_recorded_once_not_every_ensure(repo):
    root, head = repo
    (root / "lib.py").write_text("X = (\n", encoding="utf-8")
    d = dg.restart_decision(str(root), "creation", RELS, head)
    assert dg.record(str(root), d, head=head, fp_running="a", fp_disk="b")
    assert not dg.record(str(root), d, head=head, fp_running="a", fp_disk="b")
    assert dg.record(str(root), d, head=head, fp_running="a", fp_disk="c")
    rows = [json.loads(l) for l in open(root / dg.DECISIONS, encoding="utf-8")]
    assert [r["action"] for r in rows] == [dg.DEFER, dg.DEFER] and rows[0]["uncommitted"] == ["lib.py"]


def test_the_guarded_globals_lookup_is_a_finding_of_the_static_reader():
    """Pins the reader's known false positive, measured on HEAD 2026-10-16
    (1 of 801 closure files): it is why only NEW findings refuse."""
    src = "def f():\n    return DECISION_TS if 'DECISION_TS' in globals() else 0\n"
    assert dg.static_findings(src, "m.py") == [
        "name 'DECISION_TS' read in f is bound nowhere in the module"]
    assert dg.static_findings("from x import *\ndef f():\n    return y\n", "m.py") == []


def _manager(root, monkeypatch):
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location(
        "daemon_manager_cl244", os.path.join(here, "scripts", "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    monkeypatch.setattr(dm, "PID_DIR", str(root / "data" / "daemon"))
    monkeypatch.setattr(dm, "ROOT", str(root))
    monkeypatch.setattr(dm, "_SHARED_WATCH", ())
    monkeypatch.setattr(dm, "_store_guard", lambda name, action: None)
    (root / "scripts" / "dummy_loop.py").write_text(
        "import time\nwhile True: time.sleep(0.2)\n", encoding="utf-8")
    _git(root, "add", "scripts/dummy_loop.py")
    _git(root, "commit", "-qm", "dummy loop")
    dm.LOOPS = {"dummy": (["scripts/dummy_loop.py"], "logs/dummy.log")}
    return dm


def test_ensure_keeps_the_running_loop_while_its_code_is_uncommitted(repo, monkeypatch):
    root, _ = repo
    dm = _manager(root, monkeypatch)
    try:
        dm.start("dummy")
        pid1 = dm._read_pid("dummy")["pid"]
        (root / "scripts" / "dummy_loop.py").write_text(
            "import time\nwhile True: time.sleep(0.3)  # half-finished\n", encoding="utf-8")
        dm.ensure()
        dm.ensure()
        assert dm._read_pid("dummy")["pid"] == pid1          # never replaced by WIP
        rows = [json.loads(l) for l in open(root / dg.DECISIONS, encoding="utf-8")]
        assert [r["action"] for r in rows] == [dg.START, dg.DEFER]   # one row per change
        _git(root, "commit", "-qam", "finished")
        dm.ensure()
        rec2 = dm._read_pid("dummy")
        assert rec2["pid"] != pid1 and dm._alive(rec2)      # committed: replaced
    finally:
        dm.stop("dummy")


def test_a_dead_loop_starts_onto_uncommitted_code_and_keeps_the_patch(repo, monkeypatch):
    root, _ = repo
    dm = _manager(root, monkeypatch)
    try:
        (root / "scripts" / "dummy_loop.py").write_text(
            "import time\nwhile True: time.sleep(0.25)  # wip\n", encoding="utf-8")
        dm.ensure()                                          # not running: always starts
        rec = dm._read_pid("dummy")
        assert dm._alive(rec) and rec["uncommitted"] == ["scripts/dummy_loop.py"]
        assert "# wip" in (root / rec["launch_patch"]).read_text(encoding="utf-8")
    finally:
        dm.stop("dummy")
