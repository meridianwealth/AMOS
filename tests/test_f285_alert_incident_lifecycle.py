"""F285-ALERT-INCIDENT-LIFECYCLE: the notifier's incident state follows the condition's state.

CL-1225 an acknowledged key is resolved when its condition leaves, and its recurrence pages (P0 and P1);
CL-1226 a key whose source was not read is held `unobserved`, never resolved;
CL-1280 an ack or mute row carries the update's own provenance (update id, act, sender reference);
CL-1356 a ruling raise is resolved by its answer, not by a newer addendum landing;
CL-1224 (R-CL1224-1, PROVISIONAL) a daily standing-incidents list names every unresolved P1.
Each RED plant fails on the code before F285 (8005ed96); each GREEN twin is the same path, healthy.
Research note research/R-F285-alert-incident-lifecycle.md.
"""
from __future__ import annotations

import ast
import json
import os

from adaptive_apex.alerts import content, outbox as ob, queue, rules, telegram as tg
from adaptive_apex.alerts.rules import P0, P1, Candidate

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = 86400.0
T = 1798000000.0


def _c(key, tier=P1, **kw):
    return Candidate(tier, key, key, "T", ("x",), "f", 50, **kw)


def _poll(root, cands, now, unobserved=None, hour=12):
    st = ob.fold(ob.read(root))
    kw = {} if unobserved is None else {"unobserved": unobserved}    # the pre-F285 plan has no reach
    decs = queue.plan(cands, st, now=now, hour=hour, day="2026-12-25", first_run=False, **kw)

    class S:
        sent = []

        def send(self, text, silent=False, buttons=None):
            S.sent.append(text)
            return {"ok": True, "message_id": len(S.sent)}
    queue.dispatch(decs, root=root, sender=S(), render=lambda d: f"{d.kind} {d.key}", now=now,
                   day="2026-12-25", sleep=lambda s: None)
    return decs, S.sent


def _kinds(root, key):
    return [r["kind"] for r in ob.read(root) if r["key"] == key and r["kind"] != "queued"]


# ---------------------------------------------------------------- CL-1225 --

def test_cl1225_plant_an_acked_p0_key_is_resolved_and_its_recurrence_pages(tmp_path):
    root = str(tmp_path); k = "daemon:creation"
    _poll(root, [_c(k, P0)], T)
    ob.append(root, {"kind": "ack", "at": T + 60, "day": "d", "key": k, "tier": P0, "via": "telegram"})
    decs, sent = _poll(root, [], T + 3600)                       # the condition clears
    assert [d.kind for d in decs] == ["resolved"] and decs[0].record_only
    assert sent == [] and _kinds(root, k)[-1] == "resolved"      # recorded, not sent
    decs, sent = _poll(root, [_c(k, P0)], T + 3 * D)             # the same fault, back
    assert [d.kind for d in decs] == ["send"] and len(sent) == 1


def test_cl1225_plant_a_resolved_p1_key_that_recurs_is_sent_again(tmp_path):
    root = str(tmp_path); k = "stale:BTC-USD:1d"
    _poll(root, [_c(k)], T)
    _poll(root, [], T + 3600)
    assert _kinds(root, k)[-1] == "resolved"
    decs, sent = _poll(root, [_c(k)], T + 5 * D)
    assert [d.kind for d in decs] == ["send"] and len(sent) == 1
    assert ob.fold(ob.read(root))[k].open


def test_cl1225_twin_an_acked_key_whose_condition_persists_stays_quiet(tmp_path):
    root = str(tmp_path); k = "daemon:creation"
    _poll(root, [_c(k, P0)], T)
    ob.append(root, {"kind": "ack", "at": T + 60, "day": "d", "key": k, "tier": P0, "via": "telegram"})
    decs, sent = _poll(root, [_c(k, P0)], T + 2 * 3600)
    assert [d.kind for d in decs] == ["skip_acked"] and sent == []


def test_cl1225_twin_an_unacked_p1_inside_its_window_is_held(tmp_path):
    root = str(tmp_path); k = "t2:S-1:VOID"
    _poll(root, [_c(k)], T)
    decs, sent = _poll(root, [_c(k)], T + 3600)
    assert [d.kind for d in decs] == ["hold"] and sent == []


# ---------------------------------------------------------------- CL-1226 --

