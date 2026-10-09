"""F52 / CL-153 — the run-room executor's access errors, and the rewind the
fault row did not name. Pins for `adaptive_apex/runtime/durable_replace.py`,
`adaptive_apex/runtime/executor_record.py`, the executor's guarded lifecycle
and `alerts/rules.executor_faults`. The gate is
`scripts/mc_f52_executor_writes.py`; the research is
`research/R-F52-executor-access-denied.md`.
"""
from __future__ import annotations

import json
import os
import subprocess
import time

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.runtime import command_executor as cx
from adaptive_apex.runtime import durable_replace as dr
from adaptive_apex.runtime import executor_record as xr

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COUNT_ART = ("import os,json;os.makedirs('data/out',exist_ok=True);"
             "open('data/out/count.txt','a').write('x\\n');"
             "open('data/out/art.json','w').write(json.dumps({'ok':1}))")
MAP = {"CMD-OK": cx.Runner("CMD-OK", "run.ok", "ok", ("-c", COUNT_ART),
                           "data/out/art.json", 20, "counts its own runs")}


def _world(tmp_path, n=1):
    root = str(tmp_path)
    charter = os.path.join(root, "charter")
    os.makedirs(os.path.join(charter, "state"))
    with open(cx.inputs_ledger_path(charter), "w", encoding="utf-8") as fh:
        for i in range(n):
            env = {"cmd": "CMD-OK", "nonce": f"n-{i}",
                   "valid_until": "2100-01-01T00:00:00Z"}
            fh.write(json.dumps({"id": f"inp-{i}", "object": "command",
                                 "requester": "hussain", "sim": False,
                                 "payload": json.dumps(env)}) + "\n")
    return root, charter


def _poll(root, charter, **kw):
    return cx.poll_once(root, charter, now=time.time(), clock=time.time,
                        pid=kw.pop("pid", os.getpid()), runner_map=MAP, **kw)


def _execs(root):
    p = os.path.join(root, "data", "out", "count.txt")
    return len(open(p).read().splitlines()) if os.path.exists(p) else 0


def _state(root, rid="run-inp-0"):
    return cx.fold(cx.read_rows(cx.runs_path(root))[0]).get(rid, {})


# ---------------------------------------------------------- durable_replace
def test_describe_keeps_the_path_and_winerror_that_repr_drops():
    exc = PermissionError(13, "Access is denied", r"C:\a.tmp", 5, r"C:\a")
    assert "C:" not in repr(exc)          # the defect: repr hides the path
    d = dr.describe(exc)
    assert "WinError 5" in d and "a.tmp" in d and "-> " in d


def test_a_sharing_refusal_is_retried_and_counted():
    calls = {"n": 0}

    def flaky(src, dst):
        calls["n"] += 1
        if calls["n"] < 3:
            raise PermissionError(13, "Access is denied", src, 5, dst)
    assert dr.replace("s", "d", rename=flaky, sleep=lambda s: None) == 2


def test_a_non_sharing_error_is_not_retried():
    calls = {"n": 0}

    def missing(src, dst):
        calls["n"] += 1
        raise FileNotFoundError(2, "gone", src)
    with pytest.raises(FileNotFoundError):
        dr.replace("s", "d", rename=missing, sleep=lambda s: None)
    assert calls["n"] == 1


def test_an_exhausted_budget_raises_naming_the_destination():
    def never(src, dst):
        raise PermissionError(13, "Access is denied", src, 5, dst)
    with pytest.raises(dr.ReplaceRefused) as ei:
        dr.replace("x.tmp", "hb.json", rename=never, sleep=lambda s: None)
    assert ei.value.attempts == len(dr.RETRY_DELAYS_S)
    assert "hb.json" in dr.describe(ei.value)


def test_the_budget_stays_far_inside_one_poll():
    assert sum(dr.RETRY_DELAYS_S) < 0.1 * cx.POLL_INTERVAL_S


