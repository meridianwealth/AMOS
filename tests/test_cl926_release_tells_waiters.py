"""F250 / CL-926 part (4), ruled (R) by Hussain (ledger 199f1283): a claim's release tells the sessions recorded as
waiting on it, and each session's notice waiter delivers the notice and wakes it.
`adaptive_apex/governance/fold_claims.py` (`release`), `adaptive_apex/governance/session_state.py`,
`tools/hooks/notice_wait.py`."""
from __future__ import annotations

import json
import os

from adaptive_apex.governance import fold_claims as FC, session_state as SS
from tools.hooks import notice_wait as NW

ON = "2026-11-20"


def ledger(tmp_path):
    p = tmp_path / FC.LEDGER_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    return str(p)


def held_and_waited(tmp_path):
    L = ledger(tmp_path)
    assert FC.claim(L, "A1", "F242-X", ["a.py"], on=ON).verb == "claim"
    assert FC.claim(L, "A14", "F245-Y", ["a.py"], on=ON).verb == "wait"
    return L


def test_plant_a_release_tells_the_session_waiting_on_it(tmp_path):
    """RED plant: the fault is a release that tells nobody, so the waiter waits until it happens to claim again."""
    L = held_and_waited(tmp_path)
    assert FC.release(L, "A1", "F242-X", on=ON)
    got = SS.pending(tmp_path, "A14")
    assert len(got) == 1
    n = got[0]
    assert (n["kind"], n["from"], n["ref"]) == ("claim_released", "A1", "A1/F242-X")
    assert "fold_claim.py claim F245-Y --session A14" in n["text"]
    last = json.loads(open(L, encoding="utf-8").read().splitlines()[-1])
    assert last["verb"] == "release" and last["told"] == [["A14", "F245-Y"]]


def test_twin_a_release_nobody_waits_on_tells_nobody(tmp_path):
    """GREEN twin: same path, healthy: a release with no waiter posts no notice and still releases."""
    L = ledger(tmp_path)
    FC.claim(L, "A1", "F242-X", ["a.py"], on=ON)
    assert FC.release(L, "A1", "F242-X", on=ON)
    assert SS.pending(tmp_path, "A14") == []
    assert "told" not in json.loads(open(L, encoding="utf-8").read().splitlines()[-1])
    assert FC.fold(FC.load(L)).active == {}


def test_the_waiter_reclaims_after_the_notice_and_is_granted(tmp_path):
    L = held_and_waited(tmp_path)
    FC.release(L, "A1", "F242-X", on=ON)
    assert FC.claim(L, "A14", "F245-Y", ["a.py"], on=ON).verb == "claim"


def test_releasing_a_wait_tells_nobody(tmp_path):
    L = held_and_waited(tmp_path)
    assert FC.release(L, "A14", "F245-Y", on=ON)
    assert SS.pending(tmp_path, "A1") == [] and SS.pending(tmp_path, "A14") == []


def test_a_ledger_outside_a_live_root_releases_without_telling(tmp_path):
    L = str(tmp_path / "claims.jsonl")
    FC.claim(L, "A1", "F242-X", ["a.py"], on=ON)
    FC.claim(L, "A14", "F245-Y", ["a.py"], on=ON)
    assert FC.live_of_ledger(L) is None
    assert FC.release(L, "A1", "F242-X", on=ON)
    assert not SS.notices_path(tmp_path).exists()


def test_a_failure_to_tell_never_blocks_the_release(tmp_path, monkeypatch):
    L = held_and_waited(tmp_path)

    def boom(*a, **k):
        raise OSError("disk")
    monkeypatch.setattr(SS, "notify_release", boom)
    assert FC.release(L, "A1", "F242-X", on=ON)
    last = json.loads(open(L, encoding="utf-8").read().splitlines()[-1])
    assert last["verb"] == "release" and last["told_error"].startswith("OSError")


# ---------------------------------------------------------------- the waiter hook

class Clock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


def test_the_waiter_delivers_a_pending_notice_and_wakes_the_session(tmp_path):
    L = held_and_waited(tmp_path)
    FC.release(L, "A1", "F242-X", on=ON)
    c = Clock()
    code, err = NW.run("A14", live=tmp_path, still_wanted=lambda: True, now=c.now, sleep=c.sleep,
                       pid_alive=lambda p: False, on=ON)
    assert code == 2 and "claim_released" in err and "F245-Y" in err
    assert SS.pending(tmp_path, "A14") == []
    assert not NW.pid_file(tmp_path, "A14").exists()


def test_the_waiter_waits_for_a_notice_posted_while_it_polls(tmp_path):
    c = Clock()
    polls = []

    def sleep(s):
        polls.append(s)
        c.sleep(s)
        if len(polls) == 3:
            SS.post_notice(tmp_path, to="A14", frm="A1", kind="claim_released", text="go", on=ON)
    code, err = NW.run("A14", live=tmp_path, still_wanted=lambda: True, now=c.now, sleep=sleep,
                       pid_alive=lambda p: False, on=ON)
    assert code == 2 and len(polls) == 3 and all(p == NW.POLL_S for p in polls)


def test_the_waiter_stops_quietly_at_its_deadline_or_when_its_session_ends(tmp_path):
    c = Clock()
    assert NW.run("A14", live=tmp_path, still_wanted=lambda: True, now=c.now, sleep=c.sleep,
                  pid_alive=lambda p: False, on=ON, deadline_s=100) == (0, "")
    assert NW.run("A14", live=tmp_path, still_wanted=lambda: False, now=c.now, sleep=c.sleep,
                  pid_alive=lambda p: False, on=ON) == (0, "")


def test_one_waiter_per_session_is_enough(tmp_path):
    pf = NW.pid_file(tmp_path, "A14")
    pf.parent.mkdir(parents=True)
    pf.write_text(str(os.getpid() + 1), encoding="utf-8")
    SS.post_notice(tmp_path, to="A14", frm="A1", kind="claim_released", text="go", on=ON)
    c = Clock()
    assert NW.run("A14", live=tmp_path, still_wanted=lambda: True, now=c.now, sleep=c.sleep,
                  pid_alive=lambda p: True, on=ON) == (0, "")
    assert len(SS.pending(tmp_path, "A14")) == 1          # left for the live waiter


def test_another_sessions_notice_does_not_wake_this_one(tmp_path):
    SS.post_notice(tmp_path, to="A1", frm="A14", kind="claim_released", text="go", on=ON)
    c = Clock()
    assert NW.run("A14", live=tmp_path, still_wanted=lambda: True, now=c.now, sleep=c.sleep,
                  pid_alive=lambda p: False, on=ON, deadline_s=60) == (0, "")


def test_hook_entry_is_an_async_rewake_on_start_and_stop():
    assert NW.HOOK_ENTRY["asyncRewake"] is True
    assert NW.HOOK_ENTRY["args"][-1].endswith("tools/hooks/notice_wait.py")
    assert set(NW.HOOK_EVENTS) == {"SessionStart", "Stop"}
    assert NW.ARM_DEADLINE_S < NW.HOOK_ENTRY["timeout"]
