"""F252 launcher, four parts in one landing (session A15, 2026-12-23):

  * GAP 3 (logged in this landing from A12's draft e8f5228c): `shell_law.declared_session`, the one reading every hook
    uses (the Stop hook `turn_state` among them), never applied `session_identity.vouch` (CL-1553), so a peer-named
    background builder in its own bound worktree read GENERATED and no turn state was recorded for it.
  * CL-1573: the launcher passed the agent's `sessionId` (a uuid) to `claude stop`, which takes the short job `id`;
    every launch failed "No session matching '<uuid>'" (launches.jsonl, A11/A14 14:25Z, A2/A1/A13).
  * CL-1572, RECAST: BUSY was right; the defect is a WAITING-CLEAR declared in an EARLIER context (another sessionId)
    read as the live context's declaration. `/clear` keeps the job id and changes the sessionId.
  * A failed launch kept the hand it made (`tools/launcher.py` handed before `claude stop`): F330 stayed with A11.

Each PLANT reads the fault on HEAD c5213cd7; each TWIN is the same path, healthy."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from adaptive_apex.governance import launcher as L
from adaptive_apex.governance import session_identity as SI
from adaptive_apex.governance import shell_law as SL

ROOT = Path(__file__).resolve().parents[1]
WT = "C:/dev/AdaptiveApex/wt-{}"
BOUND = {f"A{k}": WT.format(f"A{k}") for k in range(1, 16)}


# ------------------------------------------------------------------ gap 3: the hook path vouches
def _reg(tmp_path, *entries):
    reg = tmp_path / "sessions"
    reg.mkdir(exist_ok=True)
    for d in entries:
        (reg / f"{d['pid']}.json").write_text(json.dumps(d), encoding="utf-8")
    return str(reg)


def _peer(pid, name, sid, cwd=None, kind="bg", source="peer"):
    return {"pid": pid, "name": name, "nameSource": source, "sessionId": sid, "procStart": 1000, "kind": kind,
            "cwd": cwd if cwd is not None else WT.format(name)}


def test_plant_a_peer_named_bg_builder_in_its_bound_tree_is_declared_on_the_hook_path(tmp_path, monkeypatch):
    monkeypatch.setattr(SI, "board_bindings", lambda unread: dict(BOUND))
    reg = _reg(tmp_path, _peer(20560, "A12", "sid-a12"))
    assert SL.declared_session({"session_id": "sid-a12"}, {}, reg) == ("A12", "session_registry")


def test_twin_a_peer_name_outside_its_bound_tree_stays_generated(tmp_path, monkeypatch):
    monkeypatch.setattr(SI, "board_bindings", lambda unread: dict(BOUND))
    reg = _reg(tmp_path, _peer(20561, "A12", "sid-x", cwd=WT.format("A7")))
    assert SL.declared_session({"session_id": "sid-x"}, {}, reg) == (None, "generated (A12)")


def test_twin_an_unreadable_board_vouches_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(SI, "board_bindings", lambda unread: unread.append("the board") or None)
    reg = _reg(tmp_path, _peer(20562, "A12", "sid-a12"))
    assert SL.declared_session({"session_id": "sid-a12"}, {}, reg) == (None, "generated (A12)")


def test_twin_the_board_is_not_read_for_a_user_named_session(tmp_path, monkeypatch):
    def boom(unread):
        raise AssertionError("the board was read for a name that needs no vouch")
    monkeypatch.setattr(SI, "board_bindings", boom)
    reg = _reg(tmp_path, _peer(20563, "A4", "sid-a4", source="user", kind="interactive"))
    assert SL.declared_session({"session_id": "sid-a4"}, {}, reg) == ("A4", "session_registry")


# ------------------------------------------------------------------ the launcher's decide
def ts(s: str) -> float:
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()


def declared(session, at, sid, state="WAITING-CLEAR"):
    return {"act": "declared", "at": at, "session": session, "session_id": sid, "state": state, "detail": ""}


def agent(name, status="idle", sid="uuid-live", jid="20f98ada"):
    return {"name": name, "kind": "background", "status": status, "sessionId": sid, "id": jid,
            "cwd": WT.format(name)}


HANDED = L.Hand("handed", "F47-HELD-BOOK-SERIES-KEY")


def go(states, agents, now="2026-12-23T12:00:00Z", hand=HANDED):
    return L.decide("A15", now=ts(now), agents=agents, states=states, launches=[], pending=0,
                    tree=WT.format("A15"), hand=hand)


def test_plant_cl1573_claude_stop_is_given_the_short_job_id_not_the_session_uuid():
    d = go([declared("A15", "2026-12-23T11:00:00Z", "uuid-live")], [agent("A15")])
    assert d.launch, d.reason
    assert d.stop_argv() == ["claude", "stop", "20f98ada"]
    row = L.row_for(d, verb=L.STARTED, now=ts("2026-12-23T12:00:00Z"))
    assert row["old_id"] == "20f98ada" and row["old_session_id"] == "uuid-live"


def test_twin_cl1573_an_agent_without_a_job_id_falls_back_to_its_session_id():
    a = agent("A15")
    a.pop("id")
    d = go([declared("A15", "2026-12-23T11:00:00Z", "uuid-live")], [a])
    assert d.stop_argv() == ["claude", "stop", "uuid-live"]


def test_plant_cl1572_a_declaration_from_an_earlier_context_launches_nothing():
    """The job was cleared since it declared: the live agent's sessionId is new. Idle or busy, it is skipped with
    its own reason, never stopped on another context's declaration (A13 at 14:05Z, a 13-hour-old row)."""
    old = [declared("A15", "2026-12-23T01:00:00Z", "uuid-earlier")]
    for status in ("idle", "busy"):
        d = go(old, [agent("A15", status=status)])
        assert not d.launch and d.reason == L.EARLIER_CONTEXT, (status, d.reason)


