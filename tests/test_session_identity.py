"""F119 / CL-643 — a session's declared name read against the Claude Code
session that actually runs the act (`adaptive_apex/governance/session_identity.py`).

Each PLANT reproduces what the code did before the fix and must read the
fault; each TWIN is the same path, healthy. The incident replayed is the one
the fault row records: on 2026-11-11 a fresh session's GENERATED name was
adaptive-apex-oneclick-prod-21, a board name holding open hands."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.governance import session_identity as SI
from adaptive_apex.governance import session_binding as SB
from adaptive_apex.governance import shell_law as SL
from adaptive_apex.governance import safe_commit as SC

ROOT = Path(__file__).resolve().parents[1]
GEN = "adaptive-apex-oneclick-prod-21"


def _reg(tmp_path, *entries):
    reg = tmp_path / "sessions"
    reg.mkdir(exist_ok=True)
    for d in entries:
        (reg / f"{d['pid']}.json").write_text(json.dumps(d), encoding="utf-8")
    return reg


def _e(pid, name, source="user", sid=None, start=1000):
    return {"pid": pid, "name": name, "nameSource": source, "sessionId": sid or f"sid-{pid}",
            "procStart": start}


def _alive(*pids_starts):
    live = dict(pids_starts)
    return lambda e: e.pid in live and (e.proc_start is None or live[e.pid] == e.proc_start)


# ------------------------------------------------------------ the declared name
def test_plant_a_generated_registry_name_is_not_a_declared_name(tmp_path):
    """PLANT: the fault. Before CL-643 a generated name was returned as the
    session's declared name, binding it to another session's board name."""
    reg = _reg(tmp_path, _e(11, GEN, "derived", sid="sid-fresh"))
    name, source = SL.declared_session({"session_id": "sid-fresh"}, {}, str(reg))
    assert name is None
    assert source == f"generated ({GEN})"


def test_twin_a_name_someone_set_is_declared(tmp_path):
    reg = _reg(tmp_path, _e(12, "A1", "user", sid="sid-a1"))
    assert SL.declared_session({"session_id": "sid-a1"}, {}, str(reg)) == ("A1", "session_registry")


def test_a_generated_name_still_yields_to_AMOS_SESSION_and_the_title(tmp_path):
    reg = _reg(tmp_path, _e(13, GEN, "derived", sid="sid-g"))
    assert SL.declared_session({"session_id": "sid-g"}, {"AMOS_SESSION": "A3"}, str(reg)) \
        == ("A3", "AMOS_SESSION")
    assert SL.declared_session({"session_id": "sid-g", "session_title": "A4"}, {}, str(reg)) \
        == ("A4", "session_title")


def test_an_entry_recording_no_source_is_the_older_shape_and_reads_declared(tmp_path):
    reg = tmp_path / "sessions"
    reg.mkdir()
    (reg / "1.json").write_text(json.dumps({"sessionId": "sid-1", "name": "prod-zz"}), encoding="utf-8")
    assert SL.declared_session({"session_id": "sid-1"}, {}, str(reg)) == ("prod-zz", "session_registry")
    e = SI.read_registry(str(reg))[0][0]
    assert e.declared and e.source_word == "source unrecorded"


# ------------------------------------------------------------- the registry read
def test_the_registry_reads_a_file_with_bytes_after_its_object_and_names_it(tmp_path):
    reg = tmp_path / "sessions"
    reg.mkdir()
    (reg / "5.json").write_text(json.dumps(_e(5, "A5")) + '"tail"}', encoding="utf-8")
    (reg / "6.json").write_text("{torn", encoding="utf-8")
    entries, unread = SI.read_registry(str(reg))
    assert [e.name for e in entries] == ["A5"]
    assert any(u.startswith("5.json: bytes after") for u in unread)
    assert any(u.startswith("6.json (") for u in unread)


def test_an_unreadable_registry_is_named(tmp_path):
    entries, unread = SI.read_registry(str(tmp_path / "absent"))
    assert entries == [] and unread and "session registry" in unread[0]


# ------------------------------------------------------------ liveness and ancestry
def test_a_reused_pid_is_not_the_session():
    e = SI.Entry("7.json", 7, "A7", "user", "sid-7", 1000)
    assert SI.is_alive(e, lambda pid: 1000)
    assert not SI.is_alive(e, lambda pid: 2000)          # same pid, another process
    assert not SI.is_alive(e, lambda pid: None)          # gone


def test_ancestry_is_nearest_first_and_cycle_safe():
    assert SI.ancestors(4, {4: 3, 3: 2, 2: 1}) == [4, 3, 2]
    assert SI.ancestors(1, {1: 2, 2: 1}) == [1, 2]


# ------------------------------------------------------------------ the reading
def _entries(*ds):
    return [SI.Entry(f"{d['pid']}.json", d["pid"], d["name"], d.get("nameSource"), d["sessionId"],
                     d["procStart"]) for d in ds]


def test_plant_the_incident_a_generated_session_acting_as_a_board_name_is_refused():
    """PLANT: the 2026-11-11 incident. The act runs under a session whose name
    Claude Code generated and declares that name, which is a board name."""
    es = _entries(_e(100, GEN, "derived"), _e(200, "A2"))
    r = SI.reading(GEN, es, [9, 8, 100, 1], _alive((100, 1000), (200, 1000)))
    assert r.word == "REFUSED"
    assert "generated name is not a declared one" in r.refusal and "R-CL643-1" in r.refusal
    assert "claude -n" in r.refusal


def test_twin_a_declared_session_acting_as_itself_agrees():
    es = _entries(_e(100, "A1"), _e(200, "A2"))
    r = SI.reading("A1", es, [9, 100, 1], _alive((100, 1000), (200, 1000)))
    assert r.word == "AGREES" and r.refusal is None and r.detections == []
    assert r.trailer() == "Session-Observed: A1 (declared, pid 100)"


def test_another_declared_name_is_detected_never_refused():
    es = _entries(_e(100, "A1"), _e(200, "A8"))
    r = SI.reading("A8", es, [9, 100], _alive((100, 1000), (200, 1000)))
    assert r.word == "DETECTED" and r.refusal is None
    assert "28.F(iii)" in r.detections[0] and "pid 200" in r.detections[0]


def test_two_live_sessions_under_one_name_are_detected():
    es = _entries(_e(100, "A1", sid="s1"), _e(300, "A1", sid="s2"))
    r = SI.reading("A1", es, [9, 100], _alive((100, 1000), (300, 1000)))
    assert r.word == "DETECTED" and r.refusal is None
    assert "1 other live session(s) also run as 'A1'" in r.detections[0]


def test_a_dead_namesake_is_not_a_collision():
    es = _entries(_e(100, "A1", sid="s1"), _e(300, "A1", sid="s2"))
    r = SI.reading("A1", es, [9, 100], _alive((100, 1000)))
    assert r.word == "AGREES"


def test_an_act_with_no_session_ancestor_is_unobserved_and_allowed():
    es = _entries(_e(100, "A1"))
    r = SI.reading("A1", es, [9, 8, 1], _alive((100, 1000)))
    assert r.word == "UNOBSERVED" and r.refusal is None
    assert r.trailer() == "Session-Observed: unobserved"


def test_an_unread_process_table_is_unobserved_and_named():
    r = SI.reading("A1", _entries(_e(100, "A1")), None)
    assert r.word == "UNOBSERVED" and "the process table" in r.unread


def test_a_stale_entry_on_a_reused_pid_observes_nothing():
    es = _entries(_e(100, GEN, "derived", start=1000))
    r = SI.reading(GEN, es, [9, 100], _alive((100, 5555)))
    assert r.word == "UNOBSERVED"


def test_the_live_reading_is_unobserved_under_pytest_by_design(monkeypatch):
    monkeypatch.delenv(SI.LIVE_UNDER_TEST, raising=False)
    r = SI.live_reading("A1")
    assert r.observed is None and r.unread == ["the live reading (under pytest, by design)"]


def test_the_live_reading_reads_this_machine_when_asked(monkeypatch, tmp_path):
    monkeypatch.setenv(SI.LIVE_UNDER_TEST, "1")
    reg = _reg(tmp_path, _e(1, "nobody", start=1))
    r = SI.live_reading("A1", sessions_dir=str(reg))
    assert r.refusal is None                            # pid 1's entry is not this process's ancestor


# ------------------------------------------------------------------ the routes
def test_the_route_refuses_on_the_reading_before_it_reads_the_board():
    es = _entries(_e(100, GEN, "derived"))
    r = SI.reading(GEN, es, [9, 100], _alive((100, 1000)))
    why = SB.route_refusal(GEN, str(ROOT), events=[], identity=r)
    assert why == r.refusal


def test_the_route_prints_a_detection_and_still_reads_the_board(capsys):
    es = _entries(_e(100, "A1"), _e(200, "A8"))
    r = SI.reading("A8", es, [9, 100], _alive((100, 1000), (200, 1000)))
    why = SB.route_refusal("A8", str(ROOT), events=[], identity=r)
    assert why is not None and "no hand on the board" in why    # the board's own refusal
    assert "SESSION IDENTITY: declared 'A8'" in capsys.readouterr().err


def test_the_observed_trailer_sits_in_the_trailer_block_once():
    m = SC.with_session_trailer("subject\n\nbody", "A1")
    m = SC.with_observed_trailer(m, "Session-Observed: A1 (declared, pid 1)")
    m2 = SC.with_observed_trailer(m, "Session-Observed: A1 (declared, pid 1)")
    assert m == m2
    out = SC.with_route_trailer(m)
    assert out.endswith("Commit-Route: safe_commit\nCommit-Session: A1\nSession-Observed: A1 (declared, pid 1)\n")
    assert SC.with_observed_trailer("x", None) == "x"


def test_no_observed_trailer_is_stamped_under_pytest(monkeypatch):
    monkeypatch.delenv(SI.LIVE_UNDER_TEST, raising=False)
    assert SC.observed_trailer("A1") is None


# ---------------------------------------- every act written under a session name (CL-643, 2026-11-11)
# Hussain, via amos-assistant: "can we also make sure the build is properly routed as well".
import importlib.util as _ilu


def _tool(name):
    spec = _ilu.spec_from_file_location(f"_tool_{name}", ROOT / "tools" / f"{name}.py")
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Reached(Exception):
    """The act passed its identity check and reached what it writes."""


def _generated_reading(session=None):
    es = _entries(_e(100, GEN, "derived"))
    return SI.reading(session, es, [9, 100], _alive((100, 1000)))


def _declared_reading(session=None):
    es = _entries(_e(100, "A1"))
    return SI.reading(session, es, [9, 100], _alive((100, 1000)))


@pytest.fixture
def generated(monkeypatch):
    monkeypatch.setattr(SI, "live_reading", lambda session=None, **kw: _generated_reading(session))


@pytest.fixture
def declared(monkeypatch):
    monkeypatch.setattr(SI, "live_reading", lambda session=None, **kw: _declared_reading(session))


def test_plant_a_generated_session_cannot_submit_a_close(generated, monkeypatch, capsys):
    cq = _tool("close_queue")
    monkeypatch.setattr(cq.CQ, "submit", lambda *a, **k: (_ for _ in ()).throw(_Reached()))
    assert cq.main(["submit", "F119-S28-RELEASE-FLOW", "--session", GEN]) == 1
    assert "generated name is not a declared one" in capsys.readouterr().out


def test_twin_a_declared_session_reaches_the_close_queue(declared, monkeypatch):
    cq = _tool("close_queue")
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)     # the board is the route's own test
    monkeypatch.setattr(cq, "_live", lambda: (_ for _ in ()).throw(_Reached()))
    with pytest.raises(_Reached):
        cq.main(["submit", "F119-S28-RELEASE-FLOW", "--session", "A1"])


@pytest.mark.parametrize("argv", [
    ["hand", "F1-X", "--session", "A2", "--by", "x"],
    ["rebind", "--session", "A2", "--by", "x", "--tree", ".", "--why", "w"],
    ["bind", "--session", "A2", "--role", "assistant", "--by", "x", "--tree", ".", "--why", "w"],
    ["report", "F1-X", "--session", "A2", "--by", "x", "--file", "r.json"],
])
def test_plant_a_generated_session_cannot_hand_bind_or_report(generated, monkeypatch, capsys, argv):
    asg = _tool("assignments")
    for fn in ("hand", "bind", "record_handoff"):
        monkeypatch.setattr(asg.AS, fn, lambda *a, **k: (_ for _ in ()).throw(_Reached()))
    rc = asg.main(argv)                         # a parse error is a failure: a plant never skips
    assert rc == 1 and "generated name is not a declared one" in capsys.readouterr().out


def test_twin_a_declared_session_hands_for_another(declared, monkeypatch):
    asg = _tool("assignments")
    monkeypatch.setattr(asg.AS, "hand", lambda *a, **k: (_ for _ in ()).throw(_Reached()))
    monkeypatch.setattr(asg, "_open_rows", lambda c: [])
    with pytest.raises(_Reached):
        asg.main(["hand", "F1-X", "--session", "A2", "--by", "amos-assistant"])


def test_plant_a_generated_session_cannot_make_a_worktree(generated, monkeypatch, capsys):
    wt = _tool("worktree")
    monkeypatch.setattr(wt.WT, "add", lambda *a, **k: (_ for _ in ()).throw(_Reached()))
    assert wt.main(["add", "A2", "--by", "x", "--why", "w"]) == 1
    assert "generated name is not a declared one" in capsys.readouterr().out


def test_twin_a_declared_session_makes_a_worktree_for_another(declared, monkeypatch):
    wt = _tool("worktree")
    monkeypatch.setattr(wt.WT, "add", lambda *a, **k: (_ for _ in ()).throw(_Reached()))
    with pytest.raises(_Reached):
        wt.main(["add", "A2", "--by", "amos-assistant", "--why", "w"])


def test_the_actor_check_reads_no_tree_and_no_other_name():
    """Acting FOR another session is what hand, report and worktree add are
    for: a declared actor naming another session is allowed outright."""
    es = _entries(_e(100, "amos-assistant"), _e(200, "A2"))
    r = SI.reading(None, es, [9, 100], _alive((100, 1000), (200, 1000)))
    assert SB.actor_refusal(identity=r) is None
    assert SB.actor_refusal(identity=_generated_reading()) is not None
    assert SB.actor_refusal(identity=SI.reading(None, es, [9, 8], _alive((100, 1000)))) is None


# ------------------------------------------------- CL-656 (RULED, ledger addendum 1147)
# Hussain: "recommendation taken and ruling given" - the commit, claim and close
# routes REFUSE an act while another live session runs under the same name; a
# session declaring ANOTHER name stays detected only.
def _namesake_reading(**kw):
    es = _entries(_e(100, "A1", sid="s1"), _e(300, "A1", sid="s2"))
    return SI.reading("A1", es, [9, 100], _alive((100, 1000), (300, 1000)), **kw)


def test_plant_cl656_the_route_refuses_a_second_live_window_under_the_name():
    r = _namesake_reading(refuse_namesakes=True)
    assert r.word == "REFUSED" and "addendum 1147 (CL-656)" in r.refusal and "pid 300" in r.refusal


def test_plant_cl656_route_refusal_asks_for_the_namesake_refusal(monkeypatch):
    """The commit, claim and close routes' one call turns the refusal ON."""
    seen = {}

    def fake(session, **kw):
        seen.update(kw)
        return _namesake_reading(**kw)
    monkeypatch.setattr(SI, "live_reading", fake)
    why = SB.route_refusal("A1", str(ROOT), events=[])
    assert seen.get("refuse_namesakes") is True and why is not None and "CL-656" in why


def test_twin_cl656_one_live_session_under_the_name_agrees():
    es = _entries(_e(100, "A1", sid="s1"), _e(300, "A1", sid="s2"))
    r = SI.reading("A1", es, [9, 100], _alive((100, 1000)), refuse_namesakes=True)   # 300 is gone
    assert r.word == "AGREES"


def test_twin_cl656_another_declared_name_stays_detected_on_the_route():
    es = _entries(_e(100, "A1"), _e(200, "A8"))
    r = SI.reading("A8", es, [9, 100], _alive((100, 1000), (200, 1000)), refuse_namesakes=True)
    assert r.word == "DETECTED" and r.refusal is None


def test_twin_cl656_acts_naming_a_recipient_do_not_refuse_a_namesake(monkeypatch):
    """hand, bind, rebind, report and worktree add are outside the ruling."""
    monkeypatch.setattr(SI, "live_reading", lambda session=None, **kw: _namesake_reading(**kw))
    assert SB.actor_refusal() is None
