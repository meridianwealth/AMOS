"""F140 / CL-572: a session submits its close and is free; the close runs, and its result waits on a record."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from adaptive_apex.governance import close_queue as CQ

REPO = Path(__file__).resolve().parents[1]


def _submit(path, cluster="F1-X", session="s", owner="s", state="OPEN", t="2026-11-06T00:00:01Z", preflight=()):
    return CQ.submit(path, cluster=cluster, session=session, owner=owner, state=state, at_head="abc", t=t,
                     preflight=preflight)


def test_only_the_owner_may_submit_and_nothing_is_written(tmp_path):
    p = tmp_path / "q.jsonl"
    with pytest.raises(CQ.QueueRefused, match="owned by other"):
        _submit(p, session="s", owner="other")
    assert not p.exists()


def test_a_closed_assignment_cannot_be_submitted(tmp_path):
    with pytest.raises(CQ.QueueRefused, match="no OPEN assignment"):
        _submit(tmp_path / "q.jsonl", state="CLOSED")


def test_a_failing_cheap_check_refuses_while_the_session_has_its_context(tmp_path):
    p = tmp_path / "q.jsonl"
    with pytest.raises(CQ.QueueRefused, match="H: no report"):
        _submit(p, preflight=["H: no report"])
    assert not p.exists()


def test_the_preflight_leaves_out_only_the_tests_it_did_not_run():
    v = {"checks": {"R": (True, "ok"), "T": (False, "12 test file(s) selected, NOT RUN"), "H": (False, "no report")}}
    assert CQ.preflight_failures(v) == ["H: no report"]
    v = {"checks": {"T": (False, "no test reaches the cluster's files")}}
    assert CQ.preflight_failures(v) == ["T: no test reaches the cluster's files"]


def test_a_cluster_is_queued_once(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p)
    with pytest.raises(CQ.QueueRefused, match="already QUEUED"):
        _submit(p, t="2026-11-06T00:00:02Z")


@pytest.mark.parametrize("text,word", [
    ("HANDOFF CHECK F1: PASS\nCLOSED F1 (s, d); the nightly re-verifies it\n", CQ.CLOSED),
    ("HANDOFF CHECK F1: FAIL\n  BAD G  x\nNOT CLOSED: F1 stays OPEN to s\n", CQ.NOT_CLOSED),
    ("HANDOFF CHECK F1: PASS\nALREADY CLOSED: F1\n", CQ.ALREADY),
    ("REFUSED: F1 is owned by nobody\n", CQ.REFUSED),
    ("HANDOFF CHECK F1: PASS\n", CQ.DIED),
    ("  gate scripts/mc_a.py: GREEN rc 0 in 1.0 s\n", CQ.DIED),
    ("", CQ.DIED),
])
def test_the_verdict_is_read_from_the_output_alone(text, word):
    assert CQ.read_outcome(text)[0] == word


def test_a_gate_line_saying_closed_is_not_a_verdict():
    assert CQ.read_outcome("  gate scripts/mc_CLOSED .py: RED\nCLOSED-ish\n")[0] == CQ.DIED


def test_the_failing_checks_are_kept_for_the_owner():
    _w, lines = CQ.read_outcome("HANDOFF CHECK F1: FAIL\n  ok R fine\n  BAD G  a gate\n  gate x: RED\nNOT CLOSED: F1\n")
    assert lines == ["HANDOFF CHECK F1: FAIL", "BAD G  a gate", "NOT CLOSED: F1"]


def _tick(p, procs, cap=1):
    n = [100 + len(procs)]

    def start(_j):
        n[0] += 1
        procs[n[0]] = {"alive": True, "text": ""}
        return {"pid": n[0], "create_time": 1.0, "output": str(n[0])}

    return CQ.tick(p, alive=lambda j: procs[j.pid]["alive"], start=start,
                   read_output=lambda j: procs[j.pid]["text"], now=lambda: "2026-11-06T01:00:00Z", cap=cap)


def test_a_close_that_dies_goes_back_and_is_reported_after_its_last_attempt(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p)
    procs = {}
    for attempt in range(1, CQ.MAX_ATTEMPTS + 1):
        left = _tick(p, procs)
        assert left and left[0].state == CQ.RUNNING and left[0].attempts == attempt
        procs[left[0].pid]["alive"] = False
    assert _tick(p, procs) == []
    j = next(iter(CQ.fold(CQ.read(p)).values()))
    assert (j.state, j.outcome, j.attempts) == (CQ.DONE, CQ.DIED, CQ.MAX_ATTEMPTS)


def test_the_cap_holds_and_the_oldest_goes_first(tmp_path):
    p = tmp_path / "q.jsonl"
    for i in range(3):
        _submit(p, cluster=f"F{i}-X", t=f"2026-11-06T00:00:0{i}Z")
    procs = {}
    left = _tick(p, procs, cap=2)
    assert [j.cluster for j in left if j.state == CQ.RUNNING] == ["F0-X", "F1-X"]
    assert [j.cluster for j in left if j.state == CQ.QUEUED] == ["F2-X"]


def test_a_nul_tail_on_the_record_loses_no_job(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p)
    with open(p, "ab") as fh:
        fh.write(b"\x00" * 16)
    _submit(p, cluster="F2-X", t="2026-11-06T00:00:02Z")
    assert sorted(j.cluster for j in CQ.fold(CQ.read(p)).values()) == ["F1-X", "F2-X"]


def test_the_report_routes_a_red_to_its_owner_and_a_close_says_little():
    red = CQ.Job(id="a", cluster="F1-X", session="s", at_head="h", submitted="", outcome=CQ.NOT_CLOSED,
                 lines=["BAD G x"], output="o.txt", attempts=1)
    text = "\n".join(CQ.report_lines(red))
    assert "BAD G x" in text and "hand this back to the owner" in text and "owner s" in text
    ok = CQ.Job(id="b", cluster="F1-X", session="s", at_head="h", submitted="", outcome=CQ.CLOSED, attempts=1)
    assert len(CQ.report_lines(ok)) == 1


def test_a_cleared_session_is_told_only_of_its_own_unrelayed_closes(tmp_path):
    p = tmp_path / "q.jsonl"
    _submit(p, session="s", owner="s")
    _submit(p, cluster="F2-X", session="t", owner="t", t="2026-11-06T00:00:02Z")
    lines = CQ.session_lines(CQ.fold(CQ.read(p)), "s")
    assert len(lines) == 1 and "F1-X QUEUED" in lines[0]
    jid = next(iter(CQ.fold(CQ.read(p))))
    for ev in ({"event": "started", "id": jid, "pid": 1}, {"event": "finished", "id": jid, "outcome": CQ.NOT_CLOSED}):
        CQ.write(p, ev)
    assert "NOT_CLOSED" in CQ.session_lines(CQ.fold(CQ.read(p)), "s")[0]
    CQ.write(p, {"event": "reported", "id": jid})
    assert CQ.session_lines(CQ.fold(CQ.read(p)), "s") == []


def _tool():
    """tools/close_queue.py, by that spelling, so the test selector sees this test reaches it."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("close_queue_tool", REPO / "tools/close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_real_runner_runs_a_real_process_and_settles_it(tmp_path):
    tool = _tool()
    path = tmp_path / CQ.RECORD_REL
    _submit(path)
    code = "print('HANDOFF CHECK F1: PASS'); print('CLOSED F1-X (s, d); the nightly re-verifies it')"
    assert tool.run_runner(tmp_path, poll=0.05, argv_for=lambda j: [sys.executable, "-c", code]) == 0
    j = next(iter(CQ.fold(CQ.read(path)).values()))
    assert (j.state, j.outcome, j.attempts) == (CQ.DONE, CQ.CLOSED, 1)
    assert "CLOSED F1-X" in Path(j.output).read_text(encoding="utf-8")


