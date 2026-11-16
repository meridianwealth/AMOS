"""F120 / CL-726 (session A6, 2026-11-16): the health nightly hung on 2026-11-13, the
scheduler cut cmd.exe only, the surviving python held runner.log, and three later
nights died at cmd's redirect with 0x1 while nothing paged.
research/R-CL726-nightly-orphan-and-silence.md.

Plants (RED on the commit before the build): the page on the live shape of
task_results.jsonl, and the bound ending a hung process TREE. Twins (GREEN, same
path, healthy): a completing night pages nothing; a run shorter than n pages nothing.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from adaptive_apex.alerts import rules as R
from adaptive_apex.health import nightly_task as NT


def _row(day: str, code: int) -> dict:
    return {"task": NT.TASK, "last_run": f"{day}T02:30:01", "last_result": code,
            "result": NT.result_name(code), "limit": "PT3H", "observed_at": f"{day}T02:31:01"}


def _store(root: Path, rows) -> str:
    p = root / NT.STORE_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return str(root)


#: the live record's shape, 2026-11-12 to 11-16
LIVE = [_row("2026-11-12", 0), _row("2026-11-13", NT.TERMINATED),
        _row("2026-11-14", 1), _row("2026-11-15", 1), _row("2026-11-16", 1)]


def test_plant_four_failed_nights_page_once_at_p1(tmp_path):
    cands, diags = R.nightly_task_failing(_store(tmp_path, LIVE))
    assert diags == []
    assert len(cands) == 1
    c = cands[0]
    assert c.tier == R.P1
    assert c.key == "nightly_task:2026-11-13T02:30:01"      # the run's first night
    assert "4 recorded run(s)" in c.lines[0]
    assert "non-zero result 0x1" in c.lines[1]


def test_twin_a_completing_night_pages_nothing(tmp_path):
    assert R.nightly_task_failing(_store(tmp_path, LIVE + [_row("2026-11-17", 0)]))[0] == []


def test_ruled_n_is_one_and_pages_on_the_first_failed_night(tmp_path):
    # CL-726 RULED (ledger note e7e288b4): N = 1; replayed, the live record pages on 11-13
    assert R.NIGHTLY_FAILING_N == 1
    assert R.nightly_task_failing(_store(tmp_path / "a", LIVE[:1]))[0] == []
    c = R.nightly_task_failing(_store(tmp_path / "b", LIVE[:2]))[0]
    assert [x.key for x in c] == ["nightly_task:2026-11-13T02:30:01"]


def test_twin_a_run_shorter_than_an_explicit_n_pages_nothing(tmp_path):
    assert R.nightly_task_failing(_store(tmp_path, LIVE[:3]), n=3)[0] == []
    assert len(R.nightly_task_failing(_store(tmp_path, LIVE[:4]), n=3)[0]) == 1


def test_plant_a_missing_night_pages(tmp_path):
    """The task never started (or the watcher never saw it end): the newest recorded
    run is two days before the data day, and every recorded run was healthy."""
    cands, _ = R.nightly_task_failing(_store(tmp_path, [_row("2026-11-12", 0)]), day="2026-11-14")
    assert [c.key for c in cands] == ["nightly_task:missing-after:2026-11-12T02:30:01"]
    assert cands[0].tier == R.P1 and "HEALTH NIGHTLY MISSING" == cands[0].title


@pytest.mark.parametrize("day", ["2026-11-12", "2026-11-13"])
def test_twin_last_nights_run_recorded_is_not_missing(tmp_path, day):
    assert R.nightly_task_failing(_store(tmp_path, [_row("2026-11-12", 0)]), day=day)[0] == []


def test_an_empty_record_on_a_known_day_is_missing(tmp_path):
    cands, _ = R.nightly_task_failing(_store(tmp_path, []), day="2026-11-14")
    assert [c.key for c in cands] == ["nightly_task:missing-after:none"]


@pytest.mark.parametrize("key", ["nightly_task:2026-11-13T02:30:01", "nightly_task:missing-after:none"])
def test_both_pages_are_worded_for_the_phone(key):
    from adaptive_apex.alerts import wording as W
    what, means, act = W.plain(R.Candidate(R.P1, key, "t", "T", ("x",), "s", 50))
    assert "not yet put in plain words" not in what
    assert ("did not run" in what) == ("missing" in key)


def test_the_key_holds_across_the_run(tmp_path):
    k1 = R.nightly_task_failing(_store(tmp_path / "a", LIVE[:4]))[0][0].key
    k2 = R.nightly_task_failing(_store(tmp_path / "b", LIVE))[0][0].key
    assert k1 == k2


def test_an_absent_record_is_a_diagnostic_never_silence(tmp_path):
    cands, diags = R.nightly_task_failing(str(tmp_path))
    assert cands == [] and diags and "absent" in diags[0]


def test_the_page_is_polled_by_evaluate():
    import inspect
    assert "nightly_task_failing(root, day=day)" in inspect.getsource(R.evaluate)


@pytest.mark.parametrize("limit,secs", [("PT3H", 10800.0), ("PT1H30M", 5400.0), ("P3D", 259200.0),
                                        ("PT45S", 45.0), ("PT0S", None), ("", None), (None, None),
                                        ("three hours", None)])
def test_limit_is_read_from_the_task_never_assumed(limit, secs):
    assert NT.limit_seconds(limit) == secs


def test_no_limit_arms_nothing():
    assert NT.arm_bound({"limit": ""}, lambda: "x", timer_f=lambda s, f: pytest.fail("armed")) is None
    assert NT.arm_bound(None, lambda: "x", timer_f=lambda s, f: pytest.fail("armed")) is None


def test_the_bound_says_where_it_was_ends_the_tree_and_exits():
    said, acts = [], []
    fired = {}
    NT.arm_bound({"limit": "PT3H"}, lambda: "after receipt HC.x (7 so far)",
                 out=said.append, kill_f=lambda: acts.append("kill"),
                 exit_f=lambda code: acts.append(code),
                 timer_f=lambda secs, f: fired.update(secs=secs, f=f))
    assert fired["secs"] == 10800.0
    fired["f"]()
    assert acts == ["kill", NT.EXIT_AT_LIMIT]
    assert "PT3H" in said[0] and "after receipt HC.x (7 so far)" in said[0]
    assert NT.result_name(NT.EXIT_AT_LIMIT) == "ENDED ITSELF AT ITS LIMIT (0x3)"


def test_a_step_that_cannot_be_read_still_fires():
    acts = []
    fired = {}
    NT.arm_bound({"limit": "PT1S"}, lambda: 1 / 0, out=lambda s: acts.append(s),
                 kill_f=lambda: None, exit_f=acts.append, timer_f=lambda s, f: fired.update(f=f))
    fired["f"]()
    assert acts[-1] == NT.EXIT_AT_LIMIT and "step unreadable" in acts[0]


def _alive(pid: int) -> bool:
    import psutil
    try:
        return psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


@pytest.mark.skipif(sys.platform != "win32", reason="the estate's tree-kill is taskkill")
def test_plant_a_hung_pool_is_ended_whole(tmp_path):
    """The 11-13 shape: a stand-in nightly whose child hangs with a child of its own
    (the xdist pool). A timeout alone leaves the grandchild alive (the note's E-1);
    end_descendants takes the whole subtree."""
    pidf = tmp_path / "gc.pid"
    hung = ("import subprocess,sys,time; "
            "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']); "
            f"open(r'{pidf}','w').write(str(p.pid)); time.sleep(120)")
    nightly = subprocess.Popen([sys.executable, "-c",
                                f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{hung!r}]); time.sleep(120)"])
    try:
        for _ in range(100):
            if pidf.exists() and pidf.read_text():
                break
            time.sleep(0.1)
        gc = int(pidf.read_text())
        assert _alive(gc)
        ended = NT.end_descendants(nightly.pid)
        assert len(ended) == 1
        for _ in range(50):
            if not _alive(gc):
                break
            time.sleep(0.1)
        assert not _alive(gc), "the grandchild survived: the tree was not ended"
    finally:
        subprocess.run(["taskkill", "/PID", str(nightly.pid), "/T", "/F"], capture_output=True)


def test_the_runner_arms_the_bound_before_the_first_step():
    src = (Path(__file__).resolve().parents[1] / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    main = src[src.index("def main()"):]
    assert main.index("arm_bound(") < main.index("run_self_test(")
