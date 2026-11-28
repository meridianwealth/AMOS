"""F149 / CL-616 role 2, duty 2 — the stall reader (`adaptive_apex/governance/stall_reader.py`).

Each reading has a RED plant (the stall, built in) and a GREEN twin (the same path, healthy). Pure: every
record is synthetic, the clock is a number, no file and no git is read."""
from __future__ import annotations

import ast
import inspect

from adaptive_apex.governance import stall_reader as SR

H = 3600.0
DAY = "2026-11-13"
T0 = SR.day_start(DAY)


def _acts(session, hours):
    return [SR.Activity(session, T0 + h * H, "commit", f"c{i}") for i, h in enumerate(hours)]


def _hands(session, clusters, on=DAY, closed=None):
    return [SR.Hand(c, session, on, closed) for c in clusters]


# a history whose gaps are all 1 h: the p90 threshold is 1 h
HIST = _hands("B", ["F1-OLD"], on="2026-11-12", closed="2026-11-12")
HIST_ACTS = [SR.Activity("B", SR.day_start("2026-11-12") + h * H, "commit") for h in range(0, 11)]


def _read(hands, acts, now_h, registry=None, jobs=(), bound=None):
    return SR.read_all(hands=hands + HIST, activity=acts + HIST_ACTS, jobs=list(jobs), bound=bound or {},
                       registry=registry, now=T0 + now_h * H)


def _kinds(res):
    return [(s.kind, s.session) for s in res["stalls"]]


def test_quantile_is_numpys_linear_rule():
    th = SR.quantile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert abs(th.seconds - 9.1) < 1e-9 and th.n == 10
    assert SR.quantile([]).seconds is None


def test_plant_a_running_session_silent_past_its_history_reads_silent_hand():
    res = _read(_hands("A1", ["F9-X"]), _acts("A1", [1.0]), now_h=11.0, registry={"A1": "LIVE", "B": "LIVE"})
    assert ("SILENT_HAND", "A1") in _kinds(res)
    assert abs(res["hand_threshold"].seconds - H) < 1e-6


def test_twin_the_same_session_active_ten_minutes_ago_is_not_a_stall():
    res = _read(_hands("A1", ["F9-X"]), _acts("A1", [1.0, 10.9]), now_h=11.0, registry={"A1": "LIVE", "B": "LIVE"})
    assert _kinds(res) == []


def test_plant_a_session_holding_six_hands_is_one_reading_and_its_gaps_count_once():
    hands = _hands("A10", [f"F{i}-X" for i in range(6)])
    acts = _acts("A10", [0.5, 1.5, 2.5])
    assert len(SR.activity_gaps(hands, acts)) == 2          # not 12: the measured defect, counted per hand
    res = _read(hands, acts, now_h=11.0, registry={"A10": "LIVE", "B": "LIVE"})
    assert _kinds(res) == [("SILENT_HAND", "A10")]
    assert "6 OPEN hand(s)" in res["stalls"][0].detail


def test_plant_hands_held_by_a_stopped_session_read_stopped_holder_whatever_the_silence():
    res = _read(_hands("prod-07", ["F66-X"]), _acts("prod-07", [10.95]), now_h=11.0, registry={"B": "LIVE"})
    assert _kinds(res) == [("STOPPED_HOLDER", "prod-07")]


def test_twin_with_no_registry_read_nothing_is_called_stopped():
    res = _read(_hands("prod-07", ["F66-X"]), _acts("prod-07", [10.95]), now_h=11.0, registry=None)
    assert _kinds(res) == []


def test_no_history_is_no_threshold_and_never_a_threshold_of_zero():
    res = SR.read_all(hands=_hands("A1", ["F9-X"]), activity=[], jobs=[], bound={},
                      registry={"A1": "LIVE"}, now=T0 + 50 * H)
    assert res["hand_threshold"].seconds is None and res["hand_threshold"].n == 0
    assert _kinds(res) == []
    assert "no history" in res["hand_threshold"].text()


def _job(i, sub_h, fin_h):
    return SR.CloseJob(f"J{i}", f"F{i}-X", "A9", T0 + sub_h * H, None if fin_h is None else T0 + fin_h * H)


def test_plant_a_close_older_than_finished_closes_usually_take_reads_late_close():
    jobs = [_job(i, 0, 2) for i in range(5)] + [_job(9, 1, None)]
    res = _read([], [], now_h=10.0, jobs=jobs)
    assert ("LATE_CLOSE", "A9") in _kinds(res)
    assert abs(res["close_threshold"].seconds - 2 * H) < 1e-6


def test_twin_a_close_younger_than_the_usual_time_is_not_late():
    jobs = [_job(i, 0, 2) for i in range(5)] + [_job(9, 9, None)]
    res = _read([], [], now_h=10.0, jobs=jobs)
    assert _kinds(res) == []


def test_plant_a_running_bound_session_with_no_hand_reads_bound_no_hand():
    res = _read([], [], now_h=1.0, registry={"A4": "LIVE", "B": "LIVE"}, bound={"A4": "C:/dev/wt-A4"})
    assert _kinds(res) == [("BOUND_NO_HAND", "A4")]


def test_twins_bound_no_hand_is_quiet_when_it_holds_a_hand_or_is_not_running():
    held = _read(_hands("A4", ["F1-X"]), _acts("A4", [0.9]), now_h=1.0, registry={"A4": "LIVE", "B": "LIVE"},
                 bound={"A4": "C:/dev/wt-A4"})
    stopped = _read([], [], now_h=1.0, registry={"B": "LIVE"}, bound={"A4": "C:/dev/wt-A4"})
    assert _kinds(held) == [] and _kinds(stopped) == []


def test_the_newest_binding_record_wins_and_an_unbind_frees_the_session():
    ev = [{"event": "bound", "session": "A4", "tree": "t1", "role": "engineering"},
          {"event": "unbound", "session": "A4", "tree": "t1"},
          {"event": "bound", "session": "A5", "tree": "t5", "role": "engineering"},
          {"event": "bound", "session": "amos-assistant", "tree": "main", "role": "assistant"}]
    assert SR.board_bound(ev) == {"A5": "t5"}


def test_progress_rows_carry_time_and_the_newest_next_line():
    rows = [{"row": "H-F9-X", "verb": "progressed", "session": "A1", "on": DAY, "at": "02:00:00Z", "next": "one"},
            {"row": "H-F9-X", "verb": "progressed", "session": "A1", "on": DAY, "at": "03:00:00Z", "next": "two"},
            {"row": "FX-1", "verb": "progressed", "session": "A1", "on": DAY, "at": "04:00:00Z", "next": "no"}]
    acts, nxt = SR.progress_activity(rows)
    assert [a.t for a in acts] == [T0 + 2 * H, T0 + 3 * H] and nxt == {"F9-X": "two"}


def test_the_core_reads_no_clock():
    tree = ast.parse(inspect.getsource(SR))
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"now", "utcnow", "today", "time"}