def test_plant_cl1572_a_declaration_with_no_session_id_is_not_read_as_the_live_context():
    row = declared("A15", "2026-12-23T11:00:00Z", "uuid-live")
    row.pop("session_id")
    d = go([row], [agent("A15")])
    assert not d.launch and d.reason == L.EARLIER_CONTEXT


def test_twin_cl1572_the_live_context_declared_and_busy_still_reads_busy():
    d = go([declared("A15", "2026-12-23T11:00:00Z", "uuid-live")], [agent("A15", status="busy")])
    assert not d.launch and d.reason == L.BUSY


# ------------------------------------------------------------------ the edge: a failed launch gives its hand back
def _edge():
    sys.path.insert(0, str(ROOT / "tools"))
    import launcher as T
    return T


class _World:
    def __init__(self, stop_rc=0, start_rc=0, listed=()):
        self.calls, self.rows, self.released, self.sleeps = [], [], [], []
        self.stop_rc, self.start_rc = stop_rc, start_rc
        self.listed = list(listed)          # one agents list per read after the stop; [] once exhausted

    def agents(self):
        return self.listed.pop(0) if self.listed else []

    def sleep(self, s):
        self.sleeps.append(s)

    def run(self, argv, cwd=None, timeout=120):
        self.calls.append(argv)
        if argv[:2] == ["claude", "stop"]:
            return self.stop_rc, "" if self.stop_rc == 0 else f"No session matching '{argv[2]}'."
        return self.start_rc, "job abc12345"

    def dispatch(self, session, live, on):
        return {"cluster": "F330-SHADOW-SLICE-OFF-PREREG", "done": ["HANDED F330-SHADOW-SLICE-OFF-PREREG -> A11"]}

    def release(self, cluster, *, by, on, why, root=None):
        self.released.append((cluster, by, why))
        return {}

    def record(self, live, row):
        self.rows.append(row)


