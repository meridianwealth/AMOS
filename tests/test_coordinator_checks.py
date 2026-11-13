"""F149 / CL-616 role 2: the coordinator's checks at the act. Plants are the recorded incidents'
shapes; each has a healthy twin on the same path."""
import importlib.util
import json
from pathlib import Path

from adaptive_apex.governance import coordinator_checks as CC

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("coordinator_stop", ROOT / "tools/hooks/coordinator_stop.py")
HOOK = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(HOOK)

TWO = "State.\n\nWho builds F164?\n\nAnd F149: close it now, or keep it open?"
ONE = ("CL-476, in plain terms: at what price does the judge score a decision?\n\nIt scores at the close.\n\n"
       "Recommendation: yes.\n\nOption 1 for CL-476, yes or no?")


def test_plant_two_asks_with_no_marker_blocks():
    assert len(CC.asks(TWO)) == 2
    assert "ONE QUESTION PER MESSAGE" in CC.stop_reason(TWO)


def test_twin_title_question_then_one_ask_is_silent():
    assert CC.asks(ONE) == ["Option 1 for CL-476, yes or no?"]
    assert CC.stop_reason(ONE) is None


def test_plant_carried_over_ask_after_the_marker_blocks():
    msg = ONE + "\n\nAnd still open from before: move F15 to prod-8a, yes or no?"
    assert len(CC.asks(msg)) == 2 and CC.stop_reason(msg)


def test_twin_an_echo_is_the_same_ask():
    msg = "Recommendation: accept.\n\nIs it solved that the ledgers are already backed up? Yes or no?"
    assert len(CC.asks(msg)) == 1
    assert len(CC.asks("Recommendation: (b).\n\nDoes the rule block from day one? Which: (a) or (b)?")) == 1


def test_quoted_words_code_and_blockquotes_are_not_asks():
    msg = ('He said *"is it break tested?"* and `why?` in code.\n\n> was that you?\n\n'
           "Recommendation: yes.\n\nAccept?")
    assert CC.asks(msg) == ["Accept?"]


def test_never_blocks_twice_in_a_row():
    assert CC.stop_reason(TWO, stop_hook_active=True) is None


def test_prompt_note_only_for_a_bare_affirmative_after_two_open_asks():
    two = ["Who builds F164?", "close F149 now, or keep it open?"]
    assert "at most ONE" in CC.prompt_note("yes", two, 1)
    assert CC.prompt_note("yes for 1 and 2 for 2", two, 1) is None        # twin: he grounded it himself
    assert CC.prompt_note("yes", ["Accept?"], 1) is None                   # twin: one ask
    same = ["Keep R-CL616-3 as built, with the answer key unchanged?"] * 2
    assert CC.prompt_note("yes", same, 2) is None                          # twin: one ask shown twice


def test_hook_is_silent_for_every_other_session(tmp_path):
    ev = {"hook_event_name": "Stop", "session_id": "s1", "last_assistant_message": TWO}
    assert HOOK.handle(ev, session="A1", base=tmp_path) == {}
    assert not list(tmp_path.iterdir())


def _rows(live):
    p = live / "data" / "governance" / "coordinator_checks.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_hook_blocks_then_grounds_then_resets(tmp_path):
    """TWIN of the report-only plant: in BLOCK mode the same events block, then ground, and record."""
    st, live = tmp_path / "state", tmp_path / "live"
    kw = dict(session="amos-assistant", mode="block", live=live, at="2026-11-13T10:00:00+00:00", base=st)
    ev = {"hook_event_name": "Stop", "session_id": "s1", "last_assistant_message": TWO}
    out = HOOK.handle(ev, **kw)
    assert out["decision"] == "block"
    again = HOOK.handle(dict(ev, stop_hook_active=True), **kw)
    assert again == {}
    up = {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "yes"}
    note = HOOK.handle(up, **kw)
    assert "at most ONE" in note["hookSpecificOutput"]["additionalContext"]
    assert HOOK.handle(up, **kw) == {}  # reset by his message
    assert [(r["check"], r["act"], r["mode"]) for r in _rows(live)] == [
        ("one_question", "blocked", "block"), ("bare_yes", "noted", "block")]


def test_plant_report_only_never_blocks_never_adds_context_and_records_every_would_be(tmp_path):
    """Hussain ruled "a" (ledger c86eda07): report-only for a week. The DEFAULT mode must never return a
    block or added context on events that block in BLOCK mode, and must record each would-be act."""
    st, live = tmp_path / "state", tmp_path / "live"
    kw = dict(session="amos-assistant", live=live, at="2026-11-13T10:00:00+00:00", base=st)
    ev = {"hook_event_name": "Stop", "session_id": "s1", "last_assistant_message": TWO}
    assert HOOK.handle(ev, **kw) == {}
    assert HOOK.handle(dict(ev, stop_hook_active=False), **kw) == {}
    up = {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "yes"}
    assert HOOK.handle(up, **kw) == {}
    rows = _rows(live)
    assert [(r["check"], r["act"], r["mode"]) for r in rows] == [
        ("one_question", "would_block", "report"), ("one_question", "would_block", "report"),
        ("bare_yes", "would_note", "report")]
    first = rows[0]
    assert first["n_asks"] == 2 and len(first["asks"]) == 2 and first["session_id"] == "s1"
    assert first["at"] == "2026-11-13T10:00:00+00:00" and first["on"] == "2026-11-13"
    assert "Who builds F164?" in first["decision_end"] and first["stops_seen"] == 1


def test_mode_is_a_deliberate_argument_and_a_typo_reports():
    assert HOOK.mode_of([]) == "report"
    assert HOOK.mode_of(["--mode", "report"]) == "report"
    assert HOOK.mode_of(["--mode", "Block"]) == "report"
    assert HOOK.mode_of(["--mode"]) == "report"
    assert HOOK.mode_of(["--mode", "block"]) == "block"


def test_an_unknown_mode_passed_to_handle_reports(tmp_path):
    ev = {"hook_event_name": "Stop", "session_id": "s3", "last_assistant_message": TWO}
    assert HOOK.handle(ev, session="amos-assistant", mode="blok", base=tmp_path) == {}


def test_hook_twin_single_ask_reply_is_silent_and_a_yes_passes(tmp_path):
    ev = {"hook_event_name": "Stop", "session_id": "s2", "last_assistant_message": ONE}
    assert HOOK.handle(ev, session="amos-assistant", base=tmp_path) == {}
    up = {"hook_event_name": "UserPromptSubmit", "session_id": "s2", "prompt": "yes"}
    assert HOOK.handle(up, session="amos-assistant", base=tmp_path) == {}
