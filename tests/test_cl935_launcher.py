"""F252 / CL-935: the hands-off launcher's plants P1-P8 and its green twin (research/R-CL935-launcher-build.md,
"Plants, on paper"). Each RED plant failed on HEAD 861e4949, where no launcher module exists."""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.governance import launcher as L


def ts(s: str) -> float:
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()


def declared(session, at, state="WAITING-CLEAR", sid="old-1"):
    # F252, 2026-12-23 (session A15): a declaration carries the session_id of the context that made it, as every
    # declared row of the live record does (7,047 of 7,047 measured); "old-1" is `agent`'s default sessionId, so
    # these rows are the live context's own (CL-1572 recast: an earlier context's row launches nothing)
    return {"act": "declared", "at": at, "session": session, "state": state, "detail": "", "session_id": sid}


def agent(name, kind="background", status="idle", sid="old-1"):
    return {"name": name, "kind": kind, "status": status, "sessionId": sid, "cwd": "C:/wt-" + name}


HANDED = L.Hand("handed", "F99-SOMETHING")


def go(now, *, states, agents=None, launches=(), pending=0, tree="C:/wt-A7", hand=HANDED, session="A7"):
    return L.decide(session, now=ts(now), agents=agents if agents is not None else [agent(session)],
                    states=states, launches=list(launches), pending=pending, tree=tree, hand=hand)


def test_p1_waiting_clear_61_minutes_launches_stop_then_start_in_its_tree():
    d = go("2026-12-03T23:01:00Z", states=[declared("A7", "2026-12-03T22:00:00Z")])
    assert d.launch, d.reason
    assert d.stop_argv() == ["claude", "stop", "old-1"]
    assert d.start_argv() == ["claude", "--bg", "-n", "A7", "/build-method"]
    assert "--worktree" not in d.start_argv() and "rm" not in d.stop_argv()
    assert d.tree == "C:/wt-A7" and d.hand.cluster == "F99-SOMETHING"


def test_p2_at_59_minutes_nothing():
    # ~~at 59 minutes nothing (IDLE_S 60 minutes)~~ -- dated 2026-12-22 (F252 / CL-1553): IDLE_S RULED 10 minutes
    # (addendum 1870). The same property one step under the bound: at 9 minutes nothing, at 10 a launch.
    d = go("2026-12-03T22:09:00Z", states=[declared("A7", "2026-12-03T22:00:00Z")])
    assert not d.launch and d.reason == L.NOT_IDLE_LONG
    assert L.IDLE_S == 10 * 60
    d = go("2026-12-03T22:10:00Z", states=[declared("A7", "2026-12-03T22:00:00Z")])
    assert d.launch, d.reason


def test_p3_night_two_launches_already_tonight_nothing():
    # ~~two launches tonight bound it (NIGHT_CAP 2)~~ -- dated 2026-12-22 (F252 / CL-1553): NIGHT_CAP RULED 5
    # (addendum 1881). The same property at the new cap: five launches tonight bound it.
    launches = [{"session": "A7", "verb": "started", "at": f"2026-12-0{d}T{h}:00:00Z"}
                for d, h in ((3, 21), (3, 22), (3, 23), (4, "00"), (4, "01"))]
    d = go("2026-12-04T04:00:00Z", states=[declared("A7", "2026-12-04T02:30:00Z")], launches=launches)
    assert not d.launch and d.reason == L.NIGHT_BOUND


def test_p4_failed_launch_holds_until_a_later_declaration():
    fail = [{"session": "A7", "verb": "failed", "at": "2026-12-03T23:30:00Z"}]
    st = [declared("A7", "2026-12-03T22:00:00Z")]
    held = go("2026-12-04T00:30:00Z", states=st, launches=fail)
    assert not held.launch and held.reason == L.HELD
    later = st + [declared("A7", "2026-12-04T01:00:00Z")]
    freed = go("2026-12-04T02:10:00Z", states=later, launches=fail)
    assert freed.launch, freed.reason


def test_p5_namesake_no_start():
    d = go("2026-12-03T23:01:00Z", states=[declared("A7", "2026-12-03T22:00:00Z")],
           agents=[agent("A7"), agent("A7", sid="other")])
    assert not d.launch and d.reason == L.NAMESAKE