def _launch(kind):
    hand = L.Hand(kind, "F330-SHADOW-SLICE-OFF-PREREG")
    return L.Decision("A11", True, f"LAUNCH onto {hand.cluster} ({kind})", "86b94658", WT.format("A11"), hand,
                      session_id="uuid-a11")


def _act(w, d):
    T = _edge()
    return T.act(d, live="LIVE", now=ts("2026-12-23T14:25:02Z"), run=w.run, dispatch=w.dispatch,
                 release=w.release, record=w.record, agents=w.agents, sleep=w.sleep)


def test_plant_a_failed_launch_gives_back_the_hand_it_made():
    w = _World(stop_rc=1)
    _act(w, _launch("pick"))
    assert [r["verb"] for r in w.rows] == [L.FAILED]
    assert len(w.released) == 1 and w.released[0][0] == "F330-SHADOW-SLICE-OFF-PREREG"
    assert w.released[0][1] == L.LAUNCHER and "launch failed" in w.released[0][2]
    assert w.rows[0]["hand_released"] is True


def test_twin_a_failed_launch_keeps_a_hand_it_did_not_make():
    w = _World(start_rc=1)
    _act(w, _launch("handed"))
    assert [r["verb"] for r in w.rows] == [L.FAILED] and w.released == []


def test_twin_a_started_launch_keeps_its_hand_and_stops_by_job_id():
    w = _World()
    _act(w, _launch("pick"))
    assert [r["verb"] for r in w.rows] == [L.STARTED] and w.released == []
    assert ["claude", "stop", "86b94658"] in w.calls


# ------------------------------------------------------------------ the new id on the launch record (17:55Z, live)
START_WORDS = ("\nbackgrounded · 58455ce6 · A8\n  claude agents             list sessions\n"
               "  claude attach 58455ce6    open in this terminal\n  claude logs 58455ce6      show recent output\n"
               "  claude stop 58455ce6      stop this session\n")


def test_plant_a_started_launch_records_the_new_job_id_not_the_usage_line():
    """The live row of 2026-12-23T17:55Z (A8) recorded new_id '  claude stop 58455ce6      stop this session'."""
    w = _World()
    w.run = lambda argv, cwd=None, timeout=120: (0, "stopped b6b0452b\n" if argv[:2] == ["claude", "stop"]
                                                 else START_WORDS)
    _act(w, _launch("handed"))
    assert w.rows[0]["verb"] == L.STARTED and w.rows[0]["new_id"] == "58455ce6"


def test_twin_a_start_that_prints_no_backgrounded_line_records_no_new_id():
    assert L.new_job_id("  claude stop 58455ce6      stop this session\n") == ""
    assert L.new_job_id("") == ""


# ------------------------------------------------------------------ the stop is confirmed before the start (18:40Z)
OLD_A11 = {"name": "A11", "id": "86b94658", "sessionId": "uuid-a11", "kind": "background", "status": "idle"}


def test_plant_a_stopped_job_still_listed_is_never_joined_by_a_second_session():
    """amos-assistant, 2026-12-23: 'stopped cb940102' was printed at 17:55Z and the job was alive and idle at 18:40Z;
    the launcher had started 7513a9c3 beside it, two A12s in wt-A12. Still listed on every read: nothing starts."""
    w = _World(listed=[[OLD_A11]] * L.STOP_POLLS)
    _act(w, _launch("pick"))
    assert not any(c[:2] == ["claude", "--bg"] for c in w.calls), w.calls
    assert [r["verb"] for r in w.rows] == [L.FAILED] and "NOT STARTED" in w.rows[0]["words"]
    assert len(w.released) == 1                     # the pick it made is given back
    assert len(w.sleeps) == L.STOP_POLLS - 1


def test_plant_a_namesake_still_listed_after_the_stop_starts_nothing():
    other = dict(OLD_A11, id="ffff0000", sessionId="uuid-other")
    w = _World(listed=[[other]] * L.STOP_POLLS)
    _act(w, _launch("handed"))
    assert [r["verb"] for r in w.rows] == [L.FAILED] and w.released == []


