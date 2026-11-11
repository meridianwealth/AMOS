"""The SessionStart hook (R-LAW-1, ledger addendum 940; F121 / CL-446): it
presents the session's binding and open hands, each standing rule's own first
sentence verbatim, and the §28 [AMENDED v1.7] block verbatim, under the
documented 10,000-character cap; it names what it could not read in one line,
cuts whole clauses (28.F last) rather than mid-sentence, and writes nothing."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from tools.hooks import session_start as H

REPO = Path(__file__).resolve().parents[1]

CLAUDE_MD = """# x

## Standing rules

Rules only.

- **Never regress a passing test.** Breaking one stops the milestone — fix or
  revert before continuing. Never ship a known regression.
- **Determinism:** never read the wall clock inside a decision path — thread it
  as a parameter. Never introduce unseeded randomness.
  *Why, specifically:* a reason that is not the rule.
- **Never log credentials.**

---

## Earned state

**Standing rule, extended (CL-167, ruled 2026-10-12):** in this tree, never run
`git stash --all`. They are not refused by git.
"""

NOTE = """# §28

Recovery returns to safe mode.
[AMENDED v1.7] (ruled 2026-10-28, addendum 932)
[AMENDED v1.7] Integration and release flow.

28.A  THREE LINES. """ + "a " * 300 + """

28.D  THE SESSION-START DUTY. """ + "d " * 300 + """

28.F  ONE SESSION, ONE TREE. """ + "f " * 300 + """

