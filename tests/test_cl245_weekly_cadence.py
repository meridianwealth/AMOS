"""CL-245 (F75): the weekly cost-sensitivity job ran in full at every process
START and only then slept a week, so each restart re-ran it (94 runs in 25
days). The standing loop now reads its own record, the dated summaries a
COMPLETED run writes, and runs only when the newest is a week old or none
exists. Plants: a restart inside the week (no run), a run killed mid-way (run
again: anacron's rule), a dry run's summary (not a run), a record dated after
today (no run), and the loop restarted twice in one week (one run).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))


def _load():
    spec = importlib.util.spec_from_file_location("cost_sensitivity_weekly_cl245",
                                                  HERE / "scripts" / "cost_sensitivity_weekly.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _summary(root, day, *, dry=False, run_on=None):
    d = Path(root) / day
    d.mkdir(parents=True, exist_ok=True)
    (d / "summary.json").write_text(json.dumps({"run_on": run_on or day, "sample": {"dry_run": dry},
                                                "kc4_pool": {"untouched": True}}), encoding="utf-8")


def test_no_record_is_due(tmp_path):
    m = _load()
    due, why, wait = m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path / "absent")
    assert due and wait == 0 and "no completed run" in why


def test_plant_a_restart_two_days_after_a_completed_run_is_not_due(tmp_path):
    m = _load()
    _summary(tmp_path, "2026-10-26")
    due, why, wait = m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path)
    assert not due and wait == 5 and "2 day(s) ago" in why


def test_the_boundary_six_days_is_not_due_and_seven_is(tmp_path):
    m = _load()
    _summary(tmp_path, "2026-10-21")
    assert m.cadence_due("2026-10-27", cadence_days=7, records_dir=tmp_path)[0] is False
    assert m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path)[0] is True


def test_plant_a_run_killed_mid_way_leaves_no_summary_and_is_run_again(tmp_path):
    m = _load()
    _summary(tmp_path, "2026-10-14")
    (tmp_path / "2026-10-27").mkdir()                      # started, never finished
    due, _why, _ = m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path)
    last, ignored = m.last_completed_run(tmp_path)
    assert due and str(last) == "2026-10-14"
    assert ("2026-10-27", "no summary (a run that did not finish)") in ignored


def test_plant_a_dry_run_or_a_misfiled_summary_is_not_a_run(tmp_path):
    m = _load()
    _summary(tmp_path, "2026-10-14")
    _summary(tmp_path, "2026-10-26", dry=True)
    _summary(tmp_path, "2026-10-27", run_on="2026-10-01")
    (tmp_path / "rt33_full").mkdir()                       # a named run folder, not a run day
    assert m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path)[0] is True


def test_plant_an_unreadable_summary_is_not_a_run(tmp_path):
    m = _load()
    (tmp_path / "2026-10-27").mkdir()
    (tmp_path / "2026-10-27" / "summary.json").write_text("{torn", encoding="utf-8")
    assert m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path)[0] is True


def test_plant_a_record_dated_after_today_is_not_due(tmp_path):
    m = _load()
    _summary(tmp_path, "2026-11-02")
    due, why, wait = m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path)
    assert not due and wait == 7 and "after today" in why


class _Stop(Exception):
    pass


def _drive(m, monkeypatch, tmp_path, argv, *, sleeps_before_stop=1):
    """Run main with the real cadence on a temp record; run_once writes a
    completed summary as the real one does; the first sleep(s) end the run."""
    runs, slept = [], []
    monkeypatch.setattr(m, "RECORDS", tmp_path)
    monkeypatch.setattr(m, "LATEST", tmp_path / "latest_absent.json")

    def fake_run_once(*, run_on, **_kw):
        runs.append(run_on)
        _summary(tmp_path, run_on)
        return {"kc4_pool": {"untouched": True}}
    monkeypatch.setattr(m, "run_once", fake_run_once)
    monkeypatch.setattr(m.cs, "one_line", lambda s: "ok")

    def fake_sleep(s):
        slept.append(s)
        if len(slept) >= sleeps_before_stop:
            raise _Stop()
    monkeypatch.setattr(m.time, "sleep", fake_sleep)
    try:
        m.main(argv)
    except _Stop:
        pass
    return runs, slept


def test_plant_two_restarts_in_one_week_run_the_job_once(tmp_path, monkeypatch):
    m = _load()
    argv = ["--continuous", "--interval-seconds", "604800"]
    first, _ = _drive(m, monkeypatch, tmp_path, ["--run-on", "2026-10-20", *argv])
    second, slept2 = _drive(m, monkeypatch, tmp_path, ["--run-on", "2026-10-22", *argv])
    third, slept3 = _drive(m, monkeypatch, tmp_path, ["--run-on", "2026-10-26", *argv])
    assert first == ["2026-10-20"] and second == [] and third == []
    # one sleep each, to the start of the due day (the remainder is pinned by cadence_due's own tests)
    assert len(slept2) == 1 and len(slept3) == 1 and slept2[0] < 604800


def test_twin_a_restart_a_week_later_runs(tmp_path, monkeypatch):
    m = _load()
    _summary(tmp_path, "2026-10-20")
    runs, slept = _drive(m, monkeypatch, tmp_path,
                         ["--run-on", "2026-10-27", "--continuous", "--interval-seconds", "604800"])
    assert runs == ["2026-10-27"] and slept == [604800]


def test_a_one_shot_run_is_a_persons_act_and_always_runs(tmp_path, monkeypatch):
    m = _load()
    _summary(tmp_path, "2026-10-27")
    runs, _ = _drive(m, monkeypatch, tmp_path, ["--run-on", "2026-10-28"])
    assert runs == ["2026-10-28"]


def test_plant_a_dry_run_holds_the_days_folder_and_the_latest_copy_still_counts(tmp_path):
    m = _load()
    _summary(tmp_path, "2026-10-27", dry=True)             # the person's dry run took the folder
    latest = tmp_path / "latest.json"
    latest.write_text(json.dumps({"run_on": "2026-10-27", "sample": {"dry_run": False}}), encoding="utf-8")
    due, why, _ = m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path, latest=latest)
    assert not due and "2026-10-27" in why
    latest.write_text(json.dumps({"run_on": "2026-10-27", "sample": {"dry_run": True}}), encoding="utf-8")
    assert m.cadence_due("2026-10-28", cadence_days=7, records_dir=tmp_path, latest=latest)[0] is True
