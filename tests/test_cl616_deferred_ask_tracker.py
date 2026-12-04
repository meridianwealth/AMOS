"""F149 / CL-616, R-CL616-7's fix (Hussain, ledger 675ca109: "D with a fix so you can ask one at a time but the queue
should update with the second one right after than jumping onto the third"). The DEFERRED-ASK TRACKER, built
PROVISIONAL on research/R-CL616-7-deferred-ask-tracker.md (READY; gate v3 91fdac67 GREEN). Each plant has a healthy
twin on the same path. K3 and K5 were blind on the stores (their plants GREEN), so they are carried here on synthetic
turns."""
import importlib.util
import json
from pathlib import Path

from adaptive_apex.governance import coordinator_checks as CC

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("coordinator_stop_cl616_7", ROOT / "tools/hooks/coordinator_stop.py")
HOOK = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(HOOK)

TWO = "State.\n\nWho builds F164?\n\nAnd F149: close it now, or keep it open?"
TWO_B = "State.\n\nShall I present R-CL900-1?\n\nAnd should the nightly checker skip the vendor fetch on Sundays?"
ONE = "Done.\n\nWho builds F164?"
AT = "2026-12-04T15:00:00+00:00"


def _kw(tmp_path, mode="block"):
    return dict(session="amos-assistant", mode=mode, live=tmp_path / "live", at=AT, base=tmp_path / "st")


def _stop(msg, sid="s1", active=False):
    return {"hook_event_name": "Stop", "session_id": sid, "last_assistant_message": msg, "stop_hook_active": active}


