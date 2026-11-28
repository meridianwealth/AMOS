"""F120 / CL-434 (C): the nightly's scheduled-task result is read, and a cut
run is a finding (ruled in ledger addendum 954).

Plants: a recorded 0x41306 is NAMED (AMBER, the cut and the limit); its twin
0x0 is not. A running task's result is never recorded (it is not final), a
completed run is recorded once, and a night the watcher never recorded is
named. Every world is a temporary store and a stubbed scheduler: nothing here
asks the real one or writes a live store.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import nightly_task as N  # noqa: E402

LAST_NIGHT = "2026-10-28T02:30:01"
TONIGHT = "2026-10-29T02:30:00"


def _info(state="Ready", last_run=LAST_NIGHT, code=0, limit="PT3H", next_run=TONIGHT):
    return {"state": state, "limit": limit, "last_run": last_run, "last_result": code,
            "next_run": next_run}


@pytest.fixture
def store(tmp_path):
    return str(tmp_path / "nightly_task" / "task_results.jsonl")


# --------------------------------------------------------- the planted pair --

def test_plant_a_recorded_cut_at_the_limit_is_named(store):
    assert N.record(_info(code=N.TERMINATED, limit="PT1H"), store, "2026-10-28T09:00:00")
    r, line = N.task_receipt("2026-10-29", store=store,
                             probe_f=lambda: _info(state="Running", last_run=TONIGHT, code=N.RUNNING))
    assert r.outcome == "AMBER" and r.question_id == "HC.nightly.task_result"
    assert "TERMINATED AT THE LIMIT (0x41306)" in line and "cut the run at its limit (the task read PT1H when the run was recorded)" in line
    assert "limit PT3H" in line                     # the limit NOW is read too


def test_twin_a_recorded_clean_result_is_not_named(store):
    assert N.record(_info(code=N.OK), store, "2026-10-28T09:00:00")
    r, line = N.task_receipt("2026-10-29", store=store,
                             probe_f=lambda: _info(state="Running", last_run=TONIGHT, code=N.RUNNING))
    assert r.outcome == "GREEN" and "completed (0x0)" in line
    assert "TERMINATED" not in line and "cut" not in line


@pytest.mark.parametrize("code", [0x1, 0x800710E0, 0xC000013A])
def test_any_other_non_zero_result_is_named(store, code):
    N.record(_info(code=code), store, "x")
    outcome, line = N.reading(N.last_completed(store), _info(state="Running", last_run=TONIGHT,
                                                             code=N.RUNNING))
    assert outcome == "AMBER" and f"0x{code:X}" in line


# ------------------------------------------------------------- the record --

def test_a_running_task_is_never_recorded_its_result_is_not_final(store):
    assert not N.record(_info(state="Running", code=N.RUNNING), store, "x")
    assert not N.record(_info(code=N.NEVER_RUN), store, "x")
    assert not os.path.exists(store)


def test_a_completed_run_is_recorded_once_and_a_new_one_appends(store):
    assert N.record(_info(code=N.TERMINATED), store, "t1")
    assert not N.record(_info(code=N.TERMINATED), store, "t2")
    assert N.record(_info(last_run="2026-10-29T02:30:00", code=N.OK), store, "t3")
    rows = [json.loads(l) for l in open(store, encoding="utf-8")]
    assert [r["last_result"] for r in rows] == [N.TERMINATED, N.OK]
    assert rows[0]["result"] == "TERMINATED AT THE LIMIT (0x41306)" and rows[0]["observed_at"] == "t1"


def test_a_hand_run_nightly_records_the_idle_task_before_reading_it(store):
    r, line = N.task_receipt("2026-10-28", store=store,
                             probe_f=lambda: _info(code=N.TERMINATED, limit="PT1H"))
    assert r.outcome == "AMBER" and os.path.exists(store)


def test_a_night_the_watcher_never_recorded_is_named(store):
    N.record(_info(last_run="2026-10-25T02:30:01", code=N.OK), store, "x")
    outcome, line = N.reading(N.last_completed(store),
                              _info(state="Running", last_run=TONIGHT, code=N.RUNNING))
    assert outcome == "AMBER" and "no run was recorded between 2026-10-25" in line
    # twin: last night recorded, tonight running -> no gap
    N.record(_info(last_run="2026-10-28T02:30:01", code=N.OK), store, "y")
    assert N.reading(N.last_completed(store),
                     _info(state="Running", last_run=TONIGHT, code=N.RUNNING))[0] == "GREEN"


# ------------------------------------------------- absences and failures --

def test_nothing_recorded_reads_unmeasured_never_green(store):
    outcome, line = N.reading(None, _info(state="Running", last_run=TONIGHT, code=N.RUNNING))
    assert outcome == "SKIPPED" and "UNMEASURED" in line


def test_no_such_task_reads_skipped(store):
    r, line = N.task_receipt("2026-10-29", store=store, probe_f=lambda: None)
    assert r.outcome == "SKIPPED" and "no scheduled task" in line


def test_an_unreadable_scheduler_is_an_error_never_a_silence(store):
    def boom():
        raise N.TaskUnreadable("access denied")
    r, line = N.task_receipt("2026-10-29", store=store, probe_f=boom)
    assert r.outcome == "ERROR" and "access denied" in line


def test_shadow_caps_the_colour_and_keeps_the_words(store):
    N.record(_info(code=N.TERMINATED), store, "x")
    r, line = N.task_receipt("2026-10-29", store=store, shadow=True,
                             probe_f=lambda: _info(state="Running", last_run=TONIGHT, code=N.RUNNING))
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail and "0x41306" in line


def test_the_watcher_act_never_raises_and_records_a_final_run(tmp_path):
    def boom():
        raise RuntimeError("scheduler gone")
    assert N.watcher_record(str(tmp_path), "x", probe_f=boom) is False
    assert N.watcher_record(str(tmp_path), "x", probe_f=lambda: _info(code=N.TERMINATED)) is True
    assert (tmp_path / N.STORE_REL).exists()


def test_the_probe_parses_the_schedulers_json_and_a_missing_task():
    seen = {}

    def runner(argv):
        seen["argv"] = argv
        return json.dumps({"state": "Ready", "limit": "PT3H", "last_run": LAST_NIGHT,
                           "last_result": 267014, "next_run": TONIGHT})
    info = N.probe(runner=runner)
    assert info["last_result"] == N.TERMINATED and info["limit"] == "PT3H"
    assert "Get-ScheduledTaskInfo" in seen["argv"][-1] and N.TASK in seen["argv"][-1]
    assert N.probe(runner=lambda argv: None) is None
    with pytest.raises(N.TaskUnreadable):
        N.probe(runner=lambda argv: "not json")