def test_cl1226_plant_an_unread_source_holds_the_incident_open(tmp_path):
    root = str(tmp_path); k = "ibkr:GATEWAY_DOWN:2026-12-02T13:54:50Z"
    _poll(root, [_c(k)], T)
    why = lambda key: "ibkr session record stale" if key.startswith("ibkr:") else None
    decs, _ = _poll(root, [], T + 4 * 3600, unobserved=why)
    assert [d.kind for d in decs] == ["unobserved"]
    _poll(root, [], T + 5 * 3600, unobserved=why)                 # same day: recorded once
    assert _kinds(root, k) == ["sent", "unobserved"]
    st = ob.fold(ob.read(root))[k]
    assert st.resolved_at is None and st.open


def test_cl1226_twin_a_read_source_with_no_candidate_resolves(tmp_path):
    root = str(tmp_path); k = "ibkr:GATEWAY_DOWN:2026-12-02T13:54:50Z"
    _poll(root, [_c(k)], T)
    decs, _ = _poll(root, [], T + 4 * 3600, unobserved=lambda key: None)
    assert [d.kind for d in decs] == ["resolved"]


def test_cl1226_the_stale_ibkr_record_reads_unobserved_through_evaluate(tmp_path):
    root = str(tmp_path)
    p = tmp_path / "data" / "forward"; p.mkdir(parents=True)
    (p / "ibkr_session.jsonl").write_text(json.dumps(
        {"observed_at": "2026-12-02T15:54:50Z", "state": "GATEWAY_DOWN", "http_status": None}) + "\n",
        encoding="utf-8")
    c, d = rules.ibkr_session(root, now=T)
    assert c == [] and d                                          # stale: a diagnostic, no candidate
    reach = rules.Reach({"ibkr_session": d[0]})
    assert reach("ibkr:GATEWAY_DOWN:x") and reach("daemon:creation") is None


def test_cl1226_every_rule_evaluate_runs_owns_its_keys():
    """RULE_OWNS names every rule `evaluate` runs (its list feeds `evaluate_reach`), and each owned prefix is one a rule's own
    Candidate key expression begins with."""
    src = open(os.path.join(REPO, "adaptive_apex", "alerts", "rules.py"), encoding="utf-8").read()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "evaluate")
    names = {n.elts[0].value for n in ast.walk(fn) if isinstance(n, ast.Tuple) and len(n.elts) == 2
             and isinstance(n.elts[0], ast.Constant) and isinstance(n.elts[0].value, str)
             and isinstance(n.elts[1], (ast.Call, ast.Tuple))}
    assert names == set(rules.RULE_OWNS), names ^ set(rules.RULE_OWNS)
    reach = rules.Reach({})
    assert reach.owner("cost:REGISTER:X") == "cost_registration_needs"   # longest prefix wins
    assert reach.owner("cost:DRIFT:X:kraken") == "cost_drift"
    assert reach.owner("WO-2026-09-16-BT-G04") == "money_path_orders"


# ---------------------------------------------------------------- CL-1280 --

def _states(key="ibkr:X", tier=P1):
    return {key: ob.AlertState(key=key, tier=tier, sends=1, first_at=T, last_sent_at=T)}


def test_cl1280_plant_a_button_ack_carries_its_update_and_sender(tmp_path):
    u = {"update_id": 9001, "callback_query": {"id": "cbq-1", "data": "ack:ibkr:X", "from": {"id": 424242},
                                               "message": {"message_id": 77, "date": 1798000100,
                                                           "chat": {"id": 5}}}}
    r = tg.handle(u, root=str(tmp_path), now=T + 30, day="d", chat_id="5", daemon_alive=None,
                  states=_states(), heartbeat_age_s=None)
    row = r.outbox_rows[0]
    assert row["kind"] == "ack" and row["update_id"] == 9001 and row["act"] == "button"
    assert row["callback_id"] == "cbq-1" and row["alert_message_id"] == 77
    assert row["sender_ref"] and len(row["sender_ref"]) == 12 and row["received_at"] == T + 30
    assert "424242" not in json.dumps(row)                       # the sender id itself is never stored


def test_cl1280_twin_a_typed_mute_carries_its_message_date(tmp_path):
    u = {"update_id": 9002, "message": {"text": "/mute ibkr:X 24h", "date": 1798000200, "from": {"id": 1},
                                        "chat": {"id": 5}}}
    r = tg.handle(u, root=str(tmp_path), now=T + 40, day="d", chat_id="5", daemon_alive=None,
                  states=_states(), heartbeat_age_s=None)
    row = r.outbox_rows[0]
    assert row["kind"] == "mute" and row["act"] == "command" and row["message_date"] == 1798000200
    ob.append(str(tmp_path), row)                                 # still a valid outbox row


# ---------------------------------------------------------------- CL-1356 --

