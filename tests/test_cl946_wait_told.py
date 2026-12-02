"""F257 / CL-946 (option O6): the close queue measures its own lag and tells a submitter the wait.

THE GAP (R3): `submit` said QUEUED and `status` listed jobs; nothing measured the lag, read the queue's service rate,
or told a session how long its verdict would take (research/R-CL946-close-queue-backlog.md section 1, O6;
research/R-CL946-O6-wait-figures.md). The plant is the first test: on the code before this build it fails, because
nothing reads a depth or a rate. The twin is the healthy path the plant shares: an empty window gives NO estimate
rather than a made-up one.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import close_queue as CQ  # noqa: E402

NOW = "2026-11-20T12:00:00Z"


def _sub(jid, t, **kw):
    return {"event": "submitted", "id": jid, "cluster": f"C-{jid}", "session": "S", "at_head": "abc", "t": t, **kw}


def _record():
    """Two closes ended in the window (one CLOSED, one after its last death), one ended before it; one running;
    four queued, one of them held stale; the job under test is the third queued."""
    rows = [
        _sub("old", "2026-11-01T00:00:00Z"),
        {"event": "started", "id": "old", "t": "2026-11-01T01:00:00Z"},
        {"event": "finished", "id": "old", "outcome": "CLOSED", "t": "2026-11-02T00:00:00Z"},   # outside the window
        _sub("a", "2026-11-15T00:00:00Z"),
        {"event": "started", "id": "a", "t": "2026-11-16T00:00:00Z"},
        {"event": "finished", "id": "a", "outcome": "CLOSED", "t": "2026-11-17T00:00:00Z"},     # lag 48 h
        _sub("b", "2026-11-14T00:00:00Z"),
    ]
    for k in range(CQ.MAX_ATTEMPTS):                     # dies MAX_ATTEMPTS times: only the last one ends it
        rows += [{"event": "started", "id": "b", "t": f"2026-11-1{5 + k}T01:00:00Z"},
                 {"event": "finished", "id": "b", "outcome": "DIED", "t": f"2026-11-1{5 + k}T02:00:00Z"}]
    rows += [
        _sub("r", "2026-11-18T00:00:00Z"),
        {"event": "started", "id": "r", "t": "2026-11-19T00:00:00Z"},
        _sub("q1", "2026-11-18T06:00:00Z"),
        _sub("q2", "2026-11-18T07:00:00Z"),
        {"event": "staled", "id": "q2", "rows": ["CL-1"], "t": "2026-11-19T00:00:00Z"},
        _sub("me", "2026-11-19T00:00:00Z"),
        _sub("q4", "2026-11-19T06:00:00Z"),
    ]
    return rows


def test_the_wait_is_read_from_the_record_and_told_as_a_rate():
    """PLANT. Depth, rates, lag and an estimate, from the record alone."""
    fig = CQ.wait_figures(_record(), now_t=NOW, job_id="me", window_days=7)
    assert fig["ahead"] == 1 and fig["held_stale"] == 1        # q1 starts first; q2 is skipped while stale
    assert fig["running"] == 1
    assert fig["ended"] == 2                                   # a, and b at its LAST death; not `old`
    assert fig["ended_per_day"] == pytest.approx(2 / 7)
    assert fig["submitted_per_day"] == pytest.approx(7 / 7)   # a, b, r, q1, q2, me, q4
    assert fig["median_lag_h"] == pytest.approx((48 + 3 * 24 + 2) / 2)   # a 48 h; b 2026-11-14 to 11-17T02
    assert fig["estimate_days"] == pytest.approx((1 + 1 + 1) / (2 / 7))
    text = "\n".join(CQ.wait_lines(fig))
    assert "1 close(s) start before this one" in text and "NOT a promise" in text


def test_an_empty_window_gives_no_estimate_rather_than_a_made_up_one():
    """TWIN. Same path, nothing ended in the window: the figure is None and the line says so."""
    rows = [r for r in _record() if r.get("event") != "finished"]
    fig = CQ.wait_figures(rows, now_t=NOW, job_id="me", window_days=7)
    assert fig["ended"] == 0 and fig["estimate_days"] is None and fig["median_lag_h"] is None
    assert "cannot be estimated" in "\n".join(CQ.wait_lines(fig))


def test_a_death_with_runs_left_or_a_machine_stop_ends_nothing():
    rows = [_sub("d", "2026-11-18T00:00:00Z"),
            {"event": "started", "id": "d", "t": "2026-11-18T01:00:00Z"},
            {"event": "finished", "id": "d", "outcome": "DIED", "t": "2026-11-18T02:00:00Z"},
            {"event": "started", "id": "d", "t": "2026-11-18T03:00:00Z"},
            {"event": "finished", "id": "d", "outcome": "DIED", "env": CQ.MACHINE_STOP, "t": "2026-11-18T04:00:00Z"}]
    assert CQ._verdict_ends(rows) == []
    assert CQ.fold(rows)["d"].state == CQ.QUEUED            # the same reading `fold` makes


def test_a_kept_place_is_counted_where_the_runner_starts_it():
    rows = [_sub("x", "2026-11-18T00:00:00Z"),
            {"event": "staled", "id": "x", "rows": ["CL-9"], "t": "2026-11-18T01:00:00Z"},
            {"event": "canceled", "id": "x", "stale": ["CL-9"], "t": "2026-11-18T02:00:00Z"},
            _sub("y", "2026-11-18T03:00:00Z"),
            _sub("x2", "2026-11-19T00:00:00Z", place_of="x")]
    assert CQ.wait_figures(rows, now_t=NOW, job_id="x2")["ahead"] == 0
    assert CQ.wait_figures(rows, now_t=NOW, job_id="y")["ahead"] == 1


def test_a_running_close_is_told_so_and_not_given_an_estimate():
    fig = CQ.wait_figures(_record(), now_t=NOW, job_id="r")
    assert fig["state"] == CQ.RUNNING and fig["estimate_days"] is None
    assert "running now" in "\n".join(CQ.wait_lines(fig))


def _tool():
    spec = importlib.util.spec_from_file_location("cq_tool_cl946", ROOT / "tools" / "close_queue.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_tool_tells_the_wait_and_never_fails_on_it(tmp_path):
    tool = _tool()
    p = tmp_path / "close_queue.jsonl"
    for r in _record():
        CQ.write(p, r)
    lines = tool.told_wait(p, "me", NOW)
    assert lines[0].startswith("WAIT: 1 close(s)")
    bad = tool.told_wait(tmp_path, "me", "not a time")     # a directory and a bad clock: told, not raised
    assert len(bad) == 1 and bad[0].startswith("WAIT:")
