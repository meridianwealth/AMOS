"""F140 / CL-611, RULED by Hussain 2026-11-10 (ledger addendum 1110): a NOT CLOSED close whose every red is PEER or
ENV is re-run ONCE by the runner, re-pinned to the current head, when each red's cause has cleared. Every store here
is a temporary one; no probe runs (the clearing test is injected)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import close_queue as CQ
from tools import close_queue as TCQ

FIN = "2026-11-10T00:00:00Z"
T0 = CQ._epoch(FIN)
NODE = "tests/test_x.py::test_y"


def _job(path, jid="F1-a-1", outcome=CQ.NOT_CLOSED, lines=("BAD T  1 failing test(s)",),
         causes=({"label": "PEER", "red": NODE, "kind": "test"},), extra=None, t="2026-11-09T22:00:00Z"):
    CQ.write(path, {"event": "submitted", "id": jid, "cluster": "F1-X", "session": "S-OWN", "at_head": "a",
                    "t": t, **(extra or {})})
    CQ.write(path, {"event": "started", "id": jid, "pid": 1, "output": "o", "t": "2026-11-09T23:00:00Z"})
    CQ.write(path, {"event": "finished", "id": jid, "outcome": outcome, "lines": list(lines),
                    "causes": list(causes), "attempt": 1, "t": FIN})


def _eligible(path, now=T0 + 60):
    jobs = CQ.fold(CQ.read(path))
    return CQ.rerun_eligible(jobs["F1-a-1"], jobs, now)


def test_a_close_failed_only_on_peer_and_env_reds_is_eligible(tmp_path):
    _job(tmp_path / "r.jsonl", causes=[{"label": "PEER", "red": NODE}, {"label": "ENV", "red": "g.py"}],
         lines=["BAD T  1 failing", "BAD G  gate red"])
    assert _eligible(tmp_path / "r.jsonl") == (True, "")


@pytest.mark.parametrize("kw, why", [
    ({"causes": [{"label": "OWN", "red": NODE}]}, "OWN"),
    ({"causes": [{"label": "PEER", "red": NODE}, {"label": "UNKNOWN", "red": "x"}]}, "UNKNOWN"),
    ({"causes": []}, "no red carries a cause"),
    ({"lines": ["BAD T  x", "BAD A  no addendum"]}, "not only the tests and the gates"),
    ({"lines": []}, "not only the tests and the gates"),
    ({"outcome": CQ.CLOSED}, "only a NOT CLOSED"),
    ({"outcome": CQ.DIED}, "only a NOT CLOSED"),
    ({"extra": {"rerun_of": "F1-z-0"}}, "a re-run is never re-run"),
])
def test_every_ruled_condition_refuses_by_name(tmp_path, kw, why):
    _job(tmp_path / "r.jsonl", **kw)
    ok, got = _eligible(tmp_path / "r.jsonl")
    assert not ok and why in got


def test_outside_the_window_and_after_the_owner_resubmits_it_is_not_rerun(tmp_path):
    p = tmp_path / "r.jsonl"
    _job(p)
    assert not _eligible(p, now=T0 + CQ.RERUN_WINDOW_S + 1)[0]
    CQ.write(p, {"event": "submitted", "id": "F1-b-2", "cluster": "F1-X", "session": "S-OWN", "at_head": "b",
                 "t": "2026-11-10T01:00:00Z"})
    assert "submitted again" in _eligible(p)[1]


def test_the_rerun_is_pinned_to_the_head_carries_its_origin_and_happens_once(tmp_path):
    p = tmp_path / "r.jsonl"
    _job(p)
    j = CQ.fold(CQ.read(p))["F1-a-1"]
    row = CQ.rerun(p, j, head="h1", t="2026-11-10T00:30:00Z")
    assert (row["at_head"], row["rerun_of"], row["session"]) == ("h1", "F1-a-1", "S-OWN")
    assert "CL-611" in row["by"]
    with pytest.raises(CQ.QueueRefused, match="already re-run once"):
        CQ.rerun(p, j, head="h2", t="2026-11-10T00:31:00Z")
    new = CQ.fold(CQ.read(p))[row["id"]]
    assert new.rerun_of == "F1-a-1" and not CQ.rerun_eligible(new, CQ.fold(CQ.read(p)), T0 + 60)[0]


def test_the_runner_queues_and_runs_the_rerun_once_the_causes_clear(tmp_path):
    p = tmp_path / CQ.RECORD_REL
    _job(p)
    code = "print('HANDOFF CHECK F1: PASS'); print('CLOSED F1-X (s, d); the nightly re-verifies it')"
    seen = []
    assert TCQ.run_runner(tmp_path, poll=0, argv_for=lambda j: [sys.executable, "-c", code], watch_code=False,
                          cleared=lambda j: seen.append(j.id) or "h1", clock=lambda: T0 + 60) == 0
    jobs = CQ.fold(CQ.read(p))
    new = [j for j in jobs.values() if j.rerun_of == "F1-a-1"]
    assert seen == ["F1-a-1"] and len(new) == 1
    assert (new[0].state, new[0].outcome, new[0].at_head) == (CQ.DONE, CQ.CLOSED, "h1")


def test_twin_while_the_causes_have_not_cleared_nothing_is_rerun_and_the_window_ends_it(tmp_path):
    p = tmp_path / CQ.RECORD_REL
    _job(p)
    ticks = iter([T0 + 60] + [T0 + CQ.RERUN_WINDOW_S + 1] * 5)
    seen = []
    assert TCQ.run_runner(tmp_path, poll=0, watch_code=False, cleared=lambda j: seen.append(j.id) or None,
                          clock=lambda: next(ticks)) == 0
    assert seen == ["F1-a-1"] and not [j for j in CQ.fold(CQ.read(p)).values() if j.rerun_of]


def test_a_pending_rerun_alone_starts_a_runner(tmp_path, monkeypatch):
    p = tmp_path / CQ.RECORD_REL
    _job(p, t="2026-11-09T22:00:00Z")
    monkeypatch.setattr(TCQ.time, "time", lambda: T0 + 60)
    got = []
    monkeypatch.setattr(TCQ, "launch", lambda home, script: got.append(script))
    assert TCQ.ensure_runner(tmp_path) is True and len(got) == 1


def test_plant_the_runner_reads_one_clock_whatever_the_wall_clock_says(tmp_path, monkeypatch):
    """F140 (session A9, 2026-11-16): the runner's injected `clock` decided eligibility, but the re-run it
    queued was re-checked at the WALL clock (`_now()`). From 2026-11-13, three days after this module's FIN,
    every re-run was refused as outside the window while the frozen clock still called it pending, and with
    poll=0 the runner spun forever. That was the 40-hour close workers of F96 and F114. The wall clock is set
    past the window here, and the loop's passes are counted, so a regression fails instead of hanging."""
    monkeypatch.setattr(TCQ, "_now", lambda: "2026-12-31T00:00:00Z")
    passes = []

    def sleep(_s):
        passes.append(1)
        if len(passes) > 200:
            raise AssertionError("the runner is still looping after 200 passes: two clocks disagree")
    monkeypatch.setattr(TCQ.time, "sleep", sleep)
    p = tmp_path / CQ.RECORD_REL
    _job(p)
    code = "print('HANDOFF CHECK F1: PASS'); print('CLOSED F1-X (s, d); the nightly re-verifies it')"
    assert TCQ.run_runner(tmp_path, poll=0, argv_for=lambda j: [sys.executable, "-c", code], watch_code=False,
                          cleared=lambda j: "h1", clock=lambda: T0 + 60) == 0
    new = [j for j in CQ.fold(CQ.read(p)).values() if j.rerun_of == "F1-a-1"]
    assert len(new) == 1 and new[0].submitted.startswith("2026-11-10")
