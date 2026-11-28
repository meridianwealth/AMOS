"""F257 / CL-946: trial E, three close slots for a bounded, pre-registered period (PROVISIONAL R-CL946-2).

Pre-registered in research/R-CL946-close-queue-backlog.md section 12 (6f9926cb); built provisionally under
Hussain's direction of 2026-11-20 (ledger 0766b79b). The runner takes TRIAL_SLOTS closes at once inside the trial,
tags every started run with how many runs were active (the new one included), and returns to CLOSE_SLOTS by itself
at TRIAL_RUNS three-wide starts, at TRIAL_ENDS, or at a recorded `trial_stopped` row, whichever comes first.
"""
from __future__ import annotations

from adaptive_apex.governance import close_queue as CQ

IN_TRIAL = "2026-11-21T00:00:00Z"
AFTER = "2026-11-25T00:00:00Z"


def _submit(path, n):
    for i in range(n):
        CQ.submit(path, cluster=f"F{i}-X", session="s", owner="s", state="OPEN", at_head="abc",
                  t=f"2026-11-20T00:00:{i:02d}Z", preflight=())


def _tick(p, procs, now):
    def start(_j):
        k = 100 + len(procs) + 1
        procs[k] = {"alive": True, "text": ""}
        return {"pid": k, "create_time": 1.0, "output": str(k)}

    return CQ.tick(p, alive=lambda j: procs[j.pid]["alive"], start=start,
                   read_output=lambda j: procs[j.pid]["text"], now=lambda: now)


def _running(left):
    return sum(j.state == CQ.RUNNING for j in left)


def test_plant_inside_the_trial_three_closes_run_and_each_start_says_how_many_ran(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, 4)
    left = _tick(p, {}, IN_TRIAL)
    assert _running(left) == CQ.TRIAL_SLOTS == 3
    tags = [r["concurrent"] for r in CQ.read(p) if r.get("event") == "started"]
    assert tags == [1, 2, 3]


def test_plant_the_trial_ends_by_itself_at_its_run_count(tmp_path):
    p = tmp_path / "q.jsonl"
    for k in range(CQ.TRIAL_RUNS):
        CQ.write(p, {"event": "started", "id": f"old{k}", "concurrent": CQ.TRIAL_SLOTS, "t": "2026-11-20T12:00:00Z"})
    _submit(p, 4)
    assert CQ.slots(CQ.read(p), IN_TRIAL) == CQ.CLOSE_SLOTS
    assert _running(_tick(p, {}, IN_TRIAL)) == CQ.CLOSE_SLOTS


def test_plant_a_recorded_stop_ends_the_trial(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, 4)
    CQ.stop_trial(p, by="amos-assistant", why="R's lower bound above 1.5 at run 10", now="2026-11-21T00:00:00Z")
    assert _running(_tick(p, {}, IN_TRIAL)) == CQ.CLOSE_SLOTS
    assert [r["event"] for r in CQ.read(p)].count(CQ.TRIAL_STOPPED) == 1


def test_twin_after_the_trial_ends_the_queue_runs_as_it_always_did(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, 4)
    left = _tick(p, {}, AFTER)
    assert _running(left) == CQ.CLOSE_SLOTS == 2
    assert [j.cluster for j in left if j.state == CQ.RUNNING] == ["F0-X", "F1-X"]


def test_twin_a_stop_row_is_not_a_job_and_moves_no_close(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, 2)
    before = {k: (j.state, j.cluster) for k, j in CQ.fold(CQ.read(p)).items()}
    CQ.stop_trial(p, by="A13", why="test", now=IN_TRIAL)
    assert {k: (j.state, j.cluster) for k, j in CQ.fold(CQ.read(p)).items()} == before


def test_an_explicit_cap_still_wins_so_existing_callers_keep_their_meaning(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, 4)

    def start(_j):
        return {"pid": 1, "create_time": 1.0, "output": "o"}

    left = CQ.tick(p, alive=lambda j: True, start=start, read_output=lambda j: "", now=lambda: IN_TRIAL, cap=1)
    assert _running(left) == 1


def test_the_trial_constants_are_the_pre_registered_ones():
    assert (CQ.TRIAL_SLOTS, CQ.TRIAL_RUNS, CQ.CLOSE_SLOTS) == (3, 40, 2)
    assert CQ.TRIAL_ENDS == "2026-11-24T16:00:00Z"
