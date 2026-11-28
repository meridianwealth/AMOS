"""R-F97-1 (RULED by Hussain, "yes for both", dated note under ledger addendum
810): a tester station exiting non-zero on each of the newest 3 cycles pages at
P1 as "TESTER STATION FAILING", read from data/tester/loop_progress.jsonl.

WHY. From 2026-10-14 the T1 paper station failed 139 cycles running; the
nightly saw it (HC.repeat_failure AMBER, a work order filed) and nothing paged,
because only money-path work orders do. These tests pin the rule, its plants
and its twins, and that the money-path rule is unchanged.
"""
from __future__ import annotations

import json

from adaptive_apex.alerts import rules as R

OK = {"cycle_on": "2026-10-01", "t0_rc": 0, "t1_rc": 0, "t2_rc": 0}


def _log(tmp_path, rows):
    d = tmp_path / "data" / "tester"
    d.mkdir(parents=True)
    (d / "loop_progress.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows),
                                           encoding="utf-8")
    return str(tmp_path)


def _fail(day, key="t1_rc", err="zipfile.BadZipFile: File is not a zip file"):
    script = dict(R._STATIONS_BY_KEY)[key] if hasattr(R, "_STATIONS_BY_KEY") else {
        "t0_rc": "t0_parity_run.py", "t1_rc": "t1_paper_run.py", "t2_rc": "t2_live_run.py"}[key]
    return dict(OK, cycle_on=day, **{key: 1},
                station_tails={script: {"rc": 1, "tail": f"Traceback ...\n{err}\n"}})


def test_three_failing_cycles_page_p1_with_the_newest_error(tmp_path):
    """THE PLANT, the 2026-10-14 shape."""
    root = _log(tmp_path, [OK] * 5 + [_fail("2026-10-14")] * 3)
    c, d = R.tester_station_failing(root)
    assert d == [] and len(c) == 1
    assert c[0].tier == R.P1 and c[0].title == "TESTER STATION FAILING"
    assert c[0].key == "tester_station:t1_rc:2026-10-14:6"
    assert "newest error: zipfile.BadZipFile: File is not a zip file" in c[0].lines
    assert c[0].component_no == 35


def test_every_station_is_watched(tmp_path):
    for key, comp in (("t0_rc", 34), ("t2_rc", 39)):
        root = _log(tmp_path / key, [OK] + [_fail("2026-10-14", key)] * 3)
        c, _ = R.tester_station_failing(root)
        assert len(c) == 1 and c[0].component_no == comp, key


def test_two_failing_cycles_and_a_recovered_run_do_not_page(tmp_path):
    """THE TWINS: below N, and a run that ended."""
    assert R.tester_station_failing(_log(tmp_path / "a", [OK] + [_fail("d")] * 2))[0] == []
    assert R.tester_station_failing(_log(tmp_path / "b", [_fail("d")] * 5 + [OK]))[0] == []


def test_a_freeze_skip_is_never_a_failure(tmp_path):
    """rc None is the freeze board not running T2 (I27), not the station failing."""
    root = _log(tmp_path, [dict(OK, t2_rc=None)] * 6)
    assert R.tester_station_failing(root)[0] == []


def test_one_run_keeps_one_key_as_it_grows(tmp_path):
    """The queue's repeat and ack key on the run's start: a longer run of the
    same failure is the same alert, never a new page each cycle."""
    k1 = R.tester_station_failing(_log(tmp_path / "a", [OK] + [_fail("2026-10-14")] * 3))[0][0].key
    k2 = R.tester_station_failing(_log(tmp_path / "b", [OK] + [_fail("2026-10-14")] * 450))[0][0].key
    assert k1 == k2 == "tester_station:t1_rc:2026-10-14:2"


def test_an_absent_log_is_a_diagnostic_not_silence(tmp_path):
    c, d = R.tester_station_failing(str(tmp_path))
    assert c == [] and d and "tester progress absent" in d[0]


def test_the_rule_is_in_the_poll_and_money_path_is_unchanged(tmp_path):
    root = _log(tmp_path, [OK] + [_fail("2026-10-14")] * 3)
    cands, _ = R.evaluate(root, now=0.0, day="2026-10-19", daemon_alive={})
    assert any(c.title == "TESTER STATION FAILING" for c in cands)
    (tmp_path / "data" / "health").mkdir(parents=True)
    (tmp_path / "data" / "health" / "work_orders.jsonl").write_text(json.dumps(
        {"order_id": "WO-X", "status": "OPEN", "money_path": False}) + "\n", encoding="utf-8")
    assert R.money_path_orders(root)[0] == []        # a non-money order still does not page
