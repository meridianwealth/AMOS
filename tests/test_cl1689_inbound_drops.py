"""F78 / CL-1689: the phone bot drops messages from another chat, and a privacy-mode
group never delivers free text; both were silent. Plants (RED on the parent
commit) and their GREEN twins on the same path. Every test plants its own estate
under tmp_path; nothing reads the live data directory; the clock is threaded.
"""
from __future__ import annotations

import importlib
import json
import os

from adaptive_apex.alerts import inbound, rules

from tests.test_alerts import DAY, NOW, Clock, FakeSender, green_estate


def _loop():
    return importlib.import_module("scripts.loop_alerts")


class ProbeSender(FakeSender):
    """FakeSender that also answers getMe / getChat as the live bot did on 2026-12-24."""
    def __init__(self, chat_type="group", can_read_all=False, **kw):
        super().__init__(**kw)
        self.chat_type, self.can_read_all = chat_type, can_read_all
        self.probes = 0

    def me(self):
        self.probes += 1
        return {"ok": True, "result": {"is_bot": True, "can_read_all_group_messages": self.can_read_all}}

    def chat(self):
        return {"ok": True, "result": {"type": self.chat_type}}


def _cycle(root, s, now=NOW):
    return _loop().cycle(root, now=now, day=DAY, hour=12, sender=s, configured=True, sleep=Clock().sleep,
                         secrets=[], poll=True, liveness={"tester": True}, plants=False)


def _hb(root):
    return json.load(open(os.path.join(root, _loop().HEARTBEAT_REL), encoding="utf-8"))


def test_plant_a_dm_to_the_bot_is_recorded_and_alerted_never_silent(tmp_path):
    """RED on the parent: the private-chat message left no row, no count, no candidate."""
    root = str(tmp_path); green_estate(root)
    s = ProbeSender(chat_type="private", can_read_all=None)
    s.update_batches = [[{"update_id": 21, "message": {"chat": {"id": 99001, "type": "private"},
                                                       "text": "what is open?"}}]]
    summ = _cycle(root, s)
    assert summ.get("foreign") == 1
    rows = [r for r in inbound.read(root) if r["kind"] == "foreign"]
    assert len(rows) == 1 and rows[0]["chat_type"] == "private"
    assert "99001" not in json.dumps(rows[0]) and "what is open" not in json.dumps(rows[0])  # no id, no text
    assert _hb(root)["foreign_updates_today"] == 1
    cands, _ = rules.evaluate(root, now=NOW + 60, day=DAY, daemon_alive={"tester": True})
    hit = [c for c in cands if c.key.startswith("inbound:foreign:")]
    assert len(hit) == 1 and hit[0].tier == rules.P1 and "private" in hit[0].lines[0]
    assert not any("what is open" in m["text"] for m in s.sent)        # never answered in the foreign chat
    assert json.load(open(os.path.join(root, _loop().OFFSET_REL)))["offset"] == 22


def test_twin_the_configured_chat_is_answered_and_records_no_drop(tmp_path):
    root = str(tmp_path); green_estate(root)
    s = ProbeSender(chat_type="private", can_read_all=None, chat_id="42")
    s.update_batches = [[{"update_id": 31, "message": {"chat": {"id": 42, "type": "private"}, "text": "/status"}}]]
    summ = _cycle(root, s)
    assert summ["commands"] == 1 and not summ.get("foreign")
    assert not [r for r in inbound.read(root) if r["kind"] == "foreign"]
    assert _hb(root)["foreign_updates_today"] == 0
    cands, _ = rules.evaluate(root, now=NOW + 60, day=DAY, daemon_alive={"tester": True})
    assert not [c for c in cands if c.key.startswith("inbound:")]


def test_plant_a_privacy_mode_group_is_probed_and_alerted_as_unreachable(tmp_path):
    """RED on the parent: no probe, no record, and the heartbeat read ask_rung ASK, asks 0."""
    root = str(tmp_path); green_estate(root)
    s = ProbeSender(chat_type="group", can_read_all=False)
    summ = _cycle(root, s)
    assert summ.get("inbound_reach") is False
    reach = [r for r in inbound.read(root) if r["kind"] == "reach"]
    assert len(reach) == 1 and reach[0]["free_text_reachable"] is False and reach[0]["chat_type"] == "group"
    assert _hb(root)["free_text_reachable"] is False
    cands, _ = rules.evaluate(root, now=NOW + 60, day=DAY, daemon_alive={"tester": True})
    hit = [c for c in cands if c.key.startswith("inbound:free_text_unreachable:")]
    assert len(hit) == 1 and hit[0].tier == rules.P1 and "setprivacy" in " ".join(hit[0].lines)
    # one probe per PROBE_EVERY_S, not per cycle
    _cycle(root, s, now=NOW + 60)
    assert s.probes == 1
    _cycle(root, s, now=NOW + inbound.PROBE_EVERY_S + 1)
    assert s.probes == 2
    # the episode keeps one key across probes (one condition, one alert)
    cands2, _ = rules.evaluate(root, now=NOW + inbound.PROBE_EVERY_S + 60, day=DAY, daemon_alive={"tester": True})
    assert [c.key for c in cands2 if c.key.startswith("inbound:free")] == [hit[0].key]


def test_twin_a_group_with_privacy_off_or_a_private_chat_is_reachable_and_quiet(tmp_path):
    for ctype, can in (("group", True), ("supergroup", True), ("private", None)):
        root = str(tmp_path / ctype); os.makedirs(root); green_estate(root)
        s = ProbeSender(chat_type=ctype, can_read_all=can)
        assert _cycle(root, s).get("inbound_reach") is True
        cands, _ = rules.evaluate(root, now=NOW + 60, day=DAY, daemon_alive={"tester": True})
        assert not [c for c in cands if c.key.startswith("inbound:")], ctype


def test_a_failed_probe_is_named_unknown_never_reachable(tmp_path):
    root = str(tmp_path); green_estate(root)
    s = ProbeSender()
    s.me = lambda: {"ok": False, "error": "http 401: Unauthorized"}
    _cycle(root, s)
    reach = [r for r in inbound.read(root) if r["kind"] == "reach"][-1]
    assert reach["free_text_reachable"] is None and any("getMe" in e for e in reach["errors"])
    cands, diags = rules.evaluate(root, now=NOW + 60, day=DAY, daemon_alive={"tester": True})
    assert not [c for c in cands if c.key.startswith("inbound:")]
    assert any("inbound reach unknown" in d for d in diags)


def test_the_unreachable_alert_stands_down_while_the_ask_tier_is_at_commands(tmp_path):
    root = str(tmp_path); green_estate(root)
    os.makedirs(os.path.join(root, "data", "alerts"), exist_ok=True)
    from adaptive_apex.alerts import ask
    with open(os.path.join(root, ask.RUNG_REL), "w", encoding="utf-8") as fh:
        json.dump({"rung": "COMMANDS", "reason": "planted"}, fh)
    _cycle(root, ProbeSender(chat_type="group", can_read_all=False))
    cands, _ = rules.evaluate(root, now=NOW + 60, day=DAY, daemon_alive={"tester": True})
    assert not [c for c in cands if c.key.startswith("inbound:free_text_unreachable:")]


def test_the_existing_foreign_chat_plant_still_holds_handle_answers_nothing():
    from adaptive_apex.alerts import ask_plants
    verdict, _ = ask_plants.plant_foreign_chat(".")
    assert verdict == "RED"            # a planted fault caught: handle never replies to a foreign chat