@pytest.mark.skipif(os.name != "nt", reason="Windows share semantics")
def test_a_shared_reader_does_not_block_the_replace(tmp_path):
    p = str(tmp_path / "a.json")
    dr.write_json(p, {"v": 1})
    with dr.open_shared(p) as fh:
        assert dr.write_json(p, {"v": 2}) == 0
        assert json.load(fh) == {"v": 1}    # the reader keeps its snapshot
    assert json.load(open(p)) == {"v": 2}


def test_write_json_leaves_no_temp_file_on_refusal(tmp_path, monkeypatch):
    p = str(tmp_path / "a.json")

    def never(src, dst):
        raise PermissionError(13, "Access is denied", src, 5, dst)
    monkeypatch.setattr(dr, "_rename_once", never)
    with pytest.raises(dr.ReplaceRefused):
        dr.write_json(p, {"v": 1}, sleep=lambda s: None)
    assert os.listdir(tmp_path) == []


def test_the_temp_file_is_private_to_the_process(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(dr, "_rename_once",
                        lambda s, d: (seen.append(s), os.replace(s, d)))
    dr.write_json(str(tmp_path / "a.json"), {})
    assert seen[0].endswith(f".{os.getpid()}.tmp")


# ------------------------------------------------------------- executor
def test_the_command_map_is_not_rewritten_when_unchanged(tmp_path, monkeypatch):
    root = str(tmp_path)
    cx.write_command_map(root, MAP)
    monkeypatch.setattr(dr, "write_json",
                        lambda *a, **k: pytest.fail("rewrote an unchanged map"))
    assert cx.write_command_map(root, MAP) == 0


def test_a_rewound_store_never_runs_a_verified_command_twice(tmp_path):
    """The 2026-10-03 incident: a stash rewound runs.jsonl and the executor
    walked VERIFIED inp-pmu8cmo5y-1 again."""
    root, charter = _world(tmp_path)
    _poll(root, charter)
    assert _state(root)["state"] == "verified" and _execs(root) == 1
    open(cx.runs_path(root), "w").close()           # the git rewind
    s = _poll(root, charter)
    assert _execs(root) == 1
    st = _state(root)
    assert st["state"] == "failed" and "rewound" in st["detail"]
    assert [f["kind"] for f in xr.read_faults(root)] == ["store_rewound"]
    assert s["error"] is None


def test_no_command_runs_unjournalled(tmp_path, monkeypatch):
    root, charter = _world(tmp_path)

    def broken(*a, **k):
        raise PermissionError(13, "Access is denied", "j", 5)
    monkeypatch.setattr(xr, "journal_nonce", broken)
    _poll(root, charter)
    assert _execs(root) == 0
    assert "nonce journal" in _state(root)["detail"]
    assert xr.read_faults(root)[0]["kind"] == "journal_unwritable"


def test_a_failure_before_the_spawn_closes_the_run_never_started(tmp_path, monkeypatch):
    root, charter = _world(tmp_path)
    real = cx.append_row
    hit = {"n": 0}

    def flaky(path, row):
        if row.get("state") == "executing" and not hit["n"]:
            hit["n"] = 1
            raise PermissionError(13, "Access is denied", path, 5)
        return real(path, row)
    monkeypatch.setattr(cx, "append_row", flaky)
    _poll(root, charter)
    st = _state(root)
    assert st["state"] == "failed" and "never ran" in st["detail"]
    assert _execs(root) == 0


def test_the_sweep_closes_a_run_this_pid_left_queued(tmp_path):
    root, charter = _world(tmp_path)
    cx.append_row(cx.runs_path(root), {"id": "run-inp-0", "cmd": "CMD-OK",
                                       "input_id": "inp-0", "nonce": "n-0",
                                       "state": "queued", "pid": os.getpid(),
                                       "t": "x"})
    closed = cx.sweep_stranded(root, pid=os.getpid(), clock=time.time)
    assert len(closed) == 1 and "never started" in closed[0]["detail"]
    assert _state(root)["state"] == "failed"


def test_a_restart_closes_another_pids_queued_run_as_never_started(tmp_path):
    root, _ = _world(tmp_path)
    cx.append_row(cx.runs_path(root), {"id": "run-inp-0", "cmd": "CMD-OK",
                                       "input_id": "inp-0", "nonce": "n-0",
                                       "state": "queued", "pid": 1, "t": "x"})
    closed = cx.reconcile_after_restart(root, pid=os.getpid(),
                                        now=time.time(), clock=time.time)
    assert "never started" in closed[0]["detail"]


def test_a_refused_heartbeat_costs_a_fault_not_the_poll(tmp_path, monkeypatch):
    root, charter = _world(tmp_path)

    def never(*a, **k):
        raise dr.ReplaceRefused("t", cx.heartbeat_path(root),
                                PermissionError(13, "x", "t", 32), 7)
    monkeypatch.setattr(cx, "write_heartbeat", never)
    s = _poll(root, charter)
    assert s["error"] is None and _execs(root) == 1
    kinds = {f["kind"] for f in xr.read_faults(root)}
    assert kinds == {"write_refused"}


def test_a_poll_error_is_described_with_its_path_and_filed(tmp_path, monkeypatch):
    root, charter = _world(tmp_path)

    def boom(*a, **k):
        raise PermissionError(13, "Access is denied", cx.runs_path(root), 5)
    monkeypatch.setattr(cx, "read_rows", boom)
    s = _poll(root, charter)
    assert "runs.jsonl" in s["error"] and "WinError 5" in s["error"]
    assert xr.read_faults(root)[0]["kind"] == "poll_error"


# ------------------------------------------------------------- escalation
def _faults(tmp_path, rows):
    root = str(tmp_path)
    for r in rows:
        xr.record_fault(root, **r)
    return root


def test_an_exhausted_write_escalates_at_p1(tmp_path):
    now = time.time()
    root = _faults(tmp_path, [{"kind": "write_refused", "t": cx._iso(now - 60),
                               "detail": "x", "path": "hb"}])
    c, d = rules.executor_faults(root, now=now)
    assert [x.tier for x in c] == ["P1"] and d == []


def test_one_poll_error_is_not_an_alert_and_three_are(tmp_path):
    now = time.time()
    row = {"kind": "poll_error", "t": cx._iso(now - 60), "detail": "x"}
    one = _faults(tmp_path / "a", [row])
    three = _faults(tmp_path / "b", [row] * 3)
    assert rules.executor_faults(one, now=now)[0] == []
    assert len(rules.executor_faults(three, now=now)[0]) == 1


def test_a_fault_older_than_a_day_is_not_resent(tmp_path):
    now = time.time()
    root = _faults(tmp_path, [{"kind": "store_rewound",
                               "t": cx._iso(now - 2 * 86400), "detail": "x"}])
    assert rules.executor_faults(root, now=now)[0] == []


def test_no_fault_log_is_no_candidate_and_no_diagnostic(tmp_path):
    assert rules.executor_faults(str(tmp_path), now=time.time()) == ([], [])


def test_evaluate_reads_the_executor_fault_log(tmp_path):
    now = time.time()
    root = _faults(tmp_path, [{"kind": "stranded_run", "t": cx._iso(now - 5),
                               "detail": "x"}])
    cands, _ = rules.evaluate(root, now=now, day="2026-10-08")
    assert any(c.key.startswith("executor_fault:stranded_run") for c in cands)


# ------------------------------------------------------------- git
def test_the_journal_and_fault_log_are_outside_git():
    for p in ("data/runs/nonce_journal.jsonl", "data/runs/executor_faults.jsonl",
              "data/runs/executor_heartbeat.json.123.tmp"):
        r = subprocess.run(["git", "check-ignore", "-q", p], cwd=REPO)
        assert r.returncode == 0, f"{p} is not ignored — a stash could rewind it"
