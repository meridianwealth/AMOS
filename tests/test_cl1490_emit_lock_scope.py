"""CL-1490 (F120, 2026-12-22, session A6): the emit lock serialises the WRITE,
not the build, and only its owner lets it go.

The lock was built (C1, 2026-09-19) when an emit took about 3 s. It was held
across `build_l`, which now runs 16 to 141 s on the live stores
(`data/health/command_headroom/emit_times.jsonl`, 21 emits, 2026-12-21/22).
A waiter gave up after 3 s and emitted unlocked; any caller after 30 s
deleted the live holder's lock as stale; and the holder's release removed
whatever lock file was there, its own or another writer's.

Plants (RED on the code before the fix) and their twins (green on both):

  P1  the lock is NOT held while L is built (it was, for the whole build)
  P2  a writer's release leaves a lock another writer now holds
  P3  a lock whose holder process is gone is taken at once, not after 30 s
  P4  a build older than the L.json on disk is not written over it, and
      mints no seq (the fence: Kleppmann 2016's token check, with the
      build's own start time as the token)
  T1  a live holder's fresh lock is waited on, bounded, and never stolen
  T2  a build newer than the one on disk is written, with the next seq
  T3  a build at the SAME second as the one on disk is written (ties pass)
  T4  a stamp on disk later than the clock now reads (a step back) fences
      nothing

Research: research/R-CL1490-emit-lock-scope.md.
"""

import json
import os
import subprocess
import sys
import time

import pytest

from adaptive_apex.reporting import l_emitter


@pytest.fixture()
def charter(tmp_path, monkeypatch):
    root = tmp_path / "charter"
    (root / "contract").mkdir(parents=True)
    (root / "contract" / "l.schema.json").write_text(
        json.dumps({"contract_version": "9.9.9-test"}), encoding="utf-8")
    monkeypatch.setattr(l_emitter, "CHARTER_ROOT", str(root))
    monkeypatch.setattr(l_emitter, "_identity_gate", lambda obj, root: [])
    return root


def _state(charter):
    d = charter / "state"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _stub_build(at: str, seen: list = None, lock_path=None):
    """A build_l stand-in whose emitted_at is `at`; records whether the
    emit lock exists while it runs."""
    def build(root, now):
        if seen is not None:
            seen.append(os.path.exists(lock_path))
        return {"meta": {"contract_version": "9.9.9-test", "seq": None,
                         "emitted_at": at, "cadence_s": 3600}}
    return build


def _dead_pid() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait(timeout=60)
    return p.pid


# ------------------------------------------------------------------ plants

def test_plant_p1_the_lock_is_not_held_while_l_is_built(charter, monkeypatch):
    lock = _state(charter) / "emit.lock"
    seen: list = []
    monkeypatch.setattr(l_emitter, "build_l",
                        _stub_build("2026-12-22T10:00:00", seen, str(lock)))
    assert l_emitter.render_l(now=1.789e9) is True
    assert seen == [False], "the emit lock was held across build_l"
    assert not lock.exists()


def test_plant_p2_a_release_leaves_a_lock_another_writer_holds(tmp_path):
    d = str(tmp_path)
    mine = l_emitter._emit_lock_acquire(d, wait_s=0.2)
    assert mine and os.path.exists(mine)
    # another writer judged it stale and took it over: its own record
    os.remove(mine)
    with open(mine, "w", encoding="ascii") as fh:
        fh.write(f"{os.getpid() + 1} another-writer-token")
    l_emitter._emit_lock_release(mine)
    assert os.path.exists(mine), "the release removed another writer's lock"
    os.remove(mine)


def test_plant_p3_a_dead_holders_lock_is_taken_at_once(tmp_path):
    d = str(tmp_path)
    lock = os.path.join(d, "emit.lock")
    with open(lock, "w", encoding="ascii") as fh:
        fh.write(str(_dead_pid()))
    t = time.time()
    got = l_emitter._emit_lock_acquire(d, wait_s=0.3, stale_s=30)
    assert got == lock, "a lock whose holder is gone was not taken"
    assert time.time() - t < 0.3
    l_emitter._emit_lock_release(got)
    assert not os.path.exists(lock)


