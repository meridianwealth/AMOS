"""F53 / CL-747 (session A10, 2026-11-17): S1-4's gate run is re-run on a
schedule, so the reading cannot age out of the stage-exit evidence by neglect.
Research: research/R-F53-cl740-745-746-747.md section B."""
from __future__ import annotations

import json
import os
import types

from adaptive_apex.health import milestone_score as M
from adaptive_apex.scenarios import gate_refresh as GR

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run(root, folder, day, passed=False):
    p = os.path.join(root, folder, f"m14_gate_run_{day}.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"gate": {"passed": passed, "reasons": [f"run {day}"]}}, fh)


def _fake_runner(day_written):
    def runner(root, run_on):
        _run(root, os.path.join("data", "gate"), day_written)
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    return runner


def _log(root):
    with open(os.path.join(root, GR.LOG_REL), encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def test_plant_a_gate_run_older_than_the_shelf_life_is_refreshed_not_left_stale(tmp_path):
    """RED on HEAD: nothing re-ran the gate, so the 2026-08-08 run stayed the
    newest and S1-4 read STALE indefinitely."""
    root = str(tmp_path)
    _run(root, os.path.join("artifacts", "gate"), "2026-08-08")
    row = GR.refresh(root, "2026-11-17", runner=_fake_runner("2026-11-17"))
    assert row["ran"] and row["rc"] == 0
    assert row["path"] == "data/gate/m14_gate_run_2026-11-17.json"
    r = M.read_stage1_gate(root, "2026-11-17", "precision and value-weighted recall gates passed")
    r = M._stale(r, "2026-11-17")
    assert (r.state, r.as_of) == ("NOT_MET", "2026-11-17"), r.detail
    assert "run 2026-11-17" in r.detail


def test_twin_a_fresh_run_is_not_rerun(tmp_path):
    root = str(tmp_path)
    _run(root, os.path.join("data", "gate"), "2026-11-14")
    calls = []
    row = GR.refresh(root, "2026-11-17", runner=lambda *a: calls.append(a))
    assert not row["ran"] and row["due"] is None and calls == []
    assert _log(root)[-1]["due"] is None


def test_the_cadence_is_a_week_and_a_hand_run_counts(tmp_path):
    root = str(tmp_path)
    assert GR.due(root, "2026-11-17") == "no gate run on record"
    _run(root, os.path.join("artifacts", "gate"), "2026-11-10")
    assert GR.due(root, "2026-11-16") is None
    assert "7 days old" in GR.due(root, "2026-11-17")
    assert GR.REFRESH_DAYS * 12 < M.SHELF_LIFE_DAYS


def test_a_failing_run_is_a_row_never_a_crash(tmp_path):
    root = str(tmp_path)

    def boom(root_, run_on):
        raise OSError("disk gone")
    row = GR.refresh(root, "2026-11-17", runner=boom)
    assert row["ran"] and row["rc"] == -1 and "disk gone" in row["tail"]
    bad = GR.refresh(root, "2026-11-18", runner=lambda r, d: types.SimpleNamespace(
        returncode=3, stdout="trace", stderr="Error"))
    assert bad["rc"] == 3 and bad["path"] is None and "Error" in bad["tail"]
    assert [x["rc"] for x in _log(root)] == [-1, 3]


def test_a_run_dated_after_run_on_is_not_seen(tmp_path):
    root = str(tmp_path)
    _run(root, os.path.join("data", "gate"), "2026-11-20", passed=True)
    _run(root, os.path.join("artifacts", "gate"), "2026-11-01")
    assert GR.newest_run(root, "2026-11-17") == "2026-11-01"
    r = M.read_stage1_gate(root, "2026-11-17", "x")
    assert r.as_of == "2026-11-01"


def test_the_refresh_runs_the_gates_own_script_into_the_live_store():
    assert GR.SCRIPT == __import__("pathlib").Path(REPO, "scripts", "m14_gate_score.py")
    assert str(GR.GATE_REFRESH_DIR).replace("\\", "/") == "data/gate"
    with open(os.path.join(REPO, ".gitignore"), encoding="utf-8") as fh:
        assert "/data/gate/" in fh.read().split()


def test_the_nightly_refreshes_before_the_scorer_reads():
    with open(os.path.join(REPO, "scripts", "run_health_checker.py"), encoding="utf-8") as fh:
        src = fh.read()
    assert 0 < src.index("_gate_refresh(\".\", run_on)") < src.index("receipts.append(milestone_receipt(")