def test_a_runner_that_died_is_replaced_and_finds_the_close_it_left(tmp_path):
    """The verdict comes from the output, so a close that ended between runners is not read as dead."""
    tool = _tool()
    path = tmp_path / CQ.RECORD_REL
    _submit(path)
    jid = next(iter(CQ.fold(CQ.read(path))))
    out = tmp_path / "left.txt"
    out.write_text("HANDOFF CHECK F1: FAIL\n  BAD T x\nNOT CLOSED: F1\n", encoding="utf-8")
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    CQ.write(path, {"event": "started", "id": jid, "pid": child.pid, "create_time": 1.0, "output": str(out)})
    assert tool.run_runner(tmp_path, poll=0.05) == 0
    j = next(iter(CQ.fold(CQ.read(path)).values()))
    assert j.outcome == CQ.NOT_CLOSED and j.lines[1] == "BAD T x"


def test_a_second_runner_stands_down_while_one_holds_the_lock(tmp_path):
    tool = _tool()
    held = tool._try_runner_lock(tmp_path)
    try:
        assert tool._try_runner_lock(tmp_path) is None
        assert tool.run_runner(tmp_path, poll=0.01) == 0
        _submit(tmp_path / CQ.RECORD_REL)
        assert tool.ensure_runner(tmp_path) is False
    finally:
        held.close()