def test_twin_a_job_that_exits_on_the_third_read_is_started():
    w = _World(listed=[[OLD_A11], [OLD_A11]])
    _act(w, _launch("pick"))
    assert [r["verb"] for r in w.rows] == [L.STARTED] and w.released == []
    assert len(w.sleeps) == 2 and any(c[:2] == ["claude", "--bg"] for c in w.calls)


def test_twin_an_unreadable_agents_list_is_not_read_as_gone():
    w = _World()
    def boom():
        raise RuntimeError("claude agents --json exit 1")
    w.agents = boom
    _act(w, _launch("handed"))
    assert [r["verb"] for r in w.rows] == [L.FAILED] and "unread" in w.rows[0]["words"]


# ------------------------------------------------------------------ the nudge (Hussain, 2026-12-23, relayed by amos-assistant)
# "the dispatcher should be doing it when it checks for sessions ready to clear. 10 mins per nudge is okay"
def _nudge(states, agents, notices=(), now="2026-12-23T19:00:00Z", session="A15", tree=WT.format("A15")):
    return L.nudge_due(session, now=ts(now), agents=agents, states=states, notices=list(notices), tree=tree)


def test_plant_a_current_context_waiting_event_past_ten_minutes_is_nudged():
    n = _nudge([declared("A15", "2026-12-23T18:45:00Z", "uuid-live", state="WAITING-EVENT")], [agent("A15")])
    assert n is not None
    text, ref = n
    assert "WAITING-EVENT" in text and "re-check" in text and ref == "uuid-live@2026-12-23T18:45:00Z"


def test_plant_waiting_hussain_is_nudged_too():
    assert _nudge([declared("A15", "2026-12-23T18:45:00Z", "uuid-live", state="WAITING-HUSSAIN")],
                  [agent("A15")]) is not None


def test_twin_under_ten_minutes_no_nudge():
    assert _nudge([declared("A15", "2026-12-23T18:55:00Z", "uuid-live", state="WAITING-EVENT")],
                  [agent("A15")]) is None


def test_twin_one_nudge_per_ten_minutes_and_never_two_undelivered():
    st = [declared("A15", "2026-12-23T18:00:00Z", "uuid-live", state="WAITING-EVENT")]
    recent = {"verb": "notice", "id": "N9-A15", "to": "A15", "from": L.LAUNCHER, "kind": L.NUDGE_KIND,
              "at": "2026-12-23T18:55:00Z"}
    assert _nudge(st, [agent("A15")], [recent]) is None                       # 5 minutes ago
    old = dict(recent, at="2026-12-23T18:40:00Z")
    assert _nudge(st, [agent("A15")], [old]) is None                          # 20 minutes ago, still undelivered
    done = {"verb": "delivered", "id": "N9-A15", "by": "A15", "at": "2026-12-23T18:41:00Z"}
    assert _nudge(st, [agent("A15")], [old, done]) is not None                # delivered, 20 minutes ago


def test_twin_no_nudge_for_an_earlier_context_a_busy_agent_a_clear_or_the_assistant():
    ev = [declared("A15", "2026-12-23T18:00:00Z", "uuid-earlier", state="WAITING-EVENT")]
    assert _nudge(ev, [agent("A15")]) is None                                  # an earlier context's declaration
    ev = [declared("A15", "2026-12-23T18:00:00Z", "uuid-live", state="WAITING-EVENT")]
    assert _nudge(ev, [agent("A15", status="busy")]) is None                   # awake already
    clr = [declared("A15", "2026-12-23T18:00:00Z", "uuid-live", state="WAITING-CLEAR")]
    assert _nudge(clr, [agent("A15")]) is None                                 # the swap's, not the nudge's
    asst = [declared("amos-assistant", "2026-12-23T18:00:00Z", "uuid-live", state="WAITING-HUSSAIN")]
    assert _nudge(asst, [agent("amos-assistant")], session="amos-assistant") is None   # it has its timer


