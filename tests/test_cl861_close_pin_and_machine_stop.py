"""F140 / CL-861 — a close's FIRST run on a stale pin, and a machine stop read as the close dying
(`research/R-CL861-first-run-pin-and-machine-stop.md`, pre-registration P1-P4). Each clause: a RED plant, the code
as it was, run through the same assertion as its GREEN twin, the shipped code."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import close_queue as CQ

REPO = Path(__file__).resolve().parents[1]
PIN, TIP, AWAY = "f301232f" + "a" * 32, "b4f12a5b" + "b" * 32, "9999eeee" + "c" * 32


def _tool():
    spec = importlib.util.spec_from_file_location("close_queue_tool_cl861", REPO / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _carries(pin, tip):
    """The line: PIN is an ancestor of TIP; AWAY is on no line the tip carries."""
    return pin == PIN and tip == TIP


def _submit(path, jid="F1-J1", at=PIN, **extra):
    CQ.write(path, {"event": "submitted", "id": jid, "cluster": "F1-X", "session": "A1", "at_head": at,
                    "t": "2026-11-17T00:47:00Z", **extra})
    return CQ.fold(CQ.read(path))[jid]


# ------------------------------------------------------------------ P1: a first run starts at the tip
def _assert_first_run_at_tip(repin, path, job):
    assert repin(path, job, TIP, lambda: "2026-11-19T11:00:00Z", _carries) == TIP


def test_p1_plant_a_first_run_keeps_its_stale_submit_pin(tmp_path):
    path = tmp_path / "q.jsonl"
    job = _submit(path)
    with pytest.raises(AssertionError):                       # the code before: a first close keeps its pin
        _assert_first_run_at_tip(lambda p, j, tip, now, carries: j.at_head if not j.rerun_of else tip, path, job)


def test_p1_twin_a_first_run_moves_to_the_tip_and_the_record_says_so(tmp_path):
    tool, path = _tool(), tmp_path / "q.jsonl"
    job = _submit(path)
    _assert_first_run_at_tip(tool.repin_at_start, path, job)
    rep = [r for r in CQ.read(path) if r["event"] == "repinned"]
    assert len(rep) == 1 and rep[0]["from"] == PIN and rep[0]["at_head"] == TIP and "CL-861" in rep[0]["by"]
    assert CQ.fold(CQ.read(path))["F1-J1"].at_head == TIP     # status and report read the repin
    assert tool.repin_at_start(path, job, TIP, lambda: "t", _carries) == TIP
    assert len([r for r in CQ.read(path) if r["event"] == "repinned"]) == 1   # a retry at the same tip: no row


def test_p1_a_rerun_still_moves_as_cl673_ruled(tmp_path):
    tool, path = _tool(), tmp_path / "q.jsonl"
    job = _submit(path, "F1-J2", rerun_of="F1-J1")
    assert tool.repin_at_start(path, job, TIP, lambda: "t", _carries) == TIP


def test_p1_an_explicit_at_is_kept_and_recorded_at_submit(tmp_path):
    tool, path = _tool(), tmp_path / "q.jsonl"
    job = _submit(path, explicit_at=True)
    assert job.explicit_at
    assert tool.repin_at_start(path, job, TIP, lambda: "t", _carries) == PIN
    assert not [r for r in CQ.read(path) if r["event"] == "repinned"]
    row = CQ.submit(tmp_path / "s.jsonl", cluster="F2-Y", session="A1", owner="A1", state="OPEN", at_head=PIN,
                    t="2026-11-19T11:00:00Z", preflight=[], explicit_at=True)
    assert row["explicit_at"] is True
    row = CQ.submit(tmp_path / "s.jsonl", cluster="F3-Z", session="A1", owner="A1", state="OPEN", at_head=PIN,
                    t="2026-11-19T11:00:00Z", preflight=[])
    assert "explicit_at" not in row                          # the row is unchanged when no --at was given


@pytest.mark.parametrize("tip, carries", [
    (None, _carries),                                        # the tip could not be read
    (PIN, _carries),                                         # already at the tip
    (PIN[:10], _carries),                                    # the same commit, spelled short
])
def test_p1_nothing_moves_when_there_is_nowhere_to_move(tmp_path, tip, carries):
    tool, path = _tool(), tmp_path / "q.jsonl"
    job = _submit(path)
    assert tool.repin_at_start(path, job, tip, lambda: "t", carries) == PIN
    assert not [r for r in CQ.read(path) if r["event"] == "repinned"]


def test_p1_the_runner_asks_the_tip_for_every_run_and_a_failed_lookup_keeps_the_pin(monkeypatch):
    tool = _tool()
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    start = src[src.index("    def start(job: CQ.Job) -> dict:"):src.index("    def alive(job: CQ.Job)")]
    assert "repin_at_start(path, job, " in start and "if job.rerun_of" not in start and "job.at_head" not in start
    monkeypatch.setattr(tool.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("no git")))
    assert tool._quiet(tool.working_tip, Path(".")) is None
    assert tool._quiet(tool._carries_in, Path("."), PIN, TIP) is None


# ------------------------------------------------------------------ P2: never past the pin's own commits
def _assert_kept_off_the_line(repin, path, job):
    assert repin(path, job, TIP, lambda: "t", lambda a, b: a == PIN) == AWAY


def test_p2_plant_an_unchecked_move_carries_a_pin_the_tip_lacks(tmp_path):
    path = tmp_path / "q.jsonl"
    job = _submit(path, at=AWAY)
    with pytest.raises(AssertionError):                       # a move that never asks whether the tip carries it
        _assert_kept_off_the_line(lambda p, j, tip, now, carries: tip, path, job)


def test_p2_twin_a_pin_the_tip_does_not_carry_is_kept(tmp_path):
    tool, path = _tool(), tmp_path / "q.jsonl"
    job = _submit(path, at=AWAY)
    _assert_kept_off_the_line(tool.repin_at_start, path, job)
    assert not [r for r in CQ.read(path) if r["event"] == "repinned"]


# ------------------------------------------------------------------ P3: a machine stop is not the close dying
BOOT = 1_000_000.0


def _three_deaths(path, created, boot):
    _submit(path)
    for n in range(CQ.MAX_ATTEMPTS):
        CQ.tick(path, alive=lambda j: False, read_output=lambda j: "red cause: locating x over 9 commit(s)\n",
                start=lambda j: {"pid": 40 + n, "create_time": created, "output": "o"},
                now=lambda: f"2026-11-19T0{n}:00:00Z", **({"boot_time": boot} if boot is not None else {}))
    CQ.tick(path, alive=lambda j: False, read_output=lambda j: "", start=lambda j: {"pid": 99, "output": "o"},
            now=lambda: "2026-11-19T09:00:00Z", cap=0, **({"boot_time": boot} if boot is not None else {}))
    return CQ.fold(CQ.read(path))["F1-J1"]


def _assert_requeued(job):
    assert (job.state, job.attempts, job.env_deaths) == (CQ.QUEUED, CQ.MAX_ATTEMPTS, CQ.MAX_ATTEMPTS), job


def test_p3_plant_machine_stops_spend_the_cap_and_hand_the_close_back(tmp_path, monkeypatch):
    monkeypatch.setattr(CQ, "_machine_stop", lambda job, boot_time: None)   # the code before: no such reading
    job = _three_deaths(tmp_path / "q.jsonl", BOOT - 60, BOOT)
    with pytest.raises(AssertionError):
        _assert_requeued(job)
    assert (job.state, job.outcome) == (CQ.DONE, CQ.DIED)


def test_p3_twin_a_machine_stop_is_DIED_ENV_and_queued_again(tmp_path):
    path = tmp_path / "q.jsonl"
    job = _three_deaths(path, BOOT - 60, BOOT)
    _assert_requeued(job)
    fin = [r for r in CQ.read(path) if r["event"] == "finished"]
    assert all(r["outcome"] == CQ.DIED and r["env"] == CQ.MACHINE_STOP and r["boot_time"] == BOOT for r in fin)
    assert len(fin) == CQ.MAX_ATTEMPTS                        # every death is still on the record


@pytest.mark.parametrize("created, boot", [
    (BOOT + 60, BOOT),          # created after the boot: the close died by itself
    (None, BOOT),               # no create_time on the row: cannot be proven
    (BOOT - 60, None),          # no boot time read: tick behaves exactly as before
])
def test_p3_a_death_not_proven_a_machine_stop_still_spends_the_cap(tmp_path, created, boot):
    job = _three_deaths(tmp_path / "q.jsonl", created, boot)
    assert (job.state, job.outcome, job.env_deaths) == (CQ.DONE, CQ.DIED, 0)
    assert all("env" not in r for r in CQ.read(tmp_path / "q.jsonl") if r["event"] == "finished")


def test_p3_a_verdict_is_never_relabelled(tmp_path):
    path = tmp_path / "q.jsonl"
    _submit(path)
    CQ.tick(path, alive=lambda j: False, read_output=lambda j: "", now=lambda: "t0", boot_time=BOOT,
            start=lambda j: {"pid": 1, "create_time": BOOT - 60, "output": "o"})
    CQ.tick(path, alive=lambda j: False, read_output=lambda j: "NOT CLOSED: F1-X stays OPEN\n", now=lambda: "t1",
            boot_time=BOOT, start=lambda j: {}, cap=0)
    fin = [r for r in CQ.read(path) if r["event"] == "finished"][-1]
    assert fin["outcome"] == CQ.NOT_CLOSED and "env" not in fin  # a cause never changes a verdict (R-F91-7)


def test_p4_the_runner_passes_the_boot_time_into_the_pure_tick():
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    assert "boot_time=_quiet(_boot_time)" in src
    tool = _tool()
    assert isinstance(tool._boot_time(), float)


def test_the_submit_records_an_explicit_at(monkeypatch, tmp_path):
    tool = _tool()
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import session_binding as SB
    calls = []
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(HC, "verify", lambda *a, **k: {})
    monkeypatch.setattr(HC, "head_commit", lambda: TIP)
    monkeypatch.setattr(AS, "current", lambda *a, **k: SimpleNamespace(session="A1", state="OPEN", key="F1-X#1"))
    monkeypatch.setattr(AS, "load", lambda *a, **k: {})
    monkeypatch.setattr(tool, "_live", lambda: tmp_path)
    monkeypatch.setattr(tool, "working_tip", lambda live: TIP)
    monkeypatch.setattr(tool, "ensure_runner", lambda live=None: True)
    monkeypatch.setattr(tool, "_submit_context", lambda s: None)
    monkeypatch.setattr(tool, "submit_hand", lambda *a, **k: [])
    monkeypatch.setattr(tool.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=TIP + "\n", returncode=0))
    monkeypatch.setattr(CQ, "submit", lambda *a, **k: calls.append(k) or {"id": "F1-J1"})
    assert tool.cmd_submit(SimpleNamespace(cluster="F1-X", session="A1", at="abc1234")) == 0
    assert tool.cmd_submit(SimpleNamespace(cluster="F1-X", session="A1", at=None)) == 0
    assert [c["explicit_at"] for c in calls] == [True, False]
