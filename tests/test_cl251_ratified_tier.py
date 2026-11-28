"""F73 — the wordings Hussain ratified on 2026-10-15 (ledger addendum 715).

R-CL251-1: a missing or unreadable global kill switch pages at P0 ONLY while a
live order runner holds the account lock, or on two consecutive bad alert
polls; otherwise at P1. R-CL230-3: a re-arm writes the JSON literal `true`;
the alert names the value it found.

The plants were run on HEAD 8521ccf before the build and failed there. The
three twins could not run there either: they exercise the account-lock probe
and the P1/P0 streak, which did not exist; they are twins of the new
mechanism (its quiet cases), and pass after.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.runtime import account_lock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _switch(root, body):
    os.makedirs(root / "data", exist_ok=True)
    p = root / "data" / "kill_switch.json"
    if body is None:
        p.unlink(missing_ok=True)
    else:
        p.write_text(body, encoding="utf-8")


def _tiers(cands):
    return sorted(c.tier for c in cands if c.key.startswith("kill_switch_unreadable:"))


def _poll(root):
    cands, _ = rules.evaluate(str(root), now=1.8e9, day="2026-10-15", daemon_alive={})
    return cands


# ---------------------------------------------------------------- plants ---

@pytest.mark.parametrize("body", [None, '{"enabled": "false"}', "[]"])
def test_plant_a_first_bad_poll_with_no_runner_pages_p1_not_p0(tmp_path, body):
    _switch(tmp_path, body)
    cands, _ = rules.kill_switch(str(tmp_path))
    assert _tiers(cands) == ["P1"]


def test_plant_the_second_consecutive_bad_poll_pages_p0(tmp_path):
    _switch(tmp_path, '{"enabled": 0}')
    assert _tiers(_poll(tmp_path)) == ["P1"]
    second = _poll(tmp_path)
    assert _tiers(second) == ["P0", "P1"]           # the P1 key stays open beside it
    p0 = [c for c in second if c.tier == "P0" and c.key.startswith("kill_switch_unreadable:")][0]
    assert p0.key.endswith(":P0") and "2 consecutive" in " ".join(p0.lines)


def test_plant_a_held_account_lock_makes_the_first_bad_poll_p0(tmp_path):
    _switch(tmp_path, None)
    lock_dir = tmp_path / "data" / "live" / "locks"
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, sys.argv[1]);"
         "from adaptive_apex.runtime.account_lock import AccountLock;"
         # held by a NAME: a temporary is collected, its handle closed and the
         # lock released before the probe runs (measured, the first draft)
         "lk = AccountLock('kraken', lock_dir=sys.argv[2]); lk.acquire('test');"
         "print('held', flush=True); sys.stdin.read()", REPO, str(lock_dir)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        assert account_lock.holders_elsewhere(str(lock_dir)) == ["kraken"]
        cands, _ = rules.kill_switch(str(tmp_path))
        assert _tiers(cands) == ["P0"]
        assert "kraken" in " ".join(cands[0].lines)
    finally:
        holder.stdin.close()
        holder.wait(timeout=20)


@pytest.mark.parametrize("body, shown", [
    ('{"enabled": "false"}', '"false"'), ('{"enabled": null}', "null"),
    ("[true]", "'[true]'"), ("{not json", "'{not json'"), ("", "''")])
def test_plant_the_alert_names_the_value_it_found(tmp_path, body, shown):
    _switch(tmp_path, body)
    cands, _ = rules.kill_switch(str(tmp_path))
    assert shown in cands[0].lines[0], cands[0].lines


# ----------------------------------------------------------------- twins ---

def test_twin_a_good_poll_resets_the_streak(tmp_path):
    _switch(tmp_path, None)
    _poll(tmp_path)
    _switch(tmp_path, '{"enabled": true}')
    assert _tiers(_poll(tmp_path)) == []
    _switch(tmp_path, None)
    assert _tiers(_poll(tmp_path)) == ["P1"]


def test_twin_a_written_trip_never_counts_toward_the_streak(tmp_path):
    _switch(tmp_path, json.dumps({"enabled": False, "tripped_by": "parity_defect"}))
    _poll(tmp_path)
    _poll(tmp_path)
    _switch(tmp_path, None)
    assert _tiers(_poll(tmp_path)) == ["P1"]


def test_twin_no_lock_files_means_no_runner_and_nothing_is_created(tmp_path):
    lock_dir = tmp_path / "locks"
    assert account_lock.holders_elsewhere(str(lock_dir)) == []
    lock_dir.mkdir()
    (lock_dir / "live-kraken.lock").write_bytes(b"")
    assert account_lock.holders_elsewhere(str(lock_dir)) == []
    assert sorted(os.listdir(lock_dir)) == ["live-kraken.lock"]


def test_plant_the_rearm_text_names_the_json_literal(tmp_path):
    _switch(tmp_path, None)
    from adaptive_apex.runtime.kill_switch import KillSwitch
    reason = KillSwitch(path=str(tmp_path / "data" / "kill_switch.json")).check()["reason"]
    assert '{"enabled": true}' in reason and "JSON literal" in reason
