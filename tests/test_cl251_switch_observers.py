"""F73 / CL-251 — the switch's observers read it through the bot's reader.

The health watcher (WATCH.kill_switch), the alert rule (P0) and the nightly
monitor (Q46.C1) each re-parsed `data/kill_switch.json` with their own rules,
so a file the bot reads as STOPPED (a non-boolean `enabled`, a body that is
not an object, and since CL-230 an absent file) reached no operator, and a
JSON scalar body raised TypeError inside the observer. They now read
`KillSwitch.observe`, the same single read as `KillSwitch.check`.
R-CL251-1 (self-resolved, PROVISIONAL): a missing or unreadable global switch
is a P0, the tier of a trip, because the bot's reading is the same.

The plants were run on HEAD e1a98b3 before the build and failed there; the
twins passed there and still pass.
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.health.monitors import MonitorContext, build_registry
from adaptive_apex.health.watcher import run_cycle
from adaptive_apex.runtime.kill_switch import KillSwitch

REG = build_registry()


def _estate(root, body):
    os.makedirs(root / "data" / "compliance", exist_ok=True)
    os.makedirs(root / "data" / "loop_state", exist_ok=True)
    (root / "data" / "compliance" / "authority_signoff.json").write_text(
        json.dumps({"authority": "H"}), encoding="utf-8")
    (root / "data" / "loop_state" / "sim_kill_switch.json").write_text(
        json.dumps({"enabled": True, "tripped_by": "planted drill"}), encoding="utf-8")
    path = root / "data" / "kill_switch.json"
    if body is not None:
        path.write_text(body, encoding="utf-8")
    return path


def _watcher_red(root):
    receipts, _ = run_cycle("2026-10-14", now=1.8e9, root=str(root),
                            health_root=str(root / "health"))
    return any(r.question_id == "WATCH.kill_switch" and r.outcome == "RED"
               for r in receipts)


def _p0(root):
    cands, _ = rules.kill_switch(str(root))
    return [c for c in cands if c.tier == rules.P0]


def _c46(root):
    return REG["Q46.C1"](MonitorContext(run_on="2026-10-14", now=1.8e9,
                                        root=str(root),
                                        health_root=str(root / "health"))).outcome


STOPPED_UNREADABLE = ['{"enabled": "false"}', '{"enabled": 0}', '{"enabled": null}',
                      "[]", "true", "3", '"enabled"']


# ---------------------------------------------------------------- plants ---

@pytest.mark.parametrize("body", STOPPED_UNREADABLE)
def test_plant_the_watcher_raises_red_where_the_bot_stops_unreadable(tmp_path, body):
    _estate(tmp_path, body)
    assert KillSwitch(path=str(tmp_path / "data" / "kill_switch.json")).check()["fail_closed"]
    assert _watcher_red(tmp_path)


@pytest.mark.parametrize("body", STOPPED_UNREADABLE + [None])
def test_plant_the_operator_is_sent_a_p0_where_the_bot_stops(tmp_path, body):
    # RE-POINTED 2026-10-15 (name kept, one node): R-CL251-1 was RATIFIED with
    # the wording its break test forced (ledger addendum 715) — P0 only while
    # a live runner holds the account lock or on two consecutive bad polls,
    # otherwise P1. A first bad poll with no runner is ONE page, at P1; the
    # P0 cases are pinned in `tests/test_cl251_ratified_tier.py`.
    _estate(tmp_path, body)
    cands, _ = rules.kill_switch(str(tmp_path))
    pages = [c for c in cands if c.tier in (rules.P0, rules.P1)]
    assert [c.tier for c in pages] == [rules.P1]
    assert pages[0].title.startswith("KILL SWITCH UNREADABLE")
    assert "re-arms" in " ".join(pages[0].lines)


@pytest.mark.parametrize("body", ['{"enabled": "false"}', "true", "3", '"enabled"'])
def test_plant_the_nightly_monitor_never_reads_a_stopping_file_green(tmp_path, body):
    _estate(tmp_path, body)
    assert _c46(tmp_path) == "RED"


def test_plant_a_monitor_fire_is_named_by_its_condition_not_unnamed(tmp_path):
    # `KillSwitchMonitor._write_disabled` writes `fired_by` and `condition`.
    _estate(tmp_path, json.dumps({"enabled": False, "fired_by": "KillSwitchMonitor",
                                  "condition": "daily_loss_limit"}))
    p0 = _p0(tmp_path)
    assert [c.key for c in p0] == ["kill_switch:daily_loss_limit"]


# ----------------------------------------------------------------- twins ---

def test_twin_an_armed_switch_is_quiet_everywhere(tmp_path):
    _estate(tmp_path, '{"enabled": true}')
    assert not _watcher_red(tmp_path)
    assert _p0(tmp_path) == []
    assert _c46(tmp_path) == "GREEN"


def test_twin_a_written_trip_pages_once_and_the_watcher_stays_quiet(tmp_path):
    _estate(tmp_path, json.dumps({"enabled": False, "tripped_by": "parity_defect"}))
    p0 = _p0(tmp_path)
    assert [(c.key, c.title) for c in p0] == [("kill_switch:parity_defect",
                                               "KILL SWITCH TRIPPED")]
    assert not _watcher_red(tmp_path)


def test_twin_a_missing_file_still_fires_the_watcher(tmp_path):
    _estate(tmp_path, None)
    assert _watcher_red(tmp_path)
    assert _c46(tmp_path) == "RED"


def test_twin_an_object_without_the_key_keeps_its_old_grades(tmp_path):
    # HEAD: watcher RED, c46 AMBER ("carries no enabled flag"). Kept.
    _estate(tmp_path, "{}")
    assert _watcher_red(tmp_path)
    assert _c46(tmp_path) == "AMBER"


def test_observe_stops_exactly_where_check_stops(tmp_path, monkeypatch):
    import scripts.mc_cl230_kill_switch_missing_file as g230
    path = tmp_path / "kill_switch.json"
    for label, body in g230.file_states(20261014, 120):
        if body is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(body)
        ks = KillSwitch(path=str(path))
        seen, check = ks.observe(), ks.check()
        assert {k: seen[k] for k in check if k != "reason"} == \
               {k: check[k] for k in check if k != "reason"}, label
        assert (seen["state"] not in ("ARMED", "NEVER_FIRED")) == g230.halts(check), label


def test_the_gate_holds_on_a_small_fuzz():
    import scripts.mc_cl251_switch_observers as gate
    res = gate.run([20261014], n_fuzz=20)
    assert all(res[k]["ok"] for k in ("J1", "J2", "J3", "J4", "J5", "J6")), res