def _prompt(text, sid="s1"):
    return {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": text}


def _ctx(out):
    return (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")


def _deferred(tmp_path):
    p = tmp_path / "live" / HOOK.DEFERRED_REL
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_plant_two_ask_turn_second_ask_comes_back_next(tmp_path):
    """PLANT: the blocked SECOND ask is the coordinator's next ask: keyed, named in the block, reminded at his
    next message, and not cleared by the follow-up that says it waits."""
    kw = _kw(tmp_path)
    out = HOOK.handle(_stop(TWO), **kw)
    assert out["decision"] == "block" and "D1" in out["reason"]
    assert HOOK.handle(_stop("Who builds F164? D1 waits.", active=True), **kw) == {}
    ctx = _ctx(HOOK.handle(_prompt("A3"), **kw))
    assert "D1" in ctx and "F149: close it now" in ctx
    acts = [r["act"] for r in _deferred(tmp_path)]
    assert acts == ["deferred", "reminded"]


def test_twin_one_ask_turn_defers_nothing_and_reminds_nothing(tmp_path):
    kw = _kw(tmp_path)
    assert HOOK.handle(_stop(ONE), **kw) == {}
    assert _ctx(HOOK.handle(_prompt("A3"), **kw)) == ""
    assert _deferred(tmp_path) == []


def test_plant_a_clear_loses_nothing(tmp_path):
    """K1: the queue lives on the record, keyed by the role; a new Claude session id still gets the reminder."""
    kw = _kw(tmp_path)
    HOOK.handle(_stop(TWO, sid="old"), **kw)
    assert "D1" in _ctx(HOOK.handle(_prompt("hello", sid="new"), **kw))


def test_plant_the_second_before_the_third(tmp_path):
    """K2: oldest first. Two blocked turns; the older deferred ask is reminded until it clears, then the newer."""
    kw = _kw(tmp_path)
    HOOK.handle(_stop(TWO), **kw)
    HOOK.handle(_stop(TWO_B), **kw)
    ctx = _ctx(HOOK.handle(_prompt("ok", sid="s1"), **kw))
    assert "D1" in ctx and "D2" not in ctx
    HOOK.handle(_stop("F149: close it now, or keep it open?\n\nSTATE: WAITING-HUSSAIN F149"), **kw)
    ctx = _ctx(HOOK.handle(_prompt("close it"), **kw))
    assert "D2" in ctx and "D1" not in ctx


def test_clears_by_key_by_state_id_and_by_match(tmp_path):
    rows = []
    new, _ = CC.tracker_defer(rows, ["And F149: close it now, or keep it open?", "Approve R-CL900-1?",
                                      "Should the nightly checker skip the vendor fetch on Sundays?"],
                              at=AT, session_id="s1")
    rows += new
    got = CC.tracker_on_reply(rows, "D1 was answered by your last message.\n\nSTATE: WAITING-HUSSAIN R-CL900-1\n",
                              reminded_key=None, his_question=False, fresh=[], at=AT)
    assert sorted((r["key"], r["how"]) for r in got) == [("D1", "key"), ("D2", "state_id")]
    rows += got
    got = CC.tracker_on_reply(rows, "Next.\n\nShould the nightly checker skip the vendor fetch on Sundays?",
                              reminded_key=None, his_question=False, fresh=[], at=AT)
    assert [(r["key"], r["how"]) for r in got] == [("D3", "match")]


def test_plant_passed_over_once_is_not_reminded_again(tmp_path):
    """K4 (Ancker 2017: a reminder passed over once is passed over again): reminded, he answers without a question,
    the reply raises a different ask: the item is PASSED and recorded, and never reminded after."""
    kw = _kw(tmp_path)
    HOOK.handle(_stop(TWO), **kw)
    assert "D1" in _ctx(HOOK.handle(_prompt("yes"), **kw))
    HOOK.handle(_stop("Done.\n\nTake (a) on R-CL814-2?"), **kw)
    assert "D1" not in _ctx(HOOK.handle(_prompt("yes"), **kw))
    passed = [r for r in _deferred(tmp_path) if r["act"] == "passed"]
    assert len(passed) == 1 and passed[0]["key"] == "D1" and "R-CL814-2" in passed[0]["over"]


def test_twin_his_own_question_is_not_a_pass_over(tmp_path):
    """K6: his message carries a question of his own; the coordinator serves him first; the item still waits."""
    kw = _kw(tmp_path)
    HOOK.handle(_stop(TWO), **kw)
    HOOK.handle(_prompt("what is the state of F19?"), **kw)
    HOOK.handle(_stop("F19 is open.\n\nShall I pull it back?"), **kw)
    assert "D1" in _ctx(HOOK.handle(_prompt("no"), **kw))
    assert [r for r in _deferred(tmp_path) if r["act"] == "passed"] == []


def test_plant_never_deferred_twice(tmp_path):
    """K7: the same two-ask turn blocked twice defers its second ask once; the block names the waiting key."""
    kw = _kw(tmp_path)
    HOOK.handle(_stop(TWO), **kw)
    out = HOOK.handle(_stop(TWO), **kw)
    assert "D1" in out["reason"]
    assert [r["act"] for r in _deferred(tmp_path)] == ["deferred"]


def test_plant_k3_a_jumped_ask_sharing_a_few_words_does_not_clear():
    """K3 on a synthetic turn (blind on the stores): a different ask with low word overlap must not clear."""
    rows, _ = CC.tracker_defer([], ["Should the nightly checker skip the vendor fetch on Sundays?"], at=AT,
                               session_id="s1")
    got = CC.tracker_on_reply(rows, "Next.\n\nShould the nightly report go to Telegram as well?",
                              reminded_key=None, his_question=False, fresh=[], at=AT)
    assert got == []
    assert CC.same_ask("Should the nightly report go to Telegram as well?",
                       "Should the nightly checker skip the vendor fetch on Sundays?", bar=0.1)  # a loose bar would


def test_plant_k5_an_asked_item_behind_an_older_head_clears():
    """K5 on a synthetic turn (blind on the stores): every waiting item is tried, not only the head."""
    rows, _ = CC.tracker_defer([], ["Approve the batch B-9?", "Should the nightly checker skip the vendor fetch "
                                    "on Sundays?"], at=AT, session_id="s1")
    got = CC.tracker_on_reply(rows, "Done.\n\nShould the nightly checker skip the vendor fetch on Sundays?",
                              reminded_key="D1", his_question=False, fresh=[], at=AT)
    assert ("D2", "cleared") in [(r["key"], r["act"]) for r in got]


def test_twin_report_mode_defers_and_reminds_nothing(tmp_path):
    kw = _kw(tmp_path, mode="report")
    assert HOOK.handle(_stop(TWO), **kw) == {}
    assert _ctx(HOOK.handle(_prompt("yes"), **kw)) == ""
    assert _deferred(tmp_path) == []
