"""F250 / CL-940, part (3) of CL-926, RULED by Hussain (R-CL926-3, ledger note ee2fc766, "1.yes"): a model timer
wakes amos-assistant to check running builds every 30 minutes from 21:00Z to 10:00Z and every 55 minutes from
10:00Z to 21:00Z. `adaptive_apex/governance/session_state.py` (the schedule), `tools/hooks/notice_wait.py` (the
waiter that wakes the assistant)."""
from __future__ import annotations

import datetime as dt

from adaptive_apex.governance import session_state as SS
from tools.hooks import notice_wait as NW

ON = "2026-11-20"


def epoch(hh, mm=0, day=20):
    return dt.datetime(2026, 11, day, hh, mm, tzinfo=dt.timezone.utc).timestamp()


class Clock:
    """monotonic and UTC epoch, both advanced by sleep."""

    def __init__(self, start_epoch):
        self.t = 0.0
        self.e = start_epoch

    def now(self):
        return self.t

    def utc(self):
        return self.e

    def sleep(self, s):
        self.t += s
        self.e += s


def wait(session, live, clock, last_end, deadline_s=6 * 3600):
    return NW.run(session, live=live, still_wanted=lambda: True, now=clock.now, sleep=clock.sleep,
                  pid_alive=lambda p: False, on=ON, deadline_s=deadline_s, utc=clock.utc,
                  last_turn_end=lambda: last_end)


def test_plant_an_idle_assistant_is_woken_by_the_timer_at_night(tmp_path):
    """RED plant: the fault is an idle assistant nobody wakes, so a build that stalls overnight waits for morning."""
    c = Clock(epoch(23, 0))
    code, err = wait(SS.ASSISTANT, tmp_path, c, epoch(23, 0))
    assert code == 2 and "TIMER" in err and "stall_reader" in err
    assert 30 * 60 <= c.utc() - epoch(23, 0) < 30 * 60 + NW.POLL_S + 1
    rows = [r for r in SS._rows(SS.notices_path(tmp_path)) if r.get("verb") == "notice"]
    assert len(rows) == 1 and rows[0]["kind"] == SS.TIMER_KIND and rows[0]["to"] == SS.ASSISTANT
    assert SS.pending(tmp_path, SS.ASSISTANT) == []          # delivered by the same waiter


def test_twin_an_assistant_that_turned_recently_is_not_woken(tmp_path):
    """GREEN twin: same path, healthy: an assistant whose last turn ended under the interval ago is left alone."""
    c = Clock(epoch(23, 0))
    assert wait(SS.ASSISTANT, tmp_path, c, epoch(23, 0), deadline_s=29 * 60) == (0, "")
    assert SS._rows(SS.notices_path(tmp_path)) == []


def test_by_day_the_interval_is_55_minutes():
    assert SS.timer_interval_s(epoch(12, 0)) == 55 * 60
    assert not SS.timer_due(epoch(12, 0), epoch(12, 54, ))
    assert SS.timer_due(epoch(12, 0), epoch(12, 55))


def test_the_window_edges_as_ruled():
    assert SS.timer_interval_s(epoch(21, 0)) == 30 * 60      # 21:00Z opens the night
    assert SS.timer_interval_s(epoch(20, 59)) == 55 * 60
    assert SS.timer_interval_s(epoch(9, 59)) == 30 * 60
    assert SS.timer_interval_s(epoch(10, 0)) == 55 * 60      # 10:00Z opens the day
    assert SS.timer_interval_s(epoch(0, 0)) == 30 * 60


def test_the_day_interval_stays_inside_the_cache_hour():
    """The 55-minute basis (R-CL926-3 step 1.5): a wake at or past 60 minutes pays the cold price."""
    assert SS.TIMER_DAY_S < 60 * 60 and SS.TIMER_NIGHT_S < 60 * 60


def test_the_interval_is_read_at_the_moment_of_waking():
    """A turn that ends at 20:40 by day is woken at 21:10: past 21:00 the night's 30 minutes apply."""
    assert not SS.timer_due(epoch(20, 40), epoch(20, 59))
    assert SS.timer_due(epoch(20, 40), epoch(21, 10))


def test_the_timer_runs_from_the_latest_turn_end(tmp_path):
    """A waiter armed earlier reads the latest turn end at every poll, so any other wake resets the timer."""
    c = Clock(epoch(23, 0))
    ends = [epoch(23, 0)]

    def sleep(s):
        c.sleep(s)
        if abs(c.utc() - epoch(23, 20)) < 1:
            ends.append(epoch(23, 20))                         # the assistant turned at 23:20
    code, _ = NW.run(SS.ASSISTANT, live=tmp_path, still_wanted=lambda: True, now=c.now, sleep=sleep,
                     pid_alive=lambda p: False, on=ON, utc=c.utc, last_turn_end=lambda: ends[-1])
    assert code == 2 and c.utc() >= epoch(23, 50)


def test_only_the_assistant_has_a_timer(tmp_path):
    c = Clock(epoch(23, 0))
    assert wait("A14", tmp_path, c, epoch(20, 0), deadline_s=3 * 3600) == (0, "")
    assert SS._rows(SS.notices_path(tmp_path)) == []


def test_no_turn_end_on_record_means_no_timer_wake(tmp_path):
    c = Clock(epoch(23, 0))
    assert wait(SS.ASSISTANT, tmp_path, c, None, deadline_s=2 * 3600) == (0, "")


def test_a_pending_timer_notice_is_not_posted_twice(tmp_path):
    SS.post_notice(tmp_path, to=SS.ASSISTANT, frm=SS.TIMER_FROM, kind=SS.TIMER_KIND, text="t", on=ON)
    assert SS.post_timer_if_due(tmp_path, last_turn_end=epoch(23, 0), now_epoch=epoch(23, 40), on=ON) is None
    assert len(SS.pending(tmp_path, SS.ASSISTANT)) == 1


def test_the_hook_records_the_assistants_turn_end(tmp_path):
    NW.record_turn_end(tmp_path, SS.ASSISTANT, epoch(23, 0))
    assert NW.read_turn_end(tmp_path, SS.ASSISTANT) == epoch(23, 0)
    NW.record_turn_end(tmp_path, "A14", epoch(23, 0))
    assert NW.read_turn_end(tmp_path, "A14") is None
    assert NW.read_turn_end(tmp_path / "none", SS.ASSISTANT) is None
