"""F22 `HARNESS-HYGIENE`, the four rows of 2026-11-11 (CL-546, CL-644,
CL-659, CL-661) — plants and twins, written before the fix and seen RED on
HEAD cfd9aad6 (research/R-F22-sixth-fold.md, its Plant-first section).

CL-546  the run room's tier line read an ABSENT paper registry, and an absent
        T2 status, as the count 0.
CL-644  `order_freshness` dropped the reason git could not answer, so a red
        caused by the machine (a process that could not start, a timeout)
        read as a wrong freshness verdict; and its git calls inherited the
        caller's GIT_* environment, so a GIT_DIR named the wrong repository.
CL-659  the store freeze held every store it served WHOLE in memory, plus a
        fresh decoded copy per open; and a text read through it kept the
        bytes' CRLF where the unfrozen read translates newlines.
CL-661  the pre-sample re-judge driver left its loop scratch in the temp
        folder after every run.
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys
import tempfile
import tracemalloc
import types

import pytest

from adaptive_apex.governance import git_env

REPO = pathlib.Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ CL-546

def _tier_root(tmp_path, registry_lines=None, t2=None):
    root = tmp_path / "estate"
    (root / "data" / "tester").mkdir(parents=True)
    if registry_lines is not None:
        (root / "data" / "tester" / "registry.jsonl").write_text(
            "".join(f'{{"n": {i}}}\n' for i in range(registry_lines)), encoding="utf-8")
    if t2 is not None:
        import json
        (root / "data" / "tester" / "t2_status.json").write_text(json.dumps(t2), encoding="utf-8")
    return str(root)


def test_cl546_plant_an_absent_registry_and_status_never_read_as_zero(tmp_path):
    from adaptive_apex.reporting.l_emitter import _tiers
    out = _tiers(_tier_root(tmp_path))
    s = out["survival"]
    assert "admitted 0" not in s and "holding at T1 0" not in s and "past T2 0" not in s, s
    assert "ABSENT" in s and "registry.jsonl" in s and "t2_status.json" in s, s


def test_cl546_twin_present_records_read_their_counts(tmp_path):
    from adaptive_apex.reporting.l_emitter import _tiers
    t2 = {"status": {"a": {"state": "HOLDING_AT_T1"}, "b": {"state": "PROMOTED"},
                     "c": {"state": "HOLDING_AT_T1"}}}
    s = _tiers(_tier_root(tmp_path, registry_lines=3, t2=t2))["survival"]
    assert s.startswith("admitted 3 · holding at T1 2 · promoted past T2 1"), s
    assert "ABSENT" not in s
    # an EMPTY registry is a true zero, not an absence
    s0 = _tiers(_tier_root(tmp_path / "z", registry_lines=0, t2={"status": {}}))["survival"]
    assert s0.startswith("admitted 0 · holding at T1 0 · promoted past T2 0"), s0


# ------------------------------------------------------------------ CL-644

def _git(repo, *args):
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True,
                          check=True, env=git_env.scrubbed()).stdout.strip()


def _repo(path):
    path.mkdir(parents=True)
    _git(path, "init", "-q")
    (path / "a.py").write_text("x = 1\n")
    _git(path, "add", "a.py")
    _git(path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "one")
    return path


def test_cl644_plant_a_git_that_cannot_start_names_its_reason(tmp_path, monkeypatch):
    import adaptive_apex.health.order_freshness as of
    repo = _repo(tmp_path / "r")
    old = of.head_commit(str(repo))

    def refused(*a, **k):
        raise OSError(22, "The paging file is too small for this operation to complete")
    monkeypatch.setattr(of.subprocess, "run", refused)
    head, why = of.head_reading(str(repo))
    assert head is None and "paging file" in why, why
    state, reason = of.freshness_of(old, ["a.py:1"], "f" * 7, str(repo))
    assert state == "UNMEASURED" and "paging file" in reason, reason


def test_cl644_plant_a_timeout_names_its_reason(tmp_path, monkeypatch):
    import adaptive_apex.health.order_freshness as of
    repo = _repo(tmp_path / "r")

    def slow(args, **k):
        raise subprocess.TimeoutExpired(args, k.get("timeout"))
    monkeypatch.setattr(of.subprocess, "run", slow)
    head, why = of.head_reading(str(repo))
    assert head is None and "timed out" in why, why


def test_cl644_plant_an_inherited_git_dir_never_names_another_repository(tmp_path, monkeypatch):
    import adaptive_apex.health.order_freshness as of
    mine = _repo(tmp_path / "mine")
    other = _repo(tmp_path / "other")
    (other / "a.py").write_text("x = 2\n")
    _git(other, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam", "two")
    want = _git(mine, "rev-parse", "--short", "HEAD")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))      # after conftest's scrub
    assert of.head_commit(str(mine)) == want


def test_cl644_twin_a_healthy_git_reads_head_with_no_reason(tmp_path):
    import adaptive_apex.health.order_freshness as of
    repo = _repo(tmp_path / "r")
    head, why = of.head_reading(str(repo))
    assert head == _git(repo, "rev-parse", "--short", "HEAD") and why == ""
    assert of.head_commit(str(repo)) == head


# ------------------------------------------------------------------ CL-659

@pytest.fixture()
def big_store(tmp_path, monkeypatch):
    import tests.frozen_stores as fs
    root = tmp_path / "data"
    root.mkdir()
    monkeypatch.setattr(fs, "DATA", str(root) + os.sep)
    f = root / "pool.jsonl"
    line = ('{"trial": "x", "pad": "' + "p" * 200 + '"}\n')
    with open(f, "w", encoding="utf-8", newline="") as fh:
        fh.write(line * (40_000_000 // len(line)))
    return fs, f


def test_cl659_plant_the_freeze_holds_no_store_whole_in_memory(big_store):
    fs, f = big_store
    size = f.stat().st_size
    tracemalloc.start()
    try:
        with fs.frozen_stores():
            for _ in range(3):                      # three openers, each reads one line
                with open(f, encoding="utf-8") as fh:
                    fh.readline()
            os.path.getsize(f)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    # the footprint is a constant of the copy chunk, never a share of the store
    assert peak < 4 * fs.CHUNK, f"the freeze held {peak:,} bytes for a {size:,}-byte store"


def test_cl659_plant_a_text_read_through_the_freeze_equals_the_unfrozen_read(tmp_path, monkeypatch):
    import tests.frozen_stores as fs
    root = tmp_path / "data"
    root.mkdir()
    monkeypatch.setattr(fs, "DATA", str(root) + os.sep)
    f = root / "crlf.jsonl"
    f.write_bytes(b'{"a": 1}\r\n{"b": 2}\r\n')
    plain = open(f, encoding="utf-8").read()
    with fs.frozen_stores():
        frozen = open(f, encoding="utf-8").read()
        frozen_lines = list(open(f, encoding="utf-8"))
    assert frozen == plain and frozen_lines == plain.splitlines(keepends=True)


def test_cl659_plant_the_freeze_leaves_no_snapshot_behind(big_store):
    fs, f = big_store
    with fs.frozen_stores() as fz:
        with open(f, "rb") as fh:
            fh.read(10)
        snap = fz.snapshot_dir
        assert snap and os.path.isdir(snap)
    assert not os.path.exists(snap)


def test_cl659_twin_a_store_grown_inside_the_freeze_still_reads_its_first_state(big_store):
    fs, f = big_store
    with fs.frozen_stores() as fz:
        first_size = os.path.getsize(f)
        with open(f, encoding="utf-8") as fh:
            head = fh.readline()
        with open(f, "a", encoding="utf-8", newline="") as fh:
            fh.write('{"late": 1}\n')
        assert os.path.getsize(f) == first_size
        with open(f, "rb") as fh:
            fh.seek(-12, 2)
            assert b"late" not in fh.read()
        with open(f, encoding="utf-8") as fh:
            assert fh.readline() == head
    assert fz.bypassed == []
    assert open(f, "rb").read().endswith(b'{"late": 1}\n')


# ------------------------------------------------------------------ CL-661

def _fake_loop(tmp_path):
    lb = types.ModuleType("fake_loop_background")
    lb.REPO = tmp_path / "estate"
    (lb.REPO / "data" / "loop_state").mkdir(parents=True)
    lb.POOL = str(lb.REPO / "data" / "trials" / "kc4_pool.jsonl")
    lb.PROGRESS = lb.REPO / "data" / "loop_state" / "bg_progress.jsonl"
    lb.mark = "the loop's own mark"
    return lb


def _driver():
    sys.path.insert(0, str(REPO / "scripts"))
    import run_presample_rejudge as drv
    return drv


def test_cl661_plant_a_run_leaves_no_scratch_behind(tmp_path, monkeypatch):
    drv = _driver()
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp))
    lb = _fake_loop(tmp_path)
    out = drv.run("2026-11-11", targets=[], pool=str(tmp_path / "pool.jsonl"),
                  passes=str(tmp_path / "p.jsonl"), failures=str(tmp_path / "f.jsonl"),
                  state_dir=str(tmp_path), progress=[], universe={}, lb=lb)
    assert out == []
    assert sorted(p.name for p in tmp.iterdir()) == [], "the driver left its scratch"


def test_cl661_plant_a_run_leaves_the_loop_module_as_it_found_it(tmp_path, monkeypatch):
    drv = _driver()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    lb = _fake_loop(tmp_path)
    before = (lb.POOL, lb.PROGRESS, lb.mark, getattr(lb, "_cg", None))
    drv.run("2026-11-11", targets=[], pool=str(tmp_path / "pool.jsonl"),
            passes=str(tmp_path / "p.jsonl"), failures=str(tmp_path / "f.jsonl"),
            state_dir=str(tmp_path), progress=[], universe={}, lb=lb)
    assert (lb.POOL, lb.PROGRESS, lb.mark, getattr(lb, "_cg", None)) == before


def test_cl661_twin_the_run_sandboxes_the_loop_while_it_runs(tmp_path, monkeypatch):
    """While the run is inside the loop, the loop's stores are in a scratch
    under the temp folder, never the estate's data folder (the property the
    scratch exists for, unchanged by its removal)."""
    drv = _driver()
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp))
    lb = _fake_loop(tmp_path)
    seen = {}
    real_read = drv.pr.decision_for

    def spy(t):
        seen["progress"] = pathlib.Path(lb.PROGRESS)
        seen["exists"] = seen["progress"].parent.is_dir()
        return types.SimpleNamespace(may_judge=False, reason="spy")
    monkeypatch.setattr(drv.pr, "decision_for", spy)
    t = {"skip": None, "instrument": "X", "family": "f", "block": None, "strategy_id": "S"}
    monkeypatch.setattr(drv, "_brief", lambda t: {"strategy_id": t["strategy_id"]})
    out = drv.run("2026-11-11", targets=[t], pool=str(tmp_path / "pool.jsonl"),
                  passes=str(tmp_path / "p.jsonl"), failures=str(tmp_path / "f.jsonl"),
                  state_dir=str(tmp_path), progress=[], universe={}, lb=lb)
    assert out[0]["result"] == "REFUSED"
    assert tmp in seen["progress"].parents and seen["exists"]
    assert real_read is not None
