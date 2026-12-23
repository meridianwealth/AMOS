"""F08 / CL-1555 (session A9, 2026-12-23): the phase ledger's job, scheduled.

THE GAP (R3; research/R-CL1555-phase-ledger-scheduled.md): `scripts/run_phase_ledger.py` (R-CL77-2 W1b)
was a one-shot that no standing loop or schedule ran, so the sweep's capped looks were never continued and
no phase-end BHY record would be written at a quarter boundary. Registering it needs more than the entry:
the snapshot folder was U-UNCLASSIFIED (open to `git clean -fd` / `git stash -u`), `close_phase` checks
and then appends with no lock held across both, so two jobs could double-close a phase, and the runner was
unclassed.

THE PLANTS (`test_plant_*`, RED on d8fd3436): the loop is registered, alarmed and in the ghost pattern;
the runner classes with its library; the snapshot folder takes a leaving class; a second job is refused
and closes nothing; the continuous loop reads the next day at its edge and closes the ended phase; a
cycle that raises is a recorded row and the loop goes on; every row carries the release.
THE TWINS (`test_twin_*`): sequential cycles both run (the lock is released); a store outside the
snapshot folder keeps its old class; the one-shot still returns 0 and writes one row.
"""
from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / "scripts"), str(REPO / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

from adaptive_apex.governance import live_stores as LS  # noqa: E402
from adaptive_apex.governance import trading_constraint as TC  # noqa: E402
from adaptive_apex.governance.locked_append import pair_lock  # noqa: E402
from adaptive_apex.research import phase_ledger as PL  # noqa: E402

import run_phase_ledger as job  # noqa: E402
from test_cl77_2_phase_ledger import _three_looks  # noqa: E402


def _rows(state):
    p = Path(state) / PL.CONTINUATION_BASENAME
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def _control_rows(state):
    p = Path(state) / PL.CONTROL_BASENAME
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


# --------------------------------------------------------------------------- plants
def test_plant_the_job_is_a_registered_daily_loop_in_the_ghost_pattern():
    import scripts.daemon_manager as dm
    argv, log = dm.LOOPS["phase_ledger"]
    assert argv[0] == "scripts/run_phase_ledger.py"
    assert "--continuous" in argv and dm.LAUNCH_DATE in argv
    assert argv[argv.index("--interval-seconds") + 1] == "86400"
    assert LS.classify(log.replace("\\", "/")) == LS.L
    src = Path(dm.__file__).read_text(encoding="utf-8")
    assert "run_phase_ledger\\\\.py" in src


def test_plant_the_job_is_a_runtime_reach_root_armed_in_its_main_block():
    from adaptive_apex.health import runtime_reach as rr
    from test_cl1339_runtime_reach_roots import _main_block_calls
    assert "phase_ledger" in rr.ROOTS
    assert _main_block_calls(REPO / "scripts" / "run_phase_ledger.py") == (["phase_ledger"], [])


def test_plant_the_runner_classes_with_the_library_it_drives():
    assert TC.stages_of("adaptive_apex/research/phase_ledger.py") == (1,)
    assert TC.stages_of("scripts/run_phase_ledger.py") == (1,)


def test_plant_the_snapshot_folder_leaves_git_at_birth():
    p = "data/loop_state/phase_snapshots/2026-Q4/SCREEN-X.npz"
    assert LS.classify(p) == LS.M
    assert "data/loop_state/phase_snapshots/" in LS.leaving_prefixes()
    assert "/data/loop_state/phase_snapshots/" in LS.gitignore_block([]).splitlines()
    for s in (PL.INDEX_BASENAME, PL.CONTROL_BASENAME, PL.CONTINUATION_BASENAME):
        assert LS.classify(f"data/loop_state/{s}") in LS.LEAVES, s


def test_plant_a_second_job_is_refused_and_closes_nothing(tmp_path):
    _three_looks(tmp_path, run_on="2026-12-20")
    held, release = threading.Event(), threading.Event()

    def holder():
        with pair_lock(tmp_path / job.JOB_LOCK, timeout=5.0):
            held.set()
            release.wait(10.0)

    t = threading.Thread(target=holder)
    t.start()
    try:
        assert held.wait(5.0)
        rep = job.run_cycle(tmp_path, "2027-01-02", lock_timeout=0.05)
    finally:
        release.set()
        t.join()
    assert "refused" in rep and "phase" not in rep
    assert _control_rows(tmp_path) == []
    assert _rows(tmp_path)[-1]["refused"]


def test_plant_the_continuous_loop_reads_the_next_day_at_its_edge_and_closes_the_quarter(tmp_path):
    _three_looks(tmp_path, run_on="2026-12-20")
    slept, days = [], iter(["2027-01-02"])
    rc = job.main(["--run-on", "2026-12-31", "--state", str(tmp_path), "--continuous",
                   "--interval-seconds", "86400", "--budget-draws", "0"],
                  sleep=slept.append, today=lambda: next(days), cycles=2)
    assert rc == 0 and slept == [86400]
    rows = _rows(tmp_path)
    assert [r["on"] for r in rows] == ["2026-12-31", "2027-01-02"]
    assert rows[0]["closed"] == [] and len(rows[1]["closed"]) == 1
    assert [r["phase"] for r in _control_rows(tmp_path)] == ["2026-Q4"]


def test_plant_a_cycle_that_raises_is_a_row_and_the_loop_goes_on(tmp_path, monkeypatch):
    _three_looks(tmp_path, run_on="2026-12-20")
    real, calls = PL.nightly, []

    def flaky(state, **kw):
        calls.append(kw["on"])
        if len(calls) == 1:
            raise OSError("disk said no")
        return real(state, **kw)

    monkeypatch.setattr(job.PL, "nightly", flaky)
    days = iter(["2027-01-03"])
    assert job.main(["--run-on", "2027-01-02", "--state", str(tmp_path), "--continuous"],
                    sleep=lambda s: None, today=lambda: next(days), cycles=2) == 0
    rows = _rows(tmp_path)
    assert rows[0]["error"].startswith("OSError") and rows[1]["phase"] == "2027-Q1"
    assert [r["phase"] for r in _control_rows(tmp_path)] == ["2026-Q4"]


def test_plant_every_row_carries_the_release(tmp_path):
    _three_looks(tmp_path, run_on="2026-12-20")
    job.run_cycle(tmp_path, "2026-12-21", budget_draws=0)
    assert all("release" in r for r in _rows(tmp_path))


# --------------------------------------------------------------------------- twins
def test_twin_sequential_cycles_both_run_the_lock_is_released(tmp_path):
    _three_looks(tmp_path, run_on="2026-12-20")
    a = job.run_cycle(tmp_path, "2027-01-02", budget_draws=0, lock_timeout=0.05)
    b = job.run_cycle(tmp_path, "2027-01-03", budget_draws=0, lock_timeout=0.05)
    assert "refused" not in a and "refused" not in b
    assert len(a["closed"]) == 1 and b["closed"] == []
    assert len(_control_rows(tmp_path)) == 1


def test_twin_a_store_outside_the_snapshot_folder_keeps_its_class():
    before = LS.census_class("data/loop_state/phase_snapshots_other.npz")
    assert LS.classify("data/loop_state/phase_snapshots_other.npz") == before


def test_twin_the_one_shot_still_returns_zero_and_writes_one_row(tmp_path):
    _three_looks(tmp_path, run_on="2026-12-20")
    assert job.main(["--on", "2026-12-21", "--state", str(tmp_path), "--budget-draws", "0"]) == 0
    rows = _rows(tmp_path)
    assert len(rows) == 1 and rows[0]["phase"] == "2026-Q4"