def test_plant_the_pass_posts_the_nudge_through_the_notices_record_and_read_only_posts_nothing():
    T = _edge()
    posted = []
    def poster(live, **kw):
        posted.append(kw)
        return {"id": "N1-A15", **kw}
    st = [declared("A15", "2026-12-23T18:45:00Z", "uuid-live", state="WAITING-EVENT")]
    args = dict(live="LIVE", now=ts("2026-12-23T19:00:00Z"), agents=[agent("A15")], states=st, notices=[],
                tree=WT.format("A15"), poster=poster)
    assert T.nudge("A15", post=False, **args) is None and posted == []
    row = T.nudge("A15", post=True, **args)
    assert row and posted[0]["to"] == "A15" and posted[0]["kind"] == L.NUDGE_KIND and posted[0]["frm"] == L.LAUNCHER
    assert posted[0]["ref"] == "uuid-live@2026-12-23T18:45:00Z"


# ------------------------------------------------------------------ A11, 2026-12-23 (Hussain: "A11 is dead for two hours?")
# A11 declared WAITING-CLEAR at 18:27Z holding F04-SHAPE-MAP-COVERAGE#7 OPEN, handed by amos-assistant (not the
# dispatcher, so no YOUR NEXT CLUSTER line); the launcher read "no hand" at 18:45Z, the agent vanished before 19:35Z,
# and every tick read "no live agent bears the name" and told nobody.
BUSY_F04 = [("F04-SHAPE-MAP-COVERAGE", "OPEN, rows CL-1176, CL-1565 open")]


def test_plant_a_held_hand_not_written_by_the_dispatcher_is_a_hand():
    h = L.held_hand(BUSY_F04)
    assert h.kind == "handed" and h.cluster == "F04-SHAPE-MAP-COVERAGE"


def test_twin_no_busy_hand_is_no_hand():
    assert L.held_hand([]).kind == "none"


def _missing(states, agents, busy=BUSY_F04, notices=(), now="2026-12-23T19:35:02Z", session="A11"):
    return L.missing_agent_due(session, now=ts(now), agents=agents, states=states, busy=busy,
                               notices=list(notices), tree=WT.format(session))


def test_plant_a_bound_session_with_an_open_hand_and_no_live_agent_is_flagged_to_the_assistant():
    st = [declared("A11", "2026-12-23T18:27:27Z", "uuid-a11")]
    got = _missing(st, [agent("A4")])
    assert got is not None
    text, ref = got
    assert "A11" in text and "F04-SHAPE-MAP-COVERAGE" in text and "no live agent" in text
    assert ref == "A11@2026-12-23T18:27:27Z"


def test_twin_flagged_once_per_declaration_not_every_tick():
    st = [declared("A11", "2026-12-23T18:27:27Z", "uuid-a11")]
    sent = {"verb": "notice", "id": "N1-amos-assistant", "to": "amos-assistant", "kind": L.MISSING_KIND,
            "ref": "A11@2026-12-23T18:27:27Z", "at": "2026-12-23T19:35:02Z"}
    assert _missing(st, [], notices=[sent], now="2026-12-23T20:25:02Z") is None


def test_twin_not_flagged_with_a_live_agent_without_a_hand_or_inside_ten_minutes():
    st = [declared("A11", "2026-12-23T18:27:27Z", "uuid-a11")]
    assert _missing(st, [agent("A11")]) is None                                   # alive
    assert _missing(st, [], busy=[]) is None                                      # nothing to do
    assert _missing([declared("A11", "2026-12-23T19:30:00Z", "uuid-a11")], []) is None   # under IDLE_S


