"""CL-723 (F34, session A5, 2026-11-16): HC.store_liveness can be told a
store was retired ON PURPOSE, takes the retirement only once the code that
stops the writer is live, and names a retired store that is still written.

Research note: research/R-CL723-store-retirement.md. RED plant:
`test_a_retired_store_in_force_is_not_named_stalled_and_is_counted` (fails on
051f5e7e: no retirement record exists). GREEN twin:
`test_the_same_store_not_retired_is_still_named_stalled`.
"""
from __future__ import annotations

import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from adaptive_apex.health import store_liveness as sl

REPO = Path(__file__).resolve().parents[1]
DAY = 86400.0
T0 = 1.79e9
#: a store NOT on the shipped record, so the twin asks exactly what HEAD asked
STORE = "data/loop_state/a_stopped_store.json"


def _day(t: float) -> str:
    return datetime.fromtimestamp(t, tz=timezone.utc).date().isoformat()


def _touch(root: Path, rel: str, night: int, age=None):
    # the spacing varies a little night to night, as a real writer's does
    # (test_health_alive_spacing.py's own pattern)
    age = 0.1 + 0.1 * (night % 2) if age is None else age
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("{}", encoding="utf-8")
    t = T0 + night * DAY - age * DAY
    os.utime(p, (t, t))


def _ask(root: Path, night: int, **kw):
    return sl.store_liveness_receipt(f"n{night}", T0 + night * DAY,
                                     root=str(root),
                                     health_root=str(root / "health_state"), **kw)


def _ret():
    return {STORE: sl.Retirement(by="c0ffee", basis="a test ruling", reason="kept")}


def _learn_then_stop(tmp_path, **kw):
    """Eight nights written daily (a deadline is learned), then four silent."""
    for night in range(8):
        _touch(tmp_path, STORE, night)
        receipt, late = _ask(tmp_path, night, **kw)
    assert receipt.outcome == "GREEN", receipt.detail
    for night in range(8, 12):
        receipt, late = _ask(tmp_path, night, **kw)
    return receipt, late


def test_a_retired_store_in_force_is_not_named_stalled_and_is_counted(tmp_path):
    # RED plant: in force from the day of the last write (night 7)
    since = _day(T0 + 7 * DAY)
    for night in range(8):
        _touch(tmp_path, STORE, night)
        receipt, _ = _ask(tmp_path, night)
    assert receipt.outcome == "GREEN", receipt.detail   # judged: a deadline exists
    for night in range(8, 12):
        receipt, late = _ask(tmp_path, night, retired=_ret(),
                             in_force=lambda by: since)
    assert late == []
    assert receipt.outcome != "AMBER", receipt.detail
    assert "1 retired on record, not judged" in receipt.inputs_note


def test_the_same_store_not_retired_is_still_named_stalled(tmp_path):
    # GREEN twin: the same path and history, no retirement: named, as before.
    # It passes no CL-723 argument, so it runs unchanged on HEAD.
    receipt, late = _learn_then_stop(tmp_path)
    assert receipt.outcome == "AMBER"
    assert [s["store"] for s in late] == [STORE]
    assert "retired" not in receipt.inputs_note


def test_a_retirement_no_adopted_release_carries_is_pending_and_judged(tmp_path):
    receipt, late = _learn_then_stop(tmp_path, retired=_ret(),
                                     in_force=lambda by: None)
    assert receipt.outcome == "AMBER"
    assert [s["store"] for s in late] == [STORE]
    assert "1 retired on record but not yet in force" in receipt.inputs_note


def test_a_retired_store_written_after_its_retirement_took_force_is_named(tmp_path):
    since = _day(T0 + 2 * DAY)
    for night in range(8):
        _touch(tmp_path, STORE, night)
        receipt, late = _ask(tmp_path, night, retired=_ret(),
                             in_force=lambda by: since)
    assert receipt.outcome == "AMBER"
    assert "retired store(s) still written" in receipt.detail
    assert "its writer has not stopped" in receipt.detail
    assert late and late[0]["retired_but_written"] and late[0]["store"] == STORE


def test_a_write_on_the_day_the_retirement_took_force_is_not_a_contradiction(tmp_path):
    # the adopting release restarts the loops that day: a write on it may be
    # the old code's last
    _touch(tmp_path, STORE, 0)
    receipt, late = _ask(tmp_path, 0, retired=_ret(),
                         in_force=lambda by: _day(T0 - 0.1 * DAY))
    assert late == [] and receipt.outcome != "AMBER"


def test_the_retirement_clock_is_asked_once_per_commit(tmp_path):
    other = "data/loop_state/bg_regime_dials.json"
    _touch(tmp_path, STORE, 0)
    _touch(tmp_path, other, 0)
    asked = []
    ret = {STORE: _ret()[STORE], other: _ret()[STORE]}
    _ask(tmp_path, 0, retired=ret, in_force=lambda by: asked.append(by))
    assert asked == ["c0ffee"]


def test_in_force_is_the_first_adoption_whose_commit_carries_the_retiring_one(monkeypatch):
    from adaptive_apex.governance import live_root as LR
    hist = [{"on": "2026-11-20", "act": "adopt", "commit": "bbb"},
            {"on": "2026-10-19", "act": "adopt", "commit": "aaa"},
            {"on": "2026-11-21", "act": "rollback", "commit": "ccc"},
            {"on": "2026-11-25", "act": "adopt", "commit": "ddd"}]
    monkeypatch.setattr(LR, "release_state", lambda live: {"history": hist})
    carries = {"bbb", "ddd"}
    monkeypatch.setattr(sl, "_git_ok", lambda live, *a: a[-1] in carries)
    assert sl.in_force_from("x", live="L") == "2026-11-20"
    carries.clear()
    assert sl.in_force_from("x", live="L") is None
    monkeypatch.setattr(LR, "release_state", lambda live: {"history": []})
    assert sl.in_force_from("x", live="L") is None


def test_an_unreadable_release_record_keeps_the_store_judged(monkeypatch):
    from adaptive_apex.governance import live_root as LR

    def boom(live):
        raise OSError("no state")
    monkeypatch.setattr(LR, "release_state", boom)
    assert sl.in_force_from("x", live="L") is None


def test_every_retirement_names_a_commit_git_knows_and_a_basis(tmp_path):
    for rel, r in sl.RETIRED.items():
        assert r.basis.strip() and r.reason.strip(), rel
        ok = subprocess.run(["git", "-C", str(REPO), "cat-file", "-e",
                             f"{r.by}^{{commit}}"], capture_output=True)
        assert ok.returncode == 0, f"{rel}: {r.by} is not a commit git knows"


def test_every_retired_path_is_a_store_the_census_would_key(tmp_path):
    for rel in sl.RETIRED:
        _touch(tmp_path, rel, 0)
    keys = {k[len(sl.STAGE_PREFIX):] for k in sl.stores(str(tmp_path))}
    assert set(sl.RETIRED) <= keys
