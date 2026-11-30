"""F250 / CL-1008 (K16): the notices record's `at` was on every row and never filled, and its `on` was the date the
waiter read once when it was ARMED, though the waiter lives up to 12 hours. Measured 2026-11-30 on the live
record: `at` empty on 375 of 375 notices and 375 of 375 deliveries. The waiter already reads `utc()` at every poll
(CL-940's timer needs it), so each notice it posts and each delivery it marks now carries that instant, and the
date is the instant's own. `tools/hooks/notice_wait.py` (`run`), `adaptive_apex/governance/session_state.py`
(`utc_stamp`)."""
from __future__ import annotations

import datetime as dt

from adaptive_apex.governance import session_state as SS
from tools.hooks import notice_wait as NW

ARMED_ON = "2026-11-20"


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
                  pid_alive=lambda p: False, on=ARMED_ON, deadline_s=deadline_s, utc=clock.utc,
                  last_turn_end=lambda: last_end)


def rows(live, verb):
    return [r for r in SS._rows(SS.notices_path(live)) if r.get("verb") == verb]


def test_plant_a_timer_wake_after_midnight_is_dated_by_its_own_instant(tmp_path):
    """RED plant: armed at 23:45 on the 20th, the timer fires at 00:15 on the 21st. The fault filed it under the
    20th (the arming date) with an empty `at`."""
    c = Clock(epoch(23, 45))
    code, _ = wait(SS.ASSISTANT, tmp_path, c, epoch(23, 45))
    assert code == 2
    (n,) = rows(tmp_path, "notice")
    fired = SS.utc_stamp(c.utc())
    assert n["at"] == fired and fired.startswith("2026-11-21T00:1")
    assert n["on"] == "2026-11-21"


def test_plant_every_delivery_the_waiter_marks_carries_its_instant(tmp_path):
    """RED plant: a notice posted by someone else (a claim release) and delivered by this waiter; the fault left the
    delivered row's `at` empty, so how long the notice waited could not be read."""
    SS.post_notice(tmp_path, to="A3", frm="A1", kind="claim_released", text="claim again", on=ARMED_ON)
    c = Clock(epoch(14, 7))
    code, err = wait("A3", tmp_path, c, None)
    assert code == 2 and "claim again" in err
    (d,) = rows(tmp_path, "delivered")
    assert d["at"] == "2026-11-20T14:07:00Z" and d["on"] == "2026-11-20"


def test_twin_a_same_day_wake_keeps_the_arming_date(tmp_path):
    """GREEN twin, same path, healthy on HEAD: a wake on the day the waiter was armed is filed under that day."""
    c = Clock(epoch(23, 0))
    code, _ = wait(SS.ASSISTANT, tmp_path, c, epoch(23, 0))
    assert code == 2
    (n,) = rows(tmp_path, "notice")
    assert n["on"] == ARMED_ON
    (d,) = rows(tmp_path, "delivered")
    assert d["on"] == ARMED_ON


def test_without_a_utc_clock_the_waiter_keeps_the_date_it_was_given(tmp_path):
    """A caller that threads no `utc` (S8: the core reads no clock of its own) gets the old behaviour: the given
    date and no instant, never a clock read by the core."""
    SS.post_notice(tmp_path, to="A3", frm="A1", kind="claim_released", text="claim again", on=ARMED_ON)
    c = Clock(epoch(14, 7))
    code, _ = NW.run("A3", live=tmp_path, still_wanted=lambda: True, now=c.now, sleep=c.sleep,
                     pid_alive=lambda p: False, on=ARMED_ON, deadline_s=60)
    assert code == 2
    (d,) = rows(tmp_path, "delivered")
    assert d["on"] == ARMED_ON and d["at"] == ""


def test_the_stamp_has_the_turn_records_form():
    """One instant form across the two records: `session_states.jsonl` rows are written by
    `tools/hooks/turn_state.py` as isoformat(timespec="seconds") with Z."""
    assert SS.utc_stamp(epoch(9, 5)) == "2026-11-20T09:05:00Z"
    assert SS.utc_stamp(epoch(9, 5) + 0.9) == "2026-11-20T09:05:00Z"