def test_plant_the_pass_flags_a_missing_agent_to_the_assistant_and_read_only_posts_nothing():
    T = _edge()
    posted = []
    def poster(live, **kw):
        posted.append(kw)
        return {"id": "N1-amos-assistant", **kw}
    st = [declared("A11", "2026-12-23T18:27:27Z", "uuid-a11")]
    args = dict(live="LIVE", now=ts("2026-12-23T19:35:02Z"), agents=[agent("A4")], states=st, notices=[],
                tree=WT.format("A11"), busy=BUSY_F04, poster=poster)
    assert T.flag_missing("A11", post=False, **args) is None and posted == []
    assert T.flag_missing("A11", post=True, **args)
    assert posted[0]["to"] == "amos-assistant" and posted[0]["kind"] == L.MISSING_KIND


# ------------------------------------------------------------------ the start of a vanished hand-holder (addendum 1975)
# RULED by Hussain, 2026-12-23, "yes": a bound builder holding an open hand with no live agent is started with
# `claude --bg -n <name> /build-method` in its bound tree, counted against the same day and night caps.
def _revive(states, agents=(), busy=BUSY_F04, launches=(), now="2026-12-23T19:35:02Z", session="A11", tree=None):
    return L.revive(session, now=ts(now), agents=list(agents), states=states, launches=list(launches),
                    busy=busy, tree=WT.format(session) if tree is None else tree)


A11_ROW = declared("A11", "2026-12-23T18:27:27Z", "uuid-a11")


def test_plant_a_vanished_builder_holding_a_hand_is_started_without_a_stop():
    d = _revive([A11_ROW])
    assert d.launch and d.hand.cluster == "F04-SHAPE-MAP-COVERAGE" and d.reason.startswith(L.REVIVE)
    assert d.start_argv() == ["claude", "--bg", "-n", "A11", "/build-method"]


def test_twin_not_started_alive_handless_fresh_unbound_or_the_assistant():
    assert not _revive([A11_ROW], agents=[agent("A11")]).launch                         # alive: decide's
    assert not _revive([A11_ROW], busy=[]).launch                                       # no work held
    assert not _revive([declared("A11", "2026-12-23T19:30:00Z", "u")]).launch           # under IDLE_S
    assert not _revive([A11_ROW], tree="").launch                                       # no bound tree
    asst = [declared("amos-assistant", "2026-12-23T18:00:00Z", "u")]
    assert not _revive(asst, session="amos-assistant").launch


def test_twin_the_same_caps_and_never_twice_on_one_newest_row():
    started = {"session": "A11", "verb": L.STARTED, "at": "2026-12-23T19:00:00Z"}
    assert not _revive([A11_ROW], launches=[started]).launch                            # already, after 18:27Z
    day = [{"session": "A11", "verb": L.STARTED, "at": f"2026-12-23T1{h}:00:00Z"} for h in range(1, 6)]
    old = declared("A11", "2026-12-23T18:27:27Z", "uuid-a11")
    d = _revive([old], launches=[dict(r, at=r["at"].replace("T1", "T0")) for r in day[:0]] + day[:5],
                now="2026-12-23T19:35:02Z")
    assert not d.launch and d.reason in (L.DAY_BOUND, L.LAUNCHED_ALREADY)
    fail = {"session": "A11", "verb": L.FAILED, "at": "2026-12-23T19:00:00Z"}
    assert not _revive([A11_ROW], launches=[fail]).launch and _revive([A11_ROW], launches=[fail]).reason == L.HELD


def test_plant_the_edge_starts_a_revived_session_in_its_tree_and_records_it():
    T = _edge()
    w = _World()
    d = _revive([A11_ROW])
    T.act_start(d, live="LIVE", now=ts("2026-12-23T19:35:02Z"), run=w.run, record=w.record)
    assert w.calls == [["claude", "--bg", "-n", "A11", "/build-method"]]
    assert w.rows[0]["verb"] == L.STARTED and w.rows[0]["reason"].startswith(L.REVIVE)
