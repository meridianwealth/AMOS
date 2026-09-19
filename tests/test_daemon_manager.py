"""Exhaustive lifecycle transitions for daemon_manager (R-DAEMON V-gate).
A short-lived dummy 'loop' stands in for a real one; every transition and
each break-test case (single-instance, stale-code, PID-reuse) is checked.
"""
import importlib.util
import json
import os
import sys
import time

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "daemon_manager", os.path.join(HERE, "scripts", "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    # redirect state to a temp dir and register a dummy long-lived loop
    monkeypatch.setattr(dm, "PID_DIR", str(tmp_path / "daemon"))
    monkeypatch.setattr(dm, "ROOT", str(tmp_path))
    # a dummy 'loop': python that sleeps, so it stays alive like --continuous
    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts" / "dummy_loop.py").write_text(
        "import time\nwhile True: time.sleep(0.2)\n", encoding="utf-8")
    (tmp_path / "logs").mkdir(exist_ok=True)
    dm.LOOPS = {"dummy": (["scripts/dummy_loop.py"], "logs/dummy.log")}
    monkeypatch.setattr(dm, "_head_commit", lambda: "commitAAAA")
    return dm


def test_start_running_restart_stop_cycle(tmp_path, monkeypatch):
    dm = _load(tmp_path, monkeypatch)
    try:
        assert "STARTED" in dm.start("dummy")
        rec = dm._read_pid("dummy")
        assert rec and dm._alive(rec)                 # running
        # single instance: a second start is refused
        assert "already running" in dm.start("dummy")
        pid1 = rec["pid"]
        # restart yields a NEW pid, still on current code
        dm.restart("dummy")
        rec2 = dm._read_pid("dummy")
        assert rec2["pid"] != pid1 and dm._alive(rec2)
    finally:
        assert "stopped" in dm.stop("dummy")
    assert dm._read_pid("dummy") is None              # gone
    time.sleep(0.5)


def test_stale_code_is_flagged(tmp_path, monkeypatch, capsys):
    dm = _load(tmp_path, monkeypatch)
    try:
        dm.start("dummy")
        # HEAD moves on: the running daemon is now stale code
        monkeypatch.setattr(dm, "_head_commit", lambda: "commitBBBB")
        rc = dm.status()
        out = capsys.readouterr().out
        assert "STALE COMMIT" in out and rc == 1
    finally:
        dm.stop("dummy")


def test_pid_reuse_is_not_alive(tmp_path, monkeypatch):
    """A PID file whose create_time mismatches the live PID's create_time
    must read NOT alive — the reused-PID lie."""
    dm = _load(tmp_path, monkeypatch)
    try:
        dm.start("dummy")
        rec = dm._read_pid("dummy")
        assert dm._alive(rec)
        # forge a record: same pid, but a create_time from long ago
        forged = dict(rec, create_time=(rec.get("create_time") or 0) - 10_000)
        assert dm._alive(forged) is False
    finally:
        dm.stop("dummy")


def test_stopped_pidfile_points_at_dead_process(tmp_path, monkeypatch):
    dm = _load(tmp_path, monkeypatch)
    dm.start("dummy")
    rec = dm._read_pid("dummy")
    dm._kill(rec["pid"])
    time.sleep(1.0)
    # the record still exists but the process is dead -> not alive
    assert dm._alive(dm._read_pid("dummy")) is False
    # ensure() brings it back on current code
    dm.ensure()
    try:
        assert dm._alive(dm._read_pid("dummy"))
    finally:
        dm.stop("dummy")


def test_ensure_is_idempotent(tmp_path, monkeypatch):
    dm = _load(tmp_path, monkeypatch)
    try:
        dm.ensure()
        rec1 = dm._read_pid("dummy")
        dm.ensure()                                   # second call: no dup
        rec2 = dm._read_pid("dummy")
        assert rec1["pid"] == rec2["pid"]
    finally:
        dm.stop("dummy")


def test_ensure_auto_restarts_on_source_change(tmp_path, monkeypatch):
    """The change-monitor: a running loop whose watched source changed is
    auto-restarted by ensure(); an unchanged one is skipped (no churn)."""
    dm = _load(tmp_path, monkeypatch)
    # watch the dummy loop's own script; edit it -> fingerprint changes
    monkeypatch.setattr(dm, "_SHARED_WATCH", ())
    try:
        dm.start("dummy")
        pid1 = dm._read_pid("dummy")["pid"]
        # unchanged -> ensure skips (same pid)
        dm.ensure()
        assert dm._read_pid("dummy")["pid"] == pid1
        # edit the watched source -> ensure must restart (new pid)
        (tmp_path / "scripts" / "dummy_loop.py").write_text(
            "import time\nwhile True: time.sleep(0.3)  # edited\n",
            encoding="utf-8")
        dm.ensure()
        rec2 = dm._read_pid("dummy")
        assert rec2["pid"] != pid1 and dm._alive(rec2)
    finally:
        dm.stop("dummy")



# ---- item 6 (addendum 305): the watch set is derived from the import closure

def test_6_watch_includes_an_imported_module_and_restarts_when_it_changes(
        tmp_path, monkeypatch):
    dm = _load(tmp_path, monkeypatch)
    monkeypatch.setattr(dm, "_SHARED_WATCH", ())
    # the dummy loop imports a first-party module under the (temp) ROOT
    (tmp_path / "adaptive_apex" / "hot").mkdir(parents=True)
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "hot" / "__init__.py").write_text("")
    (tmp_path / "adaptive_apex" / "hot" / "mod.py").write_text("V = 1\n")
    (tmp_path / "scripts" / "dummy_loop.py").write_text(
        "import sys, time\nsys.path.insert(0, %r)\n"
        "from adaptive_apex.hot import mod\nwhile True: time.sleep(0.2)\n"
        % str(tmp_path), encoding="utf-8")
    assert "adaptive_apex/hot/mod.py" in dm._watched("dummy")
    try:
        dm.start("dummy")
        pid1 = dm._read_pid("dummy")["pid"]
        dm.ensure()
        assert dm._read_pid("dummy")["pid"] == pid1        # unchanged: no churn
        (tmp_path / "adaptive_apex" / "hot" / "mod.py").write_text("V = 2\n")
        dm.ensure()
        assert dm._read_pid("dummy")["pid"] != pid1        # imported module changed
    finally:
        dm.stop("dummy")


def test_6_the_hand_list_is_never_lost_by_derivation(tmp_path, monkeypatch):
    dm = _load(tmp_path, monkeypatch)
    monkeypatch.setattr(dm, "_SHARED_WATCH", ("shared/x.py",))
    w = dm._watched("dummy")
    assert w[0] == "scripts/dummy_loop.py" and "shared/x.py" in w


def test_the_ghost_walker_recognises_every_managed_loop_script():
    """2026-09-19: a stale loop_executor.py ran beside the managed one for
    hours because the stray pattern named only the three loops. Every
    script in LOOPS must be in the pattern, so a ghost of any of them is
    cleared by the next ensure."""
    import os
    import re
    import scripts.daemon_manager as dm
    src = open(dm.__file__, encoding="utf-8").read()
    m = re.search(r"-match \"\s*\n?\s*\"'([^']+)' \}", src)
    assert m, "the stray pattern is not where the walker keeps it"
    pattern = m.group(1)
    for name, (argv, _log) in dm.LOOPS.items():
        base = os.path.basename(argv[0]).replace(".", "\\\\.")   # as the SOURCE spells it
        assert base in pattern, f"{name}: {base} missing from the ghost pattern"
