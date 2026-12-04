"""F149 / CL-1062: the coordinator's one-question check must not count the turn's own STATE declaration
(F250 / CL-926, `session_state.parse`) as a decision ask. Plants are the live record's shapes (rows of
data/governance/coordinator_checks.jsonl after 2026-11-20, text reduced); each has a twin on the same path."""
import importlib.util
from pathlib import Path

from adaptive_apex.governance import coordinator_checks as CC
from adaptive_apex.governance import session_state as SS

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("coordinator_stop", ROOT / "tools/hooks/coordinator_stop.py")
HOOK = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(HOOK)

ONE_AND_STATE = ("Still with you: the public evidence repo is shipping vendor data. Make it private, or remove "
                 "the files?\n\nSTATE: WAITING-HUSSAIN public evidence repo ships vendor data: make private or "
                 "remove?")
TWO_AND_STATE = ("Who builds F164?\n\nAnd F149: close it now, or keep it open?\n\n"
                 "STATE: WAITING-HUSSAIN F164 builder?; F149 close?")


def test_red_plant_one_ask_and_its_state_line_is_one_ask():
    assert SS.parse(ONE_AND_STATE)[0] == SS.WAITING_HUSSAIN        # the declaration is a valid one
    assert CC.asks(ONE_AND_STATE) == ["Make it private, or remove the files?"]
    assert CC.stop_reason(ONE_AND_STATE) is None


def test_green_twin_two_asks_and_a_state_line_still_block():
    assert len(CC.asks(TWO_AND_STATE)) == 2
    assert "ONE QUESTION PER MESSAGE" in CC.stop_reason(TWO_AND_STATE)


def test_red_plant_decorated_state_line_is_stripped_too():
    """The owner's parser accepts leading markup (`**STATE:**`, `> STATE:`); so does the strip."""
    for deco in ("**STATE: WAITING-HUSSAIN keep or drop?**", "`STATE: WAITING-HUSSAIN keep or drop?`",
                 "_STATE: RUNNABLE next: may I land it?_"):
        msg = "Recommendation: keep.\n\nKeep the figure check, yes or no?\n\n" + deco
        assert len(CC.asks(msg)) == 1, deco


def test_green_twin_a_sentence_that_mentions_state_is_not_stripped():
    """Only a line the owner's parser reads as a declaration goes; prose naming STATE stays."""
    msg = "Recommendation: yes.\n\nShould the STATE: line carry the ask id? And may A5 land CL-1062?"
    assert len(CC.asks(msg)) == 2


def test_red_plant_the_state_line_does_not_push_a_real_ask_out_of_the_decision_end():
    """With no Recommendation marker the decision end is the last two paragraphs; a declaration line
    must not use one of the two, or a second real ask above it is missed."""
    msg = ("Who builds F164?\n\nStatus: A3 landed CL-1057 step 1.\n\nAnd F149: close it now, or keep it open?"
           "\n\nSTATE: WAITING-HUSSAIN F149 close?")
    assert len(CC.asks(msg)) == 1        # F164 is three paragraphs up, outside the end, with or without STATE
    msg2 = "Who builds F164?\n\nAnd F149: close it now, or keep it open?\n\nSTATE: WAITING-HUSSAIN F149 close?"
    assert len(CC.asks(msg2)) == 2


def test_red_plant_hook_report_mode_records_no_would_block_for_one_ask_and_state(tmp_path):
    ev = {"hook_event_name": "Stop", "session_id": "s1062", "last_assistant_message": ONE_AND_STATE}
    out = HOOK.handle(ev, session="amos-assistant", mode="block", live=tmp_path, at="2026-12-04T12:00:00+00:00",
                      base=tmp_path / "st")
    assert out == {}
    assert not HOOK.record_path(tmp_path).exists()


def test_green_twin_hook_block_mode_still_blocks_two_asks_and_state(tmp_path):
    ev = {"hook_event_name": "Stop", "session_id": "s1062b", "last_assistant_message": TWO_AND_STATE}
    out = HOOK.handle(ev, session="amos-assistant", mode="block", live=tmp_path, at="2026-12-04T12:00:00+00:00",
                      base=tmp_path / "st")
    assert out.get("decision") == "block"
    assert HOOK.record_path(tmp_path).exists()


def test_bare_yes_note_does_not_count_a_state_line_as_an_open_ask(tmp_path):
    """The prompt note reads the asks the Stop hook stored, so the same strip governs it."""
    base = tmp_path / "st"
    HOOK.handle({"hook_event_name": "Stop", "session_id": "s3", "last_assistant_message": ONE_AND_STATE},
                session="amos-assistant", mode="block", live=None, at="t", base=base)
    out = HOOK.handle({"hook_event_name": "UserPromptSubmit", "session_id": "s3", "prompt": "yes"},
                      session="amos-assistant", mode="block", live=None, at="t", base=base)
    assert "GROUNDING" not in str(out)