def test_plant_p4_an_older_build_is_not_written_over_a_newer_emit(charter, monkeypatch):
    st = _state(charter)
    newer = {"meta": {"contract_version": "9.9.9-test", "seq": 41,
                      "emitted_at": "2026-12-22T10:00:05"}}
    (st / "L.json").write_text(json.dumps(newer), encoding="utf-8")
    (st / "emit_seq.txt").write_text("41", encoding="utf-8")
    monkeypatch.setattr(l_emitter, "build_l", _stub_build("2026-12-22T10:00:00"))
    assert l_emitter.render_l(now=1.789e9) is False
    on_disk = json.loads((st / "L.json").read_text(encoding="utf-8"))
    assert on_disk["meta"]["seq"] == 41
    assert on_disk["meta"]["emitted_at"] == "2026-12-22T10:00:05"
    assert (st / "emit_seq.txt").read_text(encoding="utf-8") == "41", \
        "a seq was minted for a build that was not written"


# ------------------------------------------------------------------ twins

def test_twin_t1_a_live_holders_fresh_lock_is_waited_on_and_kept(tmp_path):
    d = str(tmp_path)
    lock = os.path.join(d, "emit.lock")
    with open(lock, "w", encoding="ascii") as fh:
        fh.write(f"{os.getpid()} live-holder-token")
    t = time.time()
    assert l_emitter._emit_lock_acquire(d, wait_s=0.3, stale_s=30) is None
    assert 0.25 <= time.time() - t < 3
    assert open(lock, encoding="ascii").read() == f"{os.getpid()} live-holder-token"
    os.remove(lock)


def test_twin_t2_a_newer_build_is_written_with_the_next_seq(charter, monkeypatch):
    st = _state(charter)
    older = {"meta": {"contract_version": "9.9.9-test", "seq": 41,
                      "emitted_at": "2026-12-22T09:59:00"}}
    (st / "L.json").write_text(json.dumps(older), encoding="utf-8")
    (st / "emit_seq.txt").write_text("41", encoding="utf-8")
    monkeypatch.setattr(l_emitter, "build_l", _stub_build("2026-12-22T10:00:00"))
    assert l_emitter.render_l(now=1.789e9) is True
    on_disk = json.loads((st / "L.json").read_text(encoding="utf-8"))
    assert on_disk["meta"]["seq"] == 42
    assert on_disk["meta"]["emitted_at"] == "2026-12-22T10:00:00"


def test_twin_t4_a_stamp_from_after_a_clock_step_back_fences_nothing(charter, monkeypatch):
    """Pre-mortem 1: the clock stepped back after the last emit, so the stamp
    on disk is later than the clock now reads. It must not fence every later
    emit until the clock catches up."""
    st = _state(charter)
    future = {"meta": {"contract_version": "9.9.9-test", "seq": 9,
                       "emitted_at": "2999-01-01T00:00:00"}}
    (st / "L.json").write_text(json.dumps(future), encoding="utf-8")
    (st / "emit_seq.txt").write_text("9", encoding="utf-8")
    monkeypatch.setattr(l_emitter, "build_l", _stub_build("2026-12-22T10:00:00"))
    assert l_emitter.render_l(now=1.789e9) is True
    assert json.loads((st / "L.json").read_text(encoding="utf-8"))["meta"]["seq"] == 10


def test_twin_t3_a_build_in_the_same_second_is_written(charter, monkeypatch):
    st = _state(charter)
    same = {"meta": {"contract_version": "9.9.9-test", "seq": 7,
                     "emitted_at": "2026-12-22T10:00:00"}}
    (st / "L.json").write_text(json.dumps(same), encoding="utf-8")
    (st / "emit_seq.txt").write_text("7", encoding="utf-8")
    monkeypatch.setattr(l_emitter, "build_l", _stub_build("2026-12-22T10:00:00"))
    assert l_emitter.render_l(now=1.789e9) is True
    assert json.loads((st / "L.json").read_text(encoding="utf-8"))["meta"]["seq"] == 8
