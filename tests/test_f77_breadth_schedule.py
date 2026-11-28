"""F77 / CL-248 — R5's yearly breadth record is taken on schedule, once, point in
time, and the nightly says when it has lapsed.

Every state a test pins is PLANTED in a temporary estate or passed in; nothing
here reads the live estate's records except the two refusal tests, which only
need a record to exist and a date it does not cover.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

from adaptive_apex.health import breadth_schedule as bs  # noqa: E402

D = dt.date


def _estate(tmp_path, dates, never_fall="HOLDS", **extra):
    os.makedirs(os.path.join(tmp_path, *bs.RECORD_REL), exist_ok=True)
    for d in dates:
        with open(bs.record_path(str(tmp_path), d), "w", encoding="utf-8") as fh:
            json.dump(dict({"as_of": d, "never_fall": never_fall}, **extra), fh)
    return str(tmp_path)


def _runner(calls, ok=True, write=True):
    def run(repo, day):
        calls.append(day)
        if ok and write:
            with open(bs.record_path(repo, day), "x", encoding="utf-8") as fh:
                json.dump({"as_of": day, "never_fall": "HOLDS"}, fh)
        return ok, "taken" if ok else "planted failure"
    return run


TRACKED = lambda *_: True  # noqa: E731


# ---- the schedule ------------------------------------------------------------


def test_anniversaries_and_the_29th_of_february():
    assert bs.add_years(D(2026, 10, 13), 1) == D(2027, 10, 13)
    assert bs.add_years(D(2028, 2, 29), 1) == D(2029, 2, 28)
    assert bs.add_years(D(2028, 2, 29), 4) == D(2032, 2, 29)
    a = D(2026, 10, 13)
    assert bs.period_of(a, D(2027, 10, 12)) == 0
    assert bs.period_of(a, D(2027, 10, 13)) == 1
    assert bs.period_of(a, D(2036, 10, 12)) == 9


def test_due_is_anchored_to_the_first_record_not_chained_from_the_newest():
    # period 1 was recorded LATE (2027-11-20); period 2 still opens on the
    # anchor's anniversary, not 365 days after the late record
    st = bs.status(["2026-10-13", "2027-11-20"], "2028-10-13")
    assert st.state == bs.DUE and st.period == 2 and st.period_opens == "2028-10-13"
    assert bs.status(["2026-10-13", "2027-11-20"], "2028-10-12").state == bs.NOT_DUE


def test_status_states_and_a_missed_period_is_named():
    assert bs.status([], "2026-10-14").state == bs.NO_RECORD
    assert bs.status(["2026-10-13"], "2026-10-14").state == bs.NOT_DUE
    assert bs.status(["2026-10-13"], "2026-10-14").next_due == "2027-10-13"
    st = bs.status(["2026-10-13"], "2027-10-20")
    assert st.state == bs.DUE and st.days_open == 7
    assert bs.status(["2026-10-13"], "2026-10-03").state == bs.BACKDATED
    gap = bs.status(["2026-10-13", "2028-10-15"], "2029-01-01")
    assert gap.state == bs.NOT_DUE and gap.missed_periods == (1,)


def test_an_extra_record_inside_a_recorded_period_changes_nothing():
    a = bs.status(["2026-10-13"], "2027-06-01")
    b = bs.status(["2026-10-13", "2027-03-01"], "2027-06-01")
    assert (a.state, a.next_due, a.period) == (b.state, b.next_due, b.period)


# ---- the receipt -------------------------------------------------------------


def test_due_and_live_takes_it_once_and_reads_green(tmp_path):
    repo, calls = _estate(tmp_path, ["2026-10-13"]), []
    r, st = bs.breadth_record_receipt("2027-10-13", repo, live=True, runner=_runner(calls),
                                      tracker=TRACKED)
    assert calls == ["2027-10-13"] and r.outcome == "GREEN" and "TAKEN" in r.detail
    r, st = bs.breadth_record_receipt("2027-10-14", repo, live=True, runner=_runner(calls),
                                      tracker=TRACKED)
    assert calls == ["2027-10-13"] and st.state == bs.NOT_DUE and r.outcome == "GREEN"


def test_an_estate_copy_and_a_past_run_day_never_take(tmp_path):
    repo, calls = _estate(tmp_path, ["2026-10-13"]), []
    r, _ = bs.breadth_record_receipt("2027-10-20", repo, live=False, runner=_runner(calls),
                                     tracker=TRACKED)
    assert calls == [] and r.outcome == "SKIPPED" and "live tree" in r.detail
    r, _ = bs.breadth_record_receipt("2026-10-03", repo, live=True, runner=_runner(calls),
                                     tracker=TRACKED)
    assert calls == [] and r.outcome == "SKIPPED" and "never goes backwards" in r.detail


def test_a_failed_take_is_an_error_inside_the_grace_and_red_after(tmp_path):
    repo, calls = _estate(tmp_path, ["2026-10-13"]), []
    fail = _runner(calls, ok=False)
    inside = bs.add_years(D(2026, 10, 13), 1) + dt.timedelta(bs.GRACE_DAYS)
    r, _ = bs.breadth_record_receipt(inside.isoformat(), repo, live=True, runner=fail, tracker=TRACKED)
    assert r.outcome == "ERROR" and "planted failure" in r.detail
    after = inside + dt.timedelta(1)
    r, _ = bs.breadth_record_receipt(after.isoformat(), repo, live=True, runner=fail, tracker=TRACKED)
    assert r.outcome == "RED" and "LAPSED" in r.detail


def test_success_without_a_record_is_not_believed(tmp_path):
    repo, calls = _estate(tmp_path, ["2026-10-13"]), []
    r, _ = bs.breadth_record_receipt("2027-10-13", repo, live=True,
                                     runner=_runner(calls, ok=True, write=False), tracker=TRACKED)
    assert r.outcome == "ERROR" and "no record" in r.detail


def test_shadow_takes_the_record_and_caps_only_the_colour(tmp_path):
    repo, calls = _estate(tmp_path, ["2026-10-13"]), []
    r, _ = bs.breadth_record_receipt("2027-10-13", repo, live=True, shadow=True,
                                     runner=_runner(calls), tracker=TRACKED)
    assert calls == ["2027-10-13"] and os.path.exists(bs.record_path(repo, "2027-10-13"))
    lapsed = _estate(tmp_path / "b", ["2026-10-13"])
    r, _ = bs.breadth_record_receipt("2027-11-30", lapsed, live=True, shadow=True,
                                     runner=_runner([], ok=False), tracker=TRACKED)
    assert r.outcome == "SKIPPED" and "would read RED" in r.detail


def test_a_fall_and_an_uncommitted_record_are_amber(tmp_path):
    repo = _estate(tmp_path, ["2026-10-13"], never_fall="FALL")
    r, _ = bs.breadth_record_receipt("2026-11-01", repo, live=True, runner=_runner([]),
                                     tracker=TRACKED)
    assert r.outcome == "AMBER" and "never fall" in r.detail
    repo = _estate(tmp_path / "u", ["2026-10-13"])
    near = D(2026, 10, 13) + dt.timedelta(bs.COMMIT_GRACE_DAYS)
    r, _ = bs.breadth_record_receipt(near.isoformat(), repo, live=True, runner=_runner([]),
                                     tracker=lambda *_: False)
    assert r.outcome == "GREEN"
    r, _ = bs.breadth_record_receipt((near + dt.timedelta(1)).isoformat(), repo, live=True,
                                     runner=_runner([]), tracker=lambda *_: False)
    assert r.outcome == "AMBER" and "NOT COMMITTED" in r.detail


def test_an_off_schedule_fall_is_amber_and_says_it_is_interim():
    """R-F77-3 as ratified (addendum 715): an off-schedule record's AMBER is an
    INTERIM reading. Plant: the newest record is off-schedule; twin: scheduled."""
    st = bs.status(["2026-10-13", "2027-01-05"], "2027-02-01")
    out, det = bs.judge(st, live=True, newest_record={"never_fall": "FALL", "scheduled": False},
                        tracked=True)
    assert out == "AMBER" and "INTERIM" in det
    for rec in ({"never_fall": "FALL", "scheduled": True}, {"never_fall": "FALL"}):
        out, det = bs.judge(st, live=True, newest_record=rec, tracked=True)
        assert out == "AMBER" and "INTERIM" not in det


def test_the_nightly_wires_the_question_with_the_live_tree_guard():
    src = open(os.path.join(REPO, "scripts", "run_health_checker.py"), encoding="utf-8").read()
    assert "breadth_record_receipt(" in src and 'live=_LS77.is_live_tree(".")' in src
    assert '"HC.breadth.record" in in_shadow' in src


# ---- the tool ----------------------------------------------------------------


def _tool(*args):
    return subprocess.run([sys.executable, os.path.join(REPO, "tools", "breadth.py"), *args],
                          cwd=REPO, capture_output=True, text=True, timeout=300)


def test_the_tool_refuses_a_record_that_is_not_due_or_dated_behind_the_newest():
    # both refusals happen before any measurement, so nothing is written
    newest = bs.record_dates(REPO)
    if not newest:
        pytest.skip("no breadth record in this tree")
    day = (D.fromisoformat(newest[-1]) + dt.timedelta(1)).isoformat()
    if bs.status(newest, day).state != bs.NOT_DUE:
        pytest.skip("the tree's newest record does not cover the next day")
    r = _tool("record", "--as-of", day, "--write")
    assert r.returncode == 1 and "no record is due" in r.stdout
    r = _tool("record", "--as-of", "2000-01-03", "--write")
    assert r.returncode == 1 and "never goes backwards" in r.stdout
    assert not os.path.exists(bs.record_path(REPO, day))


def test_an_off_schedule_record_is_never_the_baseline(tmp_path, monkeypatch):
    import breadth as tool
    d = tmp_path / "breadth"
    d.mkdir()
    (d / "breadth_2026-10-13.json").write_text(json.dumps({"as_of": "2026-10-13"}))
    (d / "breadth_2027-03-01.json").write_text(json.dumps({"as_of": "2027-03-01", "scheduled": False}))
    monkeypatch.setattr(tool, "RECORD_DIR", str(d))
    assert tool._newest_before("2027-10-13")["as_of"] == "2026-10-13"
    (d / "breadth_2027-10-13.json").write_text(json.dumps({"as_of": "2027-10-13", "scheduled": True}))
    assert tool._newest_before("2028-10-13")["as_of"] == "2027-10-13"


def test_a_record_reads_only_bars_dated_before_its_own_day(monkeypatch):
    import breadth as tool
    import scripts.mc_family_collinearity as mfc
    series = [("2026-10-11", 1.0), ("2026-10-12", 1.1), ("2026-10-13", 1.2), ("2026-10-14", 1.3)]
    monkeypatch.setattr(mfc, "_cached_series", lambda stem, cd: list(series))
    through = {}
    out = tool._reference_streams([], before="2026-10-13", through=through)
    assert set(through) == set(mfc.CL18_STEMS) and set(through.values()) == {"2026-10-12"}
    assert all(st == {} for st, _ in out.values())


def test_a_scheduled_take_refuses_a_frozen_series_and_takes_a_current_one(tmp_path, monkeypatch, capsys):
    import argparse
    import breadth as tool
    due_day = "2027-10-13"
    if bs.status(bs.record_dates(REPO), due_day).state != bs.DUE:
        pytest.skip("this tree's records do not leave 2027-10-13 due")
    monkeypatch.setattr(tool, "RECORD_DIR", str(tmp_path))
    args = argparse.Namespace(as_of=due_day, write=True, scheduled=True, off_schedule=False)

    def stub(through):
        return lambda as_of, prev=None, draws=None: {"as_of": as_of, "rows": {}, "never_fall": "HOLDS",
                                                     "data_through": dict(through)}
    # the plant: one series ends a month before the record (the live AMD shape)
    monkeypatch.setattr(tool, "measure_record", stub({"AMD": "2027-09-01", "SPY": "2027-10-12"}))
    assert tool.cmd_record(args) == 4
    assert "REFUSED STALE" in capsys.readouterr().out and not os.listdir(tmp_path)
    # the twin: every series current
    monkeypatch.setattr(tool, "measure_record", stub({"AMD": "2027-10-11", "SPY": "2027-10-12"}))
    assert tool.cmd_record(args) == 0
    rec = json.loads((tmp_path / f"breadth_{due_day}.json").read_text(encoding="utf-8"))
    assert rec["scheduled"] is True and rec["stale_series"] == {} and rec["taken_by"].startswith("nightly")
    # write-once: the same take again is refused, never an overwrite
    assert tool.cmd_record(args) == 1


def test_the_scheduled_mode_says_not_due_before_anything_else():
    newest = bs.record_dates(REPO)
    if not newest:
        pytest.skip("no breadth record in this tree")
    day = (D.fromisoformat(newest[-1]) + dt.timedelta(1)).isoformat()
    r = _tool("record", "--as-of", day, "--write", "--scheduled")
    assert r.returncode == 3 and "NOT DUE" in r.stdout