28.G  PREVENTION WAITS. """ + "g " * 300 + """
```
after the fence
"""


@pytest.fixture
def world(tmp_path, monkeypatch):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "CLAUDE.md").write_text(CLAUDE_MD, encoding="utf-8")
    vault = tmp_path / "vault"
    (vault / "01-architecture").mkdir(parents=True)
    (vault / H.S28_NOTE).write_text(NOTE, encoding="utf-8")
    board = tmp_path / "board"
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: AS.store_dir(board) / AS.LEDGER_NAME)
    AS.hand("F1-X", "S-A", by="t", on="2026-10-28", rows=["1"], root=board, tree=str(proj))
    return {"proj": proj, "vault": vault, "tmp": tmp_path}


def _compose(w, **kw):
    ev = {"source": "startup", "cwd": str(w["proj"]), **kw.pop("event", {"session_title": "S-A"})}
    return H.compose(ev, project=str(w["proj"]), vault=w["vault"], env={},
                     sessions_dir=str(w["tmp"] / "none"), **kw)


def test_it_presents_the_binding_the_hands_the_rules_and_the_block(world):
    out = _compose(world)
    assert "SESSION S-A: bound to" in out and "OPEN HANDS: F1-X" in out
    assert "- Never regress a passing test. Breaking one stops the milestone — fix or revert before continuing." in out
    assert "- Determinism: never read the wall clock inside a decision path — thread it as a parameter." in out
    assert "a reason that is not the rule" not in out
    assert "- Never log credentials." in out
    assert "in this tree, never run `git stash --all`." in out
    assert "[AMENDED v1.7] Integration and release flow." in out and "after the fence" not in out
    assert "COULD NOT READ" not in out and len(out) <= H.CAP


def test_an_unnamed_session_is_said_so(world):
    out = _compose(world, event={})
    assert "SESSION: no declared name" in out


def test_what_it_cannot_read_is_named_in_one_line(world, tmp_path):
    (world["proj"] / "CLAUDE.md").unlink()
    out = H.compose({"session_title": "S-A", "cwd": str(world["proj"])}, project=str(world["proj"]),
                    vault=tmp_path / "nowhere", env={}, sessions_dir=str(tmp_path / "none"))
    lines = [x for x in out.split("\n") if x.startswith("COULD NOT READ")]
    assert len(lines) == 1 and "CLAUDE.md" in lines[0] and "section 28" in lines[0]
    assert len(lines[0]) <= H.UNREAD_ROOM


def test_whole_clauses_are_cut_with_28F_last(world, monkeypatch):
    full = _compose(world)
    monkeypatch.setattr(H, "BUDGET", len(full) - 500)
    out = _compose(world)
    assert "28.G" in out.split("not shown")[0].split("clauses")[-1] and "28.F  ONE SESSION" in out
    monkeypatch.setattr(H, "BUDGET", len(full) - 1700)          # three planted clauses' worth
    out = _compose(world)
    assert "28.F  ONE SESSION" in out and "28.A  THREE" not in out and "28.D  THE" not in out
    assert out.rstrip().endswith("read them in the note")


def test_it_writes_nothing(world):
    before = sorted((p, p.stat().st_mtime_ns) for p in world["tmp"].rglob("*") if p.is_file())
    _compose(world)
    after = sorted((p, p.stat().st_mtime_ns) for p in world["tmp"].rglob("*") if p.is_file())
    assert before == after


def test_the_real_files_fit_under_the_cap_and_carry_every_standing_rule():
    text = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    rules = H.standing_rules(text)
    section = text[text.find("\n## Standing rules"):text.find("\n## Earned state")]
    assert len(rules) == section.count("\n- **") + text.count("\n**Standing rule, extended")
    assert all(len(r) <= H.RULE_CHARS for r in rules)


def test_the_hook_always_exits_zero(monkeypatch, capsys):
    import io
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert H.main() == 0 and "COULD NOT READ" in capsys.readouterr().out


def test_the_text_reaches_the_session_as_utf8_whatever_the_console_code_page():
    import io
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")          # Windows' piped stdout
    H.emit("28.F \u2014 one tree, \u00a728\n", stream)
    assert raw.getvalue().decode("utf-8") == "28.F \u2014 one tree, \u00a728\n"


def test_twin_a_plain_write_through_the_code_page_is_not_utf8():
    """The plant the test above stands on: the pre-fix `sys.stdout.write`."""
    import io
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")
    stream.write("28.F \u2014 one tree\n")
    stream.flush()
    with pytest.raises(UnicodeDecodeError):
        raw.getvalue().decode("utf-8")


def test_a_failing_shell_hook_is_named_at_session_start(tmp_path):
    from adaptive_apex.governance import shell_law as SL
    SL.append_rows(tmp_path, [SL.hook_error_row(at="2026-10-29T09:00:00+00:00", error="RuntimeError"),
                              SL.hook_error_row(at="2026-10-29T09:01:00+00:00", error="KeyError"),
                              SL.hook_error_row(at="2026-10-28T23:00:00+00:00", error="RuntimeError")])
    line = H.hook_errors_line(tmp_path, "2026-10-29")
    assert line.startswith("SHELL HOOK FAILING: 2 shell call(s) on 2026-10-29 ran UNJUDGED")
    assert "KeyError, RuntimeError" in line


def test_twin_a_quiet_day_prints_no_failing_line(tmp_path):
    from adaptive_apex.governance import shell_law as SL
    SL.append_rows(tmp_path, [SL.hook_error_row(at="2026-10-28T23:00:00+00:00", error="RuntimeError")])
    assert H.hook_errors_line(tmp_path, "2026-10-29") is None
    assert H.hook_errors_line(tmp_path / "absent", "2026-10-29") is None


# ------------------------------------------------------------------ F154 / CL-646: what a fresh session is told
def _session_route_lines(out):
    return [ln for ln in out.split("\n") if ln.startswith(("BUILD METHOD:", "ASKS OF HUSSAIN:"))]


def test_a_fresh_engineering_session_is_told_the_method_and_where_its_asks_go(world):
    """The plant: before F154 a fresh session's start text carried the close route and neither line, so a
    session cleared mid-programme learnt neither the method skill nor addendum 1134's route."""
    for event in ({"session_title": "S-A"}, {}):                 # a named session, and an unnamed one
        out = _compose(world, event=event)
        assert H.BUILD_METHOD_LINE in out and H.ASK_ROUTE_LINE in out
        assert "/build-method" in H.BUILD_METHOD_LINE
        assert "amos-assistant" in H.ASK_ROUTE_LINE and "CL-167" in H.ASK_ROUTE_LINE and "1134" in H.ASK_ROUTE_LINE
        assert len(out) <= H.CAP


def test_twin_the_assistant_is_not_told_to_bring_its_asks_to_itself(world):
    from adaptive_apex.governance import close_queue as CQ
    out = _compose(world, event={"session_title": CQ.ASSISTANT_SESSION})
    assert _session_route_lines(out) == []


def test_the_two_lines_stand_before_anything_the_budget_cuts(world, monkeypatch):
    full = _compose(world)
    monkeypatch.setattr(H, "BUDGET", full.find("STANDING RULES") + 40)   # past every 28 clause and most rules
    out = _compose(world)
    assert H.BUILD_METHOD_LINE in out and H.ASK_ROUTE_LINE in out
    assert out.index(H.ASK_ROUTE_LINE) < out.index("STANDING RULES")


def test_the_real_start_text_carries_both_lines_under_the_cap():
    out = H.compose({"cwd": str(REPO)}, project=str(REPO), env={"AMOS_SESSION": "S-F154-probe"})
    assert H.BUILD_METHOD_LINE in out and H.ASK_ROUTE_LINE in out and len(out) <= H.CAP


def test_a_dropped_clause_notice_is_counted_before_the_text_is_said_to_fit(world, monkeypatch):
    """F154 leftover: `fit` judged the text to fit WITHOUT the "not shown" notice it then appended, so a text
    landing within the notice's length of the budget was cut at the budget, the notice and 28.F's tail with
    it (measured 2026-11-11 on an unnamed session: 10,424 raw, 9,680 after two clauses, over 9,700 with the
    notice)."""
    full = _compose(world)
    g = len(full) - full.index("\n\n28.G")                      # the last clause, with its separator
    monkeypatch.setattr(H, "BUDGET", len(full) - g + 10)        # fits without the notice, not with it
    out = _compose(world)
    assert "cut at the hook's budget" not in out
    assert out.rstrip().endswith("read them in the note") and "28.G" in out.split("not shown")[0]
    assert "28.F  ONE SESSION, ONE TREE. " + "f " * 299 + "f" in out   # 28.F whole, never cut mid-clause
    assert len(out) <= H.BUDGET


def test_twin_a_text_under_the_budget_carries_no_notice(world, monkeypatch):
    full = _compose(world)
    monkeypatch.setattr(H, "BUDGET", len(full))
    assert _compose(world) == full and "not shown" not in full


# ------------------------------------------------- F119 / CL-643 (session A1)
def _live_entry(reg, pid, name, sid, source="user"):
    from adaptive_apex.governance import session_identity as SI
    reg.mkdir(exist_ok=True)
    (reg / f"{pid}.json").write_text(json.dumps({"pid": pid, "name": name, "nameSource": source,
                                                 "sessionId": sid,
                                                 "procStart": SI.creation_time(pid)}), encoding="utf-8")


def test_plant_a_generated_name_is_printed_no_binding_and_no_hands(world):
    """PLANT (CL-643): a fresh session whose GENERATED name is a board name
    holding a hand was printed that hand. It now reads as undeclared."""
    reg = world["tmp"] / "reg"
    _live_entry(reg, os.getpid(), "S-A", "sid-fresh", source="derived")
    out = H.compose({"source": "startup", "cwd": str(world["proj"]), "session_id": "sid-fresh"},
                    project=str(world["proj"]), vault=world["vault"], env={}, sessions_dir=str(reg))
    assert "SESSION: no declared name" in out
    assert "F1-X" not in out


def test_twin_a_declared_name_is_printed_its_hands(world):
    reg = world["tmp"] / "reg"
    _live_entry(reg, os.getpid(), "S-A", "sid-a")
    out = H.compose({"source": "startup", "cwd": str(world["proj"]), "session_id": "sid-a"},
                    project=str(world["proj"]), vault=world["vault"], env={}, sessions_dir=str(reg))
    assert "OPEN HANDS: F1-X" in out and "NAME COLLISION" not in out


def test_a_second_live_window_under_the_name_is_printed_a_collision(world):
    reg = world["tmp"] / "reg"
    _live_entry(reg, os.getpid(), "S-A", "sid-a")
    _live_entry(reg, os.getppid(), "S-A", "sid-b")
    out = H.compose({"source": "startup", "cwd": str(world["proj"]), "session_id": "sid-a"},
                    project=str(world["proj"]), vault=world["vault"], env={}, sessions_dir=str(reg))
    assert f"NAME COLLISION: 1 other live session(s) also run as S-A (pid {os.getppid()})" in out