RAISE = "## Addendum 900 — a fold (2026-12-01)\n\nBody.\n\nRULINGS: none taken. ONE RAISED for Hussain: whether X.\n\n"
NEXT = "## Addendum 901 — another fold (2026-12-01)\n\nBody.\n\nRULINGS: none.\n\n"


def _ledger(tmp_path, body):
    (tmp_path / "MILESTONE_LEDGER.md").write_text("# ledger\n\n" + body, encoding="utf-8")


def _raise_poll(tmp_path, now):
    c, d = rules.ruling_raised(str(tmp_path), vault=str(tmp_path))
    assert d == []
    return _poll(str(tmp_path), c, now)


def test_cl1356_plant_a_newer_addendum_does_not_resolve_an_unanswered_raise(tmp_path):
    _ledger(tmp_path, RAISE)
    decs, sent = _raise_poll(tmp_path, T)
    assert [d.kind for d in decs] == ["send"]
    _ledger(tmp_path, RAISE + NEXT)                                # a peer lands 901; 900 is unanswered
    decs, _ = _raise_poll(tmp_path, T + 600)
    assert "resolved" not in [d.kind for d in decs]
    assert ob.fold(ob.read(str(tmp_path)))["addendum:900:rulings"].resolved_at is None


def test_cl1356_twin_an_answered_raise_is_resolved(tmp_path):
    _ledger(tmp_path, RAISE)
    _raise_poll(tmp_path, T)
    _ledger(tmp_path, RAISE + NEXT + "*Dated note 2026-12-02 (F25) — ADD-900 RULED: \"yes\", line 9.*\n\n")
    decs, _ = _raise_poll(tmp_path, T + 600)
    assert [(d.kind, d.key) for d in decs] == [("resolved", "addendum:900:rulings")]


def test_cl1356_a_raise_overtaken_before_a_poll_is_still_sent(tmp_path):
    _ledger(tmp_path, RAISE)
    _raise_poll(tmp_path, T)
    mid = "## Addendum 902 — a raise (2026-12-02)\n\nBody.\n\nRULINGS: ONE RAISED for Hussain: whether Y.\n\n"
    last = "## Addendum 903 — a fold (2026-12-02)\n\nBody.\n\nRULINGS: none.\n\n"
    _ledger(tmp_path, RAISE + mid + last)                          # 902 raised and overtaken between polls
    decs, sent = _raise_poll(tmp_path, T + 600)
    assert ("send", "addendum:902:rulings") in [(d.kind, d.key) for d in decs]


# ---------------------------------------------------------------- CL-1224 --

def test_cl1224_plant_every_standing_family_is_named_with_its_age():
    st = {}
    for i in range(60):
        k = f"clear_refused:CR-{i}"
        st[k] = ob.AlertState(key=k, tier=P1, sends=2, repeats=1, first_at=T - 30 * D + i, last_sent_at=T - 29 * D)
    st["ibkr:GATEWAY_DOWN:new"] = ob.AlertState(key="ibkr:GATEWAY_DOWN:new", tier=P1, sends=1,
                                                first_at=T - 2 * D, last_sent_at=T - 2 * D)
    lines = rules.standing_lines(st, now=T, unobserved=lambda k: "down" if k.startswith("ibkr:") else None)
    assert any(ln.startswith("family ibkr: 1 open (1 unacknowledged), oldest 2.0 d") for ln in lines)
    assert any(ln.startswith("family clear_refused: 60 open") for ln in lines)
    # the newest key does not fit beside 60 older ones; its family line still says its source is dark
    assert any(ln.startswith("family ibkr:") and ln.endswith("1 source not read") for ln in lines)
    text = content.render_standing(lines, data_day="2026-12-25")
    assert len(text) <= content.MAX_LEN and content.TRUNCATION_MARK.strip() not in text


def test_cl1224_twin_nothing_standing_writes_no_list():
    st = {"x:1": ob.AlertState(key="x:1", tier=P1, sends=1, first_at=T, last_sent_at=T, resolved_at=T + 1)}
    assert rules.standing_lines(st, now=T + D) == []


def test_cl1224_the_send_policy_is_unchanged_a_p1_still_repeats_once(tmp_path):
    root = str(tmp_path); k = "WO-2026-09-16-BT-G04"
    _poll(root, [_c(k)], T)
    decs, _ = _poll(root, [_c(k)], T + D + 60)
    assert [d.kind for d in decs] == ["repeat"]
    decs, _ = _poll(root, [_c(k)], T + 10 * D)
    assert [d.kind for d in decs] == ["hold"]