def test_a_process_is_alive_only_under_the_create_time_on_record():
    tool = _tool()
    me = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
    try:
        time.sleep(0.2)
        real = tool._create_time(me.pid)
        base = dict(id="a", cluster="c", session="s", at_head=None, submitted="", pid=me.pid)
        assert tool.process_alive(CQ.Job(**base, create_time=real))
        assert not tool.process_alive(CQ.Job(**base, create_time=real - 3600))
    finally:
        me.kill()
        me.wait()


def test_the_gate_holds_and_every_plant_turns_it_red():
    gate = REPO / "scripts" / "mc_cl572_close_queue.py"
    ok = subprocess.run([sys.executable, str(gate), "--seed", "5"], capture_output=True, text=True, cwd=REPO)
    assert ok.returncode == 0, ok.stdout[-800:]
    for plant in ("base-of-greens", "closed-counts-as-cover", "cap-ignored", "exit-code-only", "retry-forever",
                  "record-at-side-end", "line-every-minute"):
        r = subprocess.run([sys.executable, str(gate), "--seed", "5", "--plant", plant], capture_output=True, text=True, cwd=REPO)
        assert r.returncode == 1, f"{plant} did not go RED: {r.stdout[-400:]}"


# ---- routing: a new session is told by default (Hussain, 2026-11-06, "put the routing in now") --------------
def _hand_run(env_extra):
    env = {**os.environ, "PYTHONUTF8": "1", **env_extra}
    env.pop(CQ.RUNNER_ENV, None) if not env_extra else None
    return subprocess.run([sys.executable, str(REPO / "tools/handoff_check.py"), "F-NO-SUCH", "--close", "--session", "s"],
                          capture_output=True, text=True, cwd=REPO, env=env, encoding="utf-8").stdout


def test_a_close_run_by_hand_is_told_about_the_queue_and_still_runs():
    out = _hand_run({})
    assert out.startswith("NOTE:") and "tools/close_queue.py submit" in out
    assert "HANDOFF CHECK" in out or "REFUSED" in out, "the note stops nothing"


def test_the_runners_own_close_is_not_told_and_the_note_is_never_read_as_a_verdict():
    assert "NOTE:" not in _hand_run({CQ.RUNNER_ENV: "job"})
    assert CQ.read_outcome("NOTE: " + CQ.ROUTE_LINE + "\n")[0] == CQ.DIED


def test_the_runner_marks_its_closes(tmp_path):
    tool = _tool()
    _submit(tmp_path / CQ.RECORD_REL)
    code = f"import os; print('CLOSED x' if os.environ.get({CQ.RUNNER_ENV!r}) else 'REFUSED no mark')"
    tool.run_runner(tmp_path, poll=0.05, argv_for=lambda j: [sys.executable, "-c", code])
    assert next(iter(CQ.fold(CQ.read(tmp_path / CQ.RECORD_REL)).values())).outcome == CQ.CLOSED


def test_every_new_session_hears_it_from_the_hook_within_its_budget(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("session_start_hook", REPO / "tools/hooks/session_start.py")
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    out = hook.compose({"cwd": str(REPO), "session_id": "x"}, project=str(REPO), env={}, sessions_dir=tmp_path)
    assert CQ.ROUTE_LINE in out


def test_the_drill_names_the_queue_at_the_step_that_says_how_to_close():
    drill = (REPO / "FIX_DRILL.md").read_text(encoding="utf-8")
    step = drill[drill.index("**DONE is verified, not declared.**"):drill.index("It checks six")]
    assert "`tools/close_queue.py submit <cluster> --session <s>`" in step
