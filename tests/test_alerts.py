"""CL-89 — the alerts layer: outbox, rules, queue, content, Telegram adapter,
the loop's cycle, the daemon table and the watcher's dead-man's hook.

Every test plants its own estate under tmp_path; nothing reads the live data
directory. The clock is threaded everywhere (`now`, `day`, `hour`).
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.alerts import content, outbox as ob, queue, rules, telegram as tg

DAY = "2026-10-03"
NOW = 1_791_040_000.0            # an epoch inside 2026-10-03


# ------------------------------------------------------------- planting ----

def _w(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def _jsonl(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


def green_estate(root):
    """An estate on which NOTHING is wrong: armed switch, flat book, every
    order closed, every T2 row holding, newest addendum's rulings resolved,
    a nightly report that graded."""
    _w(root, "data/kill_switch.json", json.dumps({"enabled": True}))
    _w(root, "data/live_state.json", json.dumps({"schema_version": "live_state_v1", "saved_ts": NOW,
                                                 "state": {"lifecycle": {"state": "FLAT", "symbol": "BTC-USD"}, "orders": {}}}))
    _w(root, "data/health/work_orders.jsonl", _jsonl([
        {"order_id": "WO-2026-10-01-0001", "status": "CLOSED", "money_path": True, "lenses": ["ALIVE"],
         "finding_ids": ["F-1"], "severity": 3.0, "origin_component_no": 46}]))
    _w(root, "data/health/closure_chain.jsonl", _jsonl([
        {"finding_id": "F-1", "fix_class": "C", "state": "DETECTED", "history": [{"to": "DETECTED", "evidence": "x: y"}]}]))
    _w(root, "data/tester/t2_status.json", json.dumps({"as_of": DAY, "status": {
        "S-1": {"state": "HOLDING_AT_T1", "why": "n below the floor"}}}))
    _w(root, "data/health/full_assurance_report.json", json.dumps({
        "run_on": "2026-10-02", "checker_words": {"ALIVE": "ok", "CORRECT": "ok"}, "no_overall_number": True}))
    _w(root, "data/health/watcher_heartbeat.json", json.dumps({"last_cycle_epoch": NOW - 60, "day": DAY, "alarms_this_cycle": 0}))
    _w(root, "MILESTONE_LEDGER.md",
       "# ledger\n\n## Addendum 1 — first\n\nbody\n\nRULINGS. none raised.\n\nFILES. none.\n")


class FakeSender:
    """Records every send; `fail_n` first sends fail; `retry_after_once`
    returns one 429 with retry_after before accepting."""
    def __init__(self, fail_n=0, retry_after_once=None, chat_id="42"):
        self.sent = []
        self.fail_n = fail_n
        self.retry_after_once = retry_after_once
        self.chat_id = chat_id
        self.answered = []
        self.update_batches = []

    def send(self, text, *, silent=False, buttons=None):
        if self.retry_after_once is not None:
            ra, self.retry_after_once = self.retry_after_once, None
            return {"ok": False, "retry_after": ra, "error": "429"}
        if self.fail_n > 0:
            self.fail_n -= 1
            return {"ok": False, "retry_after": None, "error": "pipe down"}
        self.sent.append({"text": text, "silent": silent, "buttons": buttons})
        return {"ok": True, "message_id": len(self.sent), "retry_after": None}

    def updates(self, *, offset, timeout_s=20):
        batch = self.update_batches.pop(0) if self.update_batches else []
        return {"ok": True, "result": batch}

    def answer_callback(self, cid, text):
        self.answered.append((cid, text))
        return {"ok": True}


class Clock:
    def __init__(self):
        self.slept = 0.0

    def sleep(self, s):
        self.slept += s


def _cand(tier, key, title="T"):
    return rules.Candidate(tier, key, key, title, ("line one",), "planted", 50)


# --------------------------------------------------------------- outbox ----

def test_outbox_is_append_only_and_folds_state(tmp_path):
    root = str(tmp_path)
    ob.append(root, {"kind": "queued", "at": 1.0, "day": DAY, "key": "k", "tier": "P1"})
    ob.append(root, {"kind": "sent", "at": 2.0, "day": DAY, "key": "k", "tier": "P1"})
    ob.append(root, {"kind": "ack", "at": 3.0, "day": DAY, "key": "k", "tier": "P1"})
    rows = ob.read(root)
    assert [r["kind"] for r in rows] == ["queued", "sent", "ack"]
    st = ob.fold(rows)["k"]
    assert st.sends == 1 and st.acked_at == 3.0 and not st.open
    # a fresh `sent` after the ack re-opens the key: the same fault, back
    ob.append(root, {"kind": "sent", "at": 4.0, "day": DAY, "key": "k", "tier": "P1"})
    st = ob.fold(ob.read(root))["k"]
    assert st.open and st.acked_at is None and st.sends == 2


def test_outbox_refuses_malformed_rows_and_tolerates_a_torn_line(tmp_path):
    root = str(tmp_path)
    with pytest.raises(ob.OutboxMisuse):
        ob.append(root, {"kind": "sent", "at": 1.0})
    with pytest.raises(ob.OutboxMisuse):
        ob.append(root, {"kind": "invented", "at": 1.0, "day": DAY, "key": "k", "tier": "P1"})
    ob.append(root, {"kind": "sent", "at": 1.0, "day": DAY, "key": "k", "tier": "P1"})
    with open(ob.path(root), "a", encoding="utf-8") as fh:
        fh.write('{"kind": "sent", "at": 2.0, "da')          # a torn concurrent append
    rows, torn = ob.read_with_torn(root)
    assert len(rows) == 1 and torn == 1


# ---------------------------------------------------------------- rules ----

def test_green_estate_produces_no_candidate(tmp_path):
    """THE GREEN PLANT: nothing wrong -> nothing to send, by construction."""
    root = str(tmp_path); green_estate(root)
    cands, diags = rules.evaluate(root, now=NOW, day=DAY, daemon_alive={"tester": True})
    assert cands == []
    assert any("circuit breaker" in d for d in diags)      # the unobservable is NAMED


def test_tripped_kill_switch_stuck_entry_and_dead_daemon_are_p0(tmp_path):
    root = str(tmp_path); green_estate(root)
    _w(root, "data/kill_switch.json", json.dumps({"enabled": False, "tripped_by": "parity_defect", "detail": "x"}))
    _w(root, "data/live_state.json", json.dumps({"state": {"lifecycle": {
        "state": "ENTRY_SUBMITTED", "symbol": "BTC-USD", "entry_order_id": "o1",
        "entry_ts": NOW - rules.STUCK_ENTRY_S - 1}, "orders": {}}}))
    cands, _ = rules.evaluate(root, now=NOW, day=DAY, daemon_alive={"tester": False, "fabric": True})
    tiers = {c.key: c.tier for c in cands}
    assert tiers == {"kill_switch:parity_defect": "P0", "stuck_entry:BTC-USD:o1": "P0", "daemon:tester": "P0"}


def test_a_recent_entry_is_not_stuck(tmp_path):
    root = str(tmp_path); green_estate(root)
    _w(root, "data/live_state.json", json.dumps({"state": {"lifecycle": {
        "state": "ENTRY_SUBMITTED", "symbol": "BTC-USD", "entry_order_id": "o1", "entry_ts": NOW - 600}, "orders": {}}}))
    cands, _ = rules.evaluate(root, now=NOW, day=DAY, daemon_alive={})
    assert cands == []


def test_p1_sources_open_money_path_order_input_task_t2_verdict_ruling(tmp_path):
    root = str(tmp_path); green_estate(root)
    _w(root, "data/health/work_orders.jsonl", _jsonl([
        {"order_id": "WO-2026-10-03-0001", "status": "OPEN", "money_path": True, "lenses": ["ALIVE"],
         "finding_ids": ["F-1"], "severity": 3.0, "origin_component_no": 46},
        {"order_id": "WO-2026-10-03-0002", "status": "OPEN", "money_path": False, "lenses": ["CAPABILITY"],
         "finding_ids": ["F-2"], "severity": 1.0, "origin_component_no": 50}]))
    _w(root, "data/health/closure_chain.jsonl", _jsonl([
        {"order_id": "WO-2026-10-03-0002", "finding_id": "F-2", "fix_class": "I", "state": "DETECTED",
         "history": [{"to": "DETECTED", "evidence": "finding F-2: needs his envelope"}]}]))
    _w(root, "data/tester/t2_status.json", json.dumps({"as_of": DAY, "status": {
        "S-1": {"state": "HOLDING_AT_T1", "why": ""}, "S-2": {"state": "REFUSED", "why": "cost dial"}}}))
    _w(root, "MILESTONE_LEDGER.md",
       "# ledger\n\n## Addendum 7 — x\n\nbody\n\nRULINGS. (a) which lenses are P1 — OPEN.\n\nFILES. none.\n")
    cands, _ = rules.evaluate(root, now=NOW, day=DAY, daemon_alive={})
    keys = {c.key: c.tier for c in cands}
    assert keys["WO-2026-10-03-0001"] == "P1"            # money path, open
    assert "WO-2026-10-03-0002" not in keys              # capability churn is never an alert
    assert keys["input:WO-2026-10-03-0002"] == "P1"      # ...but its fix-class-I task is
    assert keys["t2:S-2:REFUSED"] == "P1" and "t2:S-1:HOLDING_AT_T1" not in keys
    assert keys["addendum:7:rulings"] == "P1"


def test_a_CC_sidecar_joins_the_bare_traded_symbol_and_uses_the_report_day(
        tmp_path, monkeypatch):
    """CL-531: vendor spelling and query time are both part of the join."""
    from adaptive_apex import config as ap_config
    from adaptive_apex.data_vendors import freshness as fr

    seen = {}
    monkeypatch.setattr(ap_config, "load_yaml", lambda path: {})
    monkeypatch.setattr(ap_config, "get_traded_universe", lambda cfg: ["BTC-USD"])

    def fake_scan(path, calendar=None, not_series=None, as_of=None):
        seen["as_of"] = as_of
        return [fr.Freshness("BTC-USD.CC", "vendor", "1d", "2026-09-25",
                             "2026-09-25", 3,
                             "3 trading days to query day 2026-09-28")]

    monkeypatch.setattr(fr, "scan", fake_scan)
    cands, diags = rules.stale_traded_series(str(tmp_path), day="2026-09-28")
    assert diags == [] and seen["as_of"] == "2026-09-28"
    assert [c.key for c in cands] == ["stale:BTC-USD.CC:1d"]
    assert rules._traded_symbol_key("BTC-USD.CC") == "BTC-USD"
    assert rules._traded_symbol_key("BRK.B.US") == "BRK.B.US"


def test_digest_is_dated_by_the_datas_day_not_the_clock(tmp_path):
    """THE CLOCK PLANT: the report ran on 10-02; the digest composed on
    10-03 says 10-02."""
    root = str(tmp_path); green_estate(root)
    lines, data_day = rules.digest(root, day=DAY, daemon_alive={"tester": True})
    assert data_day == "2026-10-02"
    text = content.render_digest(lines, data_day=data_day)
    assert "2026-10-02" in text and "no overall number" in text
    assert "<b>AMOS digest" in text


# ---------------------------------------------------------------- queue ----

def test_first_run_baselines_p1_and_still_sends_p0():
    decs = queue.plan([_cand("P0", "daemon:x"), _cand("P1", "WO-1")], {}, now=NOW, hour=12, day=DAY, first_run=True)
    kinds = {d.key: d.kind for d in decs}
    assert kinds == {"daemon:x": "send", "WO-1": "baseline"}


def test_storm_of_candidates_on_one_key_is_one_decision():
    """THE STORM PLANT: 500 REDs on one defect -> one message."""
    cands = [_cand("P1", "F-same") for _ in range(500)]
    decs = queue.plan(cands, {}, now=NOW, hour=12, day=DAY, first_run=False)
    assert len(decs) == 1 and decs[0].kind == "send"


def test_p0_repeats_at_30_min_escalates_at_60_and_stops_at_ack(tmp_path):
    root = str(tmp_path)
    ob.append(root, {"kind": "sent", "at": NOW, "day": DAY, "key": "daemon:x", "tier": "P0"})
    c = [_cand("P0", "daemon:x")]
    st = ob.fold(ob.read(root))
    assert queue.plan(c, st, now=NOW + 600, hour=12, day=DAY, first_run=False)[0].kind == "hold"
    d = queue.plan(c, st, now=NOW + 1801, hour=12, day=DAY, first_run=False)[0]
    assert d.kind == "repeat" and d.count == 2 and d.silent is False
    ob.append(root, {"kind": "repeat", "at": NOW + 1801, "day": DAY, "key": "daemon:x", "tier": "P0"})
    st = ob.fold(ob.read(root))
    assert queue.plan(c, st, now=NOW + 3700, hour=3, day=DAY, first_run=False)[0].kind == "escalate"  # quiet hours ignored
    ob.append(root, {"kind": "ack", "at": NOW + 3700, "day": DAY, "key": "daemon:x", "tier": "P0"})
    st = ob.fold(ob.read(root))
    assert queue.plan(c, st, now=NOW + 99999, hour=12, day=DAY, first_run=False)[0].kind == "skip_acked"


def test_mute_is_honoured_for_p1_and_ignored_for_p0(tmp_path):
    """THE MUTE PLANT: a P0 under mute still sends."""
    root = str(tmp_path)
    for k, t in (("WO-1", "P1"), ("daemon:x", "P0")):
        ob.append(root, {"kind": "sent", "at": NOW - 90000, "day": DAY, "key": k, "tier": t})
        ob.append(root, {"kind": "mute", "at": NOW - 10, "day": DAY, "key": k, "tier": t,
                         "muted_until": queue.mute_until(NOW - 10, "24h")})
    st = ob.fold(ob.read(root))
    decs = {d.key: d.kind for d in queue.plan([_cand("P1", "WO-1"), _cand("P0", "daemon:x")], st,
                                                now=NOW, hour=12, day=DAY, first_run=False)}
    assert decs["WO-1"] == "skip_muted"
    assert decs["daemon:x"] in ("repeat", "escalate")


def test_quiet_hours_defer_p1_never_p0():
    decs = {d.key: d.kind for d in queue.plan([_cand("P1", "WO-1"), _cand("P0", "daemon:x")], {},
                                                now=NOW, hour=2, day=DAY, first_run=False)}
    assert decs == {"WO-1": "defer", "daemon:x": "send"}


def test_resolved_key_gets_a_resolved_row_and_a_p0_a_silent_note(tmp_path):
    root = str(tmp_path)
    ob.append(root, {"kind": "sent", "at": NOW - 100, "day": DAY, "key": "daemon:x", "tier": "P0"})
    ob.append(root, {"kind": "sent", "at": NOW - 100, "day": DAY, "key": "WO-1", "tier": "P1"})
    st = ob.fold(ob.read(root))
    decs = queue.plan([], st, now=NOW, hour=12, day=DAY, first_run=False)
    assert {d.key: d.kind for d in decs} == {"daemon:x": "resolved", "WO-1": "resolved"}
    s = FakeSender(); clk = Clock()
    queue.dispatch(decs, root=root, sender=s, render=lambda d: f"resolved {d.key}", now=NOW, day=DAY, sleep=clk.sleep)
    assert len(s.sent) == 1 and s.sent[0]["silent"] is True and "daemon:x" in s.sent[0]["text"]
    kinds = [(r["key"], r["kind"]) for r in ob.read(root)[2:]]
    assert ("WO-1", "resolved") in kinds and ("daemon:x", "resolved") in kinds


def test_dispatch_paces_one_message_a_second(tmp_path):
    """THE RATE PLANT: 50 sends -> at least 49 seconds of sleeping, and no
    429 surfaces as a success."""
    root = str(tmp_path)
    decs = queue.plan([_cand("P1", f"WO-{i}") for i in range(50)], {}, now=NOW, hour=12, day=DAY, first_run=False)
    s = FakeSender(retry_after_once=7.0); clk = Clock()
    res = queue.dispatch(decs, root=root, sender=s, render=lambda d: d.key, now=NOW, day=DAY, sleep=clk.sleep)
    assert len(s.sent) == 50 and all(r["ok"] for r in res)
    assert clk.slept >= 49 + 7.0
    rows = ob.read(root)
    assert sum(1 for r in rows if r["kind"] == "queued") == 50
    assert sum(1 for r in rows if r["kind"] == "sent") == 50


def test_dispatch_records_failures_and_the_dead_pipe_clock(tmp_path):
    """THE DEAD-PIPE PLANT: failed rows, never silence; the first-failure
    clock starts at the first refusal after the last success."""
    root = str(tmp_path)
    decs = queue.plan([_cand("P1", "WO-1"), _cand("P1", "WO-2")], {}, now=NOW, hour=12, day=DAY, first_run=False)
    s = FakeSender(fail_n=5); clk = Clock()
    res = queue.dispatch(decs, root=root, sender=s, render=lambda d: d.key, now=NOW, day=DAY, sleep=clk.sleep)
    assert [r["ok"] for r in res] == [False, False]
    rows = ob.read(root)
    assert [r["kind"] for r in rows] == ["queued", "failed", "queued", "failed"]
    assert ob.first_failure_since_ok(rows) == NOW
    st = ob.fold(rows)["WO-1"]
    assert st.sends == 0 and st.last_result == "pipe down"


def test_dispatch_refuses_a_body_the_content_rules_fail(tmp_path):
    """THE LEAK PLANT: a body carrying the token is refused, structurally."""
    root = str(tmp_path)
    token = "123456:ABCDEFtoken"
    decs = queue.plan([_cand("P1", "WO-1")], {}, now=NOW, hour=12, day=DAY, first_run=False)
    s = FakeSender(); clk = Clock()
    queue.dispatch(decs, root=root, sender=s, render=lambda d: f"see {token}", now=NOW, day=DAY, sleep=clk.sleep,
                   content_check=lambda t: content.violations(t, [token]))
    assert s.sent == []
    rows = ob.read(root)
    assert rows[-1]["kind"] == "failed" and "credential" in rows[-1]["result"]
    assert token not in json.dumps(rows)                 # the refusal never quotes the value


def test_unconfigured_records_once_per_key_per_day_and_sends_nothing(tmp_path):
    root = str(tmp_path)
    decs = queue.plan([_cand("P0", "daemon:x")], {}, now=NOW, hour=12, day=DAY, first_run=False)
    s = FakeSender(); clk = Clock()
    for _ in range(3):
        queue.dispatch(decs, root=root, sender=s, render=lambda d: d.key, now=NOW, day=DAY, sleep=clk.sleep, configured=False)
    assert s.sent == [] and [r["kind"] for r in ob.read(root)] == ["unconfigured"]


# -------------------------------------------------------------- content ----

def test_content_refuses_credentials_the_word_compliant_and_a_metric_shape():
    secrets = ["s3cr3tvalue", "77"]                          # the 2-char one is too short to count
    assert content.violations("all well", secrets) == []
    assert "credential" in content.violations("key s3cr3tvalue here", secrets)[0]
    assert content.violations("AMOS is Sharia-compliant", [])  # G1-CERT
    assert content.violations("source: data/compliance/review_queue.jsonl", []) == []   # a path is not a claim
    assert content.violations("net sharpe 0.83 published", [])
    assert content.violations("77 orders open", secrets) == []


def test_render_cuts_at_4096_with_a_visible_mark_and_escapes_html():
    text = content.render_alert(tier="P1", title="<b>x</b>", lines=["y" * 5000], source="s", key="k", data_day=DAY)
    assert len(text) <= content.MAX_LEN and text.endswith(content.TRUNCATION_MARK)
    assert "&lt;b&gt;x&lt;/b&gt;" in text


def test_secret_values_reads_env_file_and_telegram_keys_without_printing(tmp_path):
    root = str(tmp_path)
    _w(root, ".env", "KRAKEN_API_KEY=abcdefgh12345\nSHORT=ab\n")
    vals = content.secret_values(root, environ={"TELEGRAM_BOT_TOKEN": "tok:ABCDEFGHIJ"})
    assert set(vals) == {"abcdefgh12345", "tok:ABCDEFGHIJ"}
    assert content.scrub("x tok:ABCDEFGHIJ y", vals) == "x <secret> y"


# ------------------------------------------------------------- telegram ----

def test_telegram_adapter_handles_429_errors_and_scrubs_the_token():
    calls = []

    def http(url, payload, timeout):
        calls.append((url, payload))
        if len(calls) == 1:
            return 429, {"ok": False, "error_code": 429, "parameters": {"retry_after": 3}}
        if len(calls) == 2:
            return 400, {"ok": False, "description": "Bad Request: chat not found for bot 123:TOKEN"}
        return 200, {"ok": True, "result": {"message_id": 9}}

    t = tg.Telegram(token="123:TOKEN", chat_id="42", http=http)
    r1 = t.send("a")
    assert r1["ok"] is False and r1["retry_after"] == 3.0
    r2 = t.send("b")
    assert r2["ok"] is False and "TOKEN" not in r2["error"] and "<token>" in r2["error"]
    r3 = t.send("c", silent=True, buttons=tg.buttons_for("WO-1", "P1"))
    assert r3["ok"] and r3["message_id"] == 9
    assert calls[-1][1]["disable_notification"] is True
    assert calls[-1][1]["reply_markup"]["inline_keyboard"][0][1]["callback_data"] == "mute:WO-1:24h"
    assert "123:TOKEN" in calls[-1][0]                 # the URL carries it — and is never logged


def test_from_env_refuses_without_both_keys_naming_only_the_keys(tmp_path, monkeypatch):
    root = str(tmp_path)
    _w(root, ".env", "TELEGRAM_BOT_TOKEN=abc:def\n")
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    with pytest.raises(tg.NotConfigured) as e:
        tg.Telegram.from_env(root=root)
    assert "abc:def" not in str(e.value) and "TELEGRAM_CHAT_ID" in str(e.value)


def test_commands_are_read_only_and_answer_one_chat(tmp_path):
    root = str(tmp_path); green_estate(root)
    ob.append(root, {"kind": "sent", "at": NOW - 10, "day": DAY, "key": "WO-1", "tier": "P1"})
    states = ob.fold(ob.read(root))
    kw = dict(root=root, now=NOW, day=DAY, chat_id="42", daemon_alive={"tester": True, "fabric": False},
              states=states, heartbeat_age_s=120.0)
    msg = lambda text, chat="42": {"update_id": 1, "message": {"chat": {"id": int(chat)}, "text": text}}
    assert tg.handle(msg("/status", chat="7"), **kw) is None                   # a foreign chat is ignored
    assert "fabric: DOWN" in tg.handle(msg("/status"), **kw).text
    assert "fix-class-I list empty" in tg.handle(msg("/tasks"), **kw).text
    assert tg.handle(msg("/digest"), **kw).html is True
    assert tg.handle(msg("/restart tester"), **kw).text == tg.REFUSAL
    # 2026-10-04 (rulings a–e): plain text is an ASK for the worker now, not a refusal;
    # the refusal returns only when the ask tier stands at COMMANDS (tests/test_alerts_ask.py)
    assert tg.handle(msg("hello"), **kw).ask_text == "hello"
    r = tg.handle(msg("/ack WO-1"), **kw)
    assert r.outbox_rows and r.outbox_rows[0]["kind"] == "ack"
    r = tg.handle(msg("/mute WO-1 7d"), **kw)
    assert r.outbox_rows[0]["kind"] == "mute" and r.outbox_rows[0]["muted_until"] == NOW + 7 * 86400
    cb = {"update_id": 2, "callback_query": {"id": "cb1", "data": "ack:WO-1", "message": {"chat": {"id": 42}}}}
    r = tg.handle(cb, **kw)
    assert r.callback_id == "cb1" and r.outbox_rows[0]["kind"] == "ack"


def test_why_reads_the_findings_own_fields(tmp_path):
    root = str(tmp_path)
    _w(root, "data/health/findings.jsonl", _jsonl([{"finding_id": "F-9", "symptom": "sym", "likely_cause": "cause",
                                                     "fix_class": "C", "lens": "ALIVE", "run_on": DAY}]))
    t = tg.why_text(root, "F-9")
    assert "symptom: sym" in t and "likely cause: cause" in t and "fix class: C" in t
    assert "no finding" in tg.why_text(root, "F-nope")


# ----------------------------------------------------------------- loop ----

def _loop():
    import importlib
    return importlib.import_module("scripts.loop_alerts")


def test_cycle_first_run_baselines_sends_the_p0_and_the_digest_and_writes_the_heartbeat(tmp_path):
    root = str(tmp_path); green_estate(root)
    _w(root, "data/health/work_orders.jsonl", _jsonl([
        {"order_id": "WO-2026-10-03-0001", "status": "OPEN", "money_path": True, "lenses": ["ALIVE"],
         "finding_ids": ["F-1"], "severity": 3.0, "origin_component_no": 46}]))
    la = _loop()
    s = FakeSender(); clk = Clock()
    # page_after_s=0: this test is about the first run's order; the daemon page's own
    # window (F129 / CL-540) is tests/test_cl540_daemon_pages.py
    summ = la.cycle(root, now=NOW, day=DAY, hour=9, sender=s, configured=True, sleep=clk.sleep, secrets=[],
                    poll=False, liveness={"tester": False, "fabric": True}, page_after_s=0)
    kinds = [(r["key"], r["kind"]) for r in ob.read(root)]
    assert ("WO-2026-10-03-0001", "baseline") in kinds
    assert ("daemon:tester", "sent") in kinds
    assert ("digest:" + DAY, "digest") in kinds
    assert summ["digest"] == "sent" and summ["sent"] == 1
    # the page, the digest, and the digest's second message (F129, R-CL514-1): the
    # activity section, silent like the digest. Was [False, True] until 2026-11-04.
    assert [m["silent"] for m in s.sent] == [False, True, True]
    assert "AMOS activity" in s.sent[2]["text"] and summ["activity"] == "sent"
    hb = json.load(open(os.path.join(root, la.HEARTBEAT_REL)))
    assert hb["configured"] is True and hb["last_cycle_epoch"] == NOW and "pid" not in hb
    # second cycle an hour later: P0 repeats, digest not re-sent
    summ2 = la.cycle(root, now=NOW + 3700, day=DAY, hour=10, sender=s, configured=True, sleep=clk.sleep, secrets=[],
                     poll=False, liveness={"tester": False, "fabric": True}, page_after_s=0)
    assert summ2["digest"] is None and summ2["decisions"].get("escalate") == 1


def test_cycle_files_a_red_receipt_after_thirty_minutes_of_a_dead_pipe(tmp_path):
    root = str(tmp_path); green_estate(root)
    la = _loop()
    s = FakeSender(fail_n=99); clk = Clock()
    la.cycle(root, now=NOW, day=DAY, hour=12, sender=s, configured=True, sleep=clk.sleep, secrets=[],
             poll=False, liveness={"tester": False})
    la.cycle(root, now=NOW + 1900, day=DAY, hour=12, sender=s, configured=True, sleep=clk.sleep, secrets=[],
             poll=False, liveness={"tester": False})
    rows = ob.read(root)
    assert any(r["kind"] == "pipe_red" for r in rows)
    led = os.path.join(root, "data", "health", "harness_ledger.jsonl")
    recs = [json.loads(l) for l in open(led, encoding="utf-8") if l.strip()]
    assert any(r["question_id"] == "WATCH.alerts_pipe" and r["outcome"] == "RED" for r in recs)


def test_cycle_answers_commands_and_advances_the_offset(tmp_path):
    root = str(tmp_path); green_estate(root)
    la = _loop()
    s = FakeSender(); clk = Clock()
    s.update_batches = [[{"update_id": 11, "message": {"chat": {"id": 42}, "text": "/status"}},
                         {"update_id": 12, "message": {"chat": {"id": 42}, "text": "/delete everything"}}]]
    summ = la.cycle(root, now=NOW, day=DAY, hour=12, sender=s, configured=True, sleep=clk.sleep, secrets=[],
                    poll=True, liveness={"tester": True})
    assert summ["commands"] == 2
    assert any(tg.REFUSAL in m["text"] for m in s.sent)
    assert json.load(open(os.path.join(root, la.OFFSET_REL)))["offset"] == 13


# ------------------------------------------------- daemon table & watcher ----

def test_the_alerts_loop_is_managed_and_takes_no_date():
    import scripts.daemon_manager as dm
    argv, log = dm.LOOPS["alerts"]
    assert argv[0] == "scripts/loop_alerts.py" and "--run-on" not in argv
    assert log.startswith("data/alerts/")
    src = open(dm.__file__, encoding="utf-8").read()
    assert "loop_alerts\\\\.py" in src          # in the ghost pattern


def test_watcher_raises_on_a_stale_alerts_heartbeat_and_a_missing_digest(tmp_path):
    from adaptive_apex.health import watcher as w
    root = str(tmp_path)
    # 10:00 local on the day: past the digest deadline, and no digest row
    import datetime as dt
    now = dt.datetime(2026, 10, 3, 10, 0).timestamp()
    _w(root, "data/alerts/heartbeat.json", json.dumps({"last_cycle_epoch": now - 3600, "day": DAY, "configured": True}))
    receipts, _hb = w.run_cycle(DAY, now, root=root, health_root=os.path.join(root, "health"))
    qids = {r.question_id: r.outcome for r in receipts}
    assert qids.get("WATCH.alerts_notifier") == "RED"
    assert qids.get("WATCH.alerts_digest") == "RED"
    # a fresh heartbeat with today's digest: neither fires
    _w(root, "data/alerts/heartbeat.json", json.dumps({"last_cycle_epoch": now - 60, "day": DAY, "configured": True}))
    _w(root, "data/alerts/outbox.jsonl", _jsonl([{"kind": "digest", "at": now, "day": DAY, "key": "digest", "tier": "P2"}]))
    receipts, _ = w.run_cycle(DAY, now, root=root, health_root=os.path.join(root, "health2"))
    assert not {r.question_id for r in receipts} & {"WATCH.alerts_notifier", "WATCH.alerts_digest"}
