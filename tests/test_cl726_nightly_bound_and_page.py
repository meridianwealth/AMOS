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