@pytest.mark.parametrize("session,ag,tree,reason", [
    ("A7", agent("A7", kind="interactive"), "C:/wt-A7", L.INTERACTIVE),
    ("amos-assistant", agent("amos-assistant"), "C:/live", L.EXCLUDED),
    ("A7", agent("A7"), "", L.EXCLUDED),
])
def test_p6_interactive_or_assistant_or_unbound_never_stopped(session, ag, tree, reason):
    d = go("2026-12-03T23:01:00Z", states=[declared(session, "2026-12-03T22:00:00Z")], agents=[ag],
           tree=tree, session=session)
    assert not d.launch and d.reason == reason


def test_p7_no_hand_nothing():
    d = go("2026-12-03T23:01:00Z", states=[declared("A7", "2026-12-03T22:00:00Z")], hand=L.Hand("none"))
    assert not d.launch and d.reason == L.NO_HAND


def test_p8_undelivered_notice_nothing():
    d = go("2026-12-03T23:01:00Z", states=[declared("A7", "2026-12-03T22:00:00Z")], pending=1)
    assert not d.launch and d.reason == L.NOTICE_PENDING


def test_never_twice_into_one_declaration():
    d = go("2026-12-03T23:30:00Z", states=[declared("A7", "2026-12-03T22:00:00Z")],
           launches=[{"session": "A7", "verb": "started", "at": "2026-12-03T23:01:00Z"}])
    assert not d.launch and d.reason == L.LAUNCHED_ALREADY


def test_a_newer_non_clear_declaration_is_not_a_trigger():
    d = go("2026-12-03T23:30:00Z", states=[declared("A7", "2026-12-03T21:00:00Z"),
                                            declared("A7", "2026-12-03T22:00:00Z", state="WAITING-HUSSAIN")])
    assert not d.launch and d.reason == L.NOT_WAITING


def test_p9_day_two_launches_already_today_third_refused():
    # R-CL935-1's day window RULED (addendum 1609, "keep it same as night"): at most 2 launches per session by day.
    # Replaces the PROVISIONAL no-cap twin (three launches today still launched), which the ruling overturns.
    # ~~2~~ -- dated 2026-12-22 (F252 / CL-1553): both caps RULED 5 (addendum 1881); five launches today bound it.
    launches = [{"session": "A7", "verb": "started", "at": f"2026-12-03T1{h}:00:00Z"} for h in (0, 1, 2, 3, 4)]
    d = go("2026-12-03T15:30:00Z", states=[declared("A7", "2026-12-03T14:30:00Z")], launches=launches)
    assert not d.launch and d.reason == L.DAY_BOUND
    assert L.DAY_CAP == L.NIGHT_CAP == 5


def test_green_twin_by_day_one_launch_today_or_two_yesterday_still_launches():
    one = [{"session": "A7", "verb": "started", "at": "2026-12-03T11:00:00Z"}]
    d = go("2026-12-03T15:30:00Z", states=[declared("A7", "2026-12-03T14:00:00Z")], launches=one)
    assert d.launch, d.reason
    yesterday = [{"session": "A7", "verb": "started", "at": f"2026-12-02T1{h}:00:00Z"} for h in (1, 2)]
    d = go("2026-12-03T15:30:00Z", states=[declared("A7", "2026-12-03T14:00:00Z")], launches=yesterday)
    assert d.launch, d.reason
    tonight = [{"session": "A7", "verb": "started", "at": f"2026-12-03T0{h}:00:00Z"} for h in (1, 2)]
    d = go("2026-12-03T15:30:00Z", states=[declared("A7", "2026-12-03T14:00:00Z")], launches=tonight)
    assert d.launch, d.reason          # the night's two do not count against the day


def test_night_window_edges():
    assert L.night_of(ts("2026-12-03T21:00:00Z")) == "2026-12-03"
    assert L.night_of(ts("2026-12-04T09:59:59Z")) == "2026-12-03"
    assert L.night_of(ts("2026-12-04T10:00:00Z")) is None
    assert L.night_of(ts("2026-12-03T20:59:59Z")) is None


def test_skip_recorded_once_per_reason():
    d = L.Decision("A7", False, L.NO_HAND)
    assert L.skip_worth_recording(d, [])
    row = {"session": "A7", "verb": "skipped", "reason": L.NO_HAND}
    assert not L.skip_worth_recording(d, [row])
    assert not L.skip_worth_recording(L.Decision("A7", False, L.NOT_IDLE_LONG), [])
