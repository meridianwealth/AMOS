"""F73 / CL-230 — what the kill switch reads when its file is missing or is
not a switch.

Ruled by Hussain 2026-10-14 ("recommendation ratified", dated note under
ledger addendum 665): a missing GLOBAL file reads trading STOPPED, the same as
a corrupted file; a person re-arms it by writing the file enabled; a missing
SCOPED file keeps meaning never fired. Self-resolved with it, PROVISIONAL until
his confirm (research/R-CL230-kill-switch-missing-file.md §6): R-CL230-2, a
file that parses but is not a JSON object is CORRUPTED, never a raise; and
R-CL230-3, an `enabled` value that is not a JSON boolean is CORRUPTED, never
coerced by truthiness.

The plants were run on HEAD 4a86d82 before the fix and failed there; the twins
passed there and still pass.
"""
from __future__ import annotations

import json

import pytest

from adaptive_apex.runtime.kill_switch import KillSwitch

SCOPED = (("INSTRUMENT", "BTC-USD"), ("VENUE", "kraken"), ("STRATEGY", "v1"))


def _halts(result: dict) -> bool:
    # The live loop's own predicate (`adaptive_apex/run_live_loop.py`): this
    # is the branch that calls `halt_and_cancel` on the bot's working orders.
    return (not result["enabled"]) or result["fail_closed"]


# ---------------------------------------------------------------- plants ---

def test_plant_a_missing_global_file_reads_stopped(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for switch in (KillSwitch(), KillSwitch(scope="GLOBAL"),
                   KillSwitch(str(tmp_path / "kill_switch.json"))):
        result = switch.check()
        assert result["status"] == "MISSING_FILE_FAIL_CLOSED"
        assert result["enabled"] is False
        assert result["fail_closed"] is True
        assert _halts(result)
        # The result tells the person how to re-arm and which file it read.
        assert "enabled" in result["reason"] and result["path"]


@pytest.mark.parametrize("body", ["[]", "null", "true", "false", '"x"', "3"])
def test_plant_a_file_that_is_not_a_json_object_reads_corrupted(tmp_path, body):
    path = tmp_path / "kill_switch.json"
    path.write_text(body, encoding="utf-8")
    result = KillSwitch(str(path)).check()      # must not raise
    assert result["status"] == "CORRUPTED_FILE"
    assert result["enabled"] is False and result["fail_closed"] is True


@pytest.mark.parametrize("value", ['"false"', '"true"', "0", "1", "null",
                                  "[]", "{}"])
def test_plant_a_non_boolean_enabled_reads_corrupted(tmp_path, value):
    path = tmp_path / "kill_switch.json"
    path.write_text('{"enabled": %s}' % value, encoding="utf-8")
    result = KillSwitch(str(path)).check()
    assert result["status"] == "CORRUPTED_FILE"
    assert result["enabled"] is False and result["fail_closed"] is True


# ----------------------------------------------------------------- twins ---

def test_twin_a_missing_scoped_file_still_reads_never_fired(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for scope, scope_id in SCOPED:
        result = KillSwitch(scope=scope, scope_id=scope_id).check()
        assert result["status"] == "MISSING_FILE_DEFAULT_ENABLED"
        assert result["enabled"] is True and result["fail_closed"] is False
        assert not _halts(result)


@pytest.mark.parametrize("scope", ["GLOBAL", "INSTRUMENT"])
def test_twin_a_well_formed_file_reads_as_written(tmp_path, scope):
    path = tmp_path / "kill_switch.json"
    path.write_text('{"enabled": true}', encoding="utf-8")
    on = KillSwitch(str(path), scope=scope, scope_id="BTC-USD").check()
    assert (on["status"], on["enabled"], on["fail_closed"]) == ("OK", True, False)

    path.write_text(json.dumps({"enabled": False, "fired_by": "x"}), encoding="utf-8")
    off = KillSwitch(str(path), scope=scope, scope_id="BTC-USD").check()
    assert (off["status"], off["enabled"], off["fail_closed"]) == ("OK", False, True)


def test_twin_an_object_without_the_enabled_key_reads_as_before(tmp_path):
    # Unchanged by the ruling (item 4): a parsed object lacking the key has
    # always read disabled under status OK.
    path = tmp_path / "kill_switch.json"
    path.write_text("{}", encoding="utf-8")
    result = KillSwitch(str(path)).check()
    assert (result["status"], result["enabled"], result["fail_closed"]) == ("OK", False, True)


def test_twin_an_unparseable_file_reads_corrupted_as_before(tmp_path):
    path = tmp_path / "kill_switch.json"
    path.write_text("{not json", encoding="utf-8")
    result = KillSwitch(str(path)).check()
    assert result["status"] == "CORRUPTED_FILE" and result["fail_closed"] is True


def test_the_ruled_rearm_is_writing_the_file_enabled(tmp_path):
    # Ruling item (2): a person re-arms the switch by writing the file
    # enabled — the same act as after a trip. Missing reads stopped; the
    # written file reads go; nothing else is needed.
    path = tmp_path / "kill_switch.json"
    switch = KillSwitch(str(path))
    assert _halts(switch.check())
    path.write_text(json.dumps({"enabled": True}, indent=2), encoding="utf-8")
    assert not _halts(switch.check())


def test_a_fired_monitor_still_reads_stopped_off_disk(tmp_path):
    # The monitor's write path is unchanged: after a fire the switch reads
    # the monitor's record (status OK, disabled), never the missing default.
    from adaptive_apex.runtime.kill_conditions import (
        KillSwitchMonitor, ObservedState, build_default_kill_conditions)
    path = tmp_path / "kill_switch.json"
    path.write_text('{"enabled": true}', encoding="utf-8")
    switch = KillSwitch(str(path))
    monitor = KillSwitchMonitor(
        build_default_kill_conditions({"max_daily_loss_quote": 10.0}),
        kill_switch=switch)
    assert monitor.observe(ObservedState(tick=1, daily_realized_pnl_quote=-11.0))
    result = switch.check()
    assert (result["status"], result["enabled"]) == ("OK", False)


def test_the_new_reading_never_turns_a_stop_into_a_go(tmp_path, monkeypatch):
    # The build's own invariant: over every file state the old reader saw,
    # the new reader halts wherever the old one halted. Only GO -> STOP moves.
    monkeypatch.chdir(tmp_path)
    import scripts.mc_cl230_kill_switch_missing_file as gate
    rows = gate.compare_readers(seed=20261014, n_fuzz=400)
    assert rows["stop_to_go"] == 0
    assert rows["go_to_stop"] > 0
