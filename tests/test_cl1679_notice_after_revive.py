"""F252 / CL-1679 (session A15, 2026-12-24; reported by amos-assistant): the launcher's agent_missing notice said
"Nothing restarts it" while the same pass then revived the session (addendum 1975), and the assistant, acting on
the notice, started a duplicate A9. The pass now decides the revive first and the one notice says what happened.

Each RED plant reproduces the row on the code before this fix; the GREEN twin runs the same path healthy."""
from __future__ import annotations

from tests.test_f252_launcher_context import BUSY_F04, ROOT, WT, L, declared, ts

A11 = [declared("A11", "2026-12-23T18:27:27Z", "uuid-a11")]
NOW = "2026-12-23T19:35:02Z"


def _text(revived):
    got = L.missing_agent_due("A11", now=ts(NOW), agents=[], states=A11, busy=BUSY_F04, notices=[],
                              tree=WT.format("A11"), revived=revived)
    assert got is not None
    return got[0]


def test_cl1679_plant_a_revived_session_is_said_to_be_revived_with_its_job_and_no_start_command():
    t = _text({"verb": L.STARTED, "new_id": "39987af6", "at": "2026-12-24T03:35:02Z", "reason": ""})
    assert "REVIVED" in t and "39987af6" in t and "do NOT start it again" in t, t
    assert "Nothing restarts it" not in t and "claude --bg" not in t, t


def test_cl1679_plant_a_session_not_revived_names_why_and_keeps_the_start_command():
    t = _text({"verb": None, "reason": L.NIGHT_BOUND})
    assert f"NOT revived: {L.NIGHT_BOUND}" in t and "claude --bg -n A11 /build-method" in t, t
    f = _text({"verb": L.FAILED, "reason": "exit 1: no such tree"})
    assert "revive FAILED: exit 1: no such tree" in f and "claude --bg -n A11 /build-method" in f, f


def test_cl1679_plant_the_pass_decides_the_revive_before_it_sends_the_notice():
    src = (ROOT / "tools" / "launcher.py").read_text(encoding="utf-8")
    body = src[src.index("def main("):]
    i_rev, i_flag = body.index("L.revive("), body.index("flag_missing(d.session")
    assert i_rev < i_flag and "revived=got" in body[i_flag:i_flag + 300], (i_rev, i_flag)


def test_cl1679_twin_the_notice_still_names_the_session_its_hand_and_the_start_command():
    got = L.missing_agent_due("A11", now=ts(NOW), agents=[], states=A11, busy=BUSY_F04, notices=[],
                              tree=WT.format("A11"))
    assert got is not None and "F04-SHAPE-MAP-COVERAGE" in got[0] and "claude --bg -n A11 /build-method" in got[0]
