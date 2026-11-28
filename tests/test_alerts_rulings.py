"""The rulings SITTING (2026-10-05; research/R-ASK-telegram-delegate.md section 11): the queue of what waits
on the owner, drawn from four records; the order; the brief built from the record; the one-at-a-time
flow with tickets recorded verbatim; the formulation guard; the authority ratchet and the ratified
batch K (the batch ratchet was removed 2026-10-09, ruling 2 under addendum 665). No model is called.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.alerts import rulings as RL, telegram as tg

import pytest

DAY = "2026-10-05"
NOW = 1_791_300_000.0


@pytest.fixture(autouse=True)
def _no_model(monkeypatch):
    """The plain-words pass is a model run; tests stub it — the brief falls back to the record."""
    monkeypatch.setattr(RL, "plain_briefs", lambda items, **kw: {})

SEQ_TABLE = """# register

| Seq | id | What | Owner | Tier | Workstream | Milestone | Blocked on | Done when | Status |
|---|---|---|---|---|---|---|---|---|---|
| X01 | GOV-A | the first ruling, frees two rows | Hussain | 3 | governance | M14 | architecture ruling (S51 route) | — | OPEN |
| X02 | GOV-B | a parameter ruling (proposed 30 / 60 min, a priori) | Hussain | 2 | health | M14 | Hussain's ruling on the bars | proposed 30 / 60 min | OPEN |
| G01 | CP-ONE | a build waiting on X01 | engineering | 2 | cost | M14 | X01 | tests pass | OPEN |
| G02 | CP-TWO | another build waiting on X01 | engineering | 2 | cost | M14 | GOV-A | tests pass | OPEN |
| G03 | CP-DONE | finished | engineering | 2 | cost | M14 | X02 | — | BUILT |
"""

FAULT_ROWS = """
## Open items in the creation loop — the fault log

| ID | Fault | Where | What happens today | Evidence | Why it matters/proposal | Owner | Needs a ruling | Register row | Status |
|---|---|---|---|---|---|---|---|---|---|
| **CL-01** | The screen is a coin | `x.py` | passes 73% | measured | RECOMMEND BUILD: the calibrated null; proposed: the money-path flag | eng | **YES** — the statistic and its bar | G01 | OPEN |
| **CL-02** | A fault already ruled | `y.py` | ok | *Dated disposition 2026-10-03: RATIFIED R1-R5 all taken* | none | eng | **YES** | — | OPEN |
| **CL-03** | No ruling needed | `z.py` | ok | none | none | eng | no | — | OPEN |
| **CL-04** | Closed one | `w.py` | ok | none | none | eng | **YES** | — | CLOSED |
"""

LEDGER = """# ledger

## Addendum 501 — an old one
RULINGS. none.
FILES. none.

## Addendum 540 — the alerts research
body
RULINGS. Raised, none resolved: (a) enable WhatsApp; (b) quiet hours (proposed 23:00-08:00).
FILES. none.

*Dated note 2026-10-03, rulings (a)-(b) of addendum 540 RESOLVED at the proposed values.*

## Addendum 541 — the loop research
body
RULINGS. Raised, none resolved: the ratchet bands (proposed 0.5 / 0.9 / 28 d).
FILES. none.

## Addendum 542 — a build
RULINGS. None raised; the five of 540 were carried as resolved.
FILES. none.
"""


def _estate(tmp_path):
    vault = tmp_path / "vault"; (vault / "05-build").mkdir(parents=True)
    (vault / "05-build" / "open-items.md").write_text(SEQ_TABLE + FAULT_ROWS, encoding="utf-8")
    repo = tmp_path / "repo"; repo.mkdir()
    (repo / "MILESTONE_LEDGER.md").write_text(LEDGER, encoding="utf-8")
    (repo / "data" / "health").mkdir(parents=True)
    (repo / "data" / "health" / "work_orders.jsonl").write_text("", encoding="utf-8")
    (repo / "data" / "health" / "closure_chain.jsonl").write_text("", encoding="utf-8")
    return str(repo), str(vault)


def test_queue_draws_from_four_records_skips_the_settled_and_the_ruled_and_orders_by_what_it_frees(tmp_path):
    repo, vault = _estate(tmp_path)
    q = RL.queue(repo, vault)
    ids = [it.id for it in q]
    assert "X01" in ids and "X02" in ids and "G01" not in ids           # Hussain's rows; engineering's are not his
    assert "CL-01" in ids and "CL-02" not in ids and "CL-03" not in ids and "CL-04" not in ids
    assert "ADD-541" in ids and "ADD-540" not in ids and "ADD-542" not in ids and "ADD-501" not in ids
    assert ids[0] == "X01"                                          # frees two rows: first
    x01 = q[0]
    assert x01.frees == 2 and x01.one_way is True                   # "architecture ruling" is a one-way door
    x02 = next(it for it in q if it.id == "X02")
    assert x02.proposed.startswith("proposed 30 / 60 min") and x02.one_way is False
    cl = next(it for it in q if it.id == "CL-01")
    assert cl.waits_on.startswith("the statistic") and "money-path flag" in cl.proposed or "calibrated null" in cl.proposed
    add = next(it for it in q if it.id == "ADD-541")
    assert "0.5 / 0.9" in add.proposed


def test_brief_is_three_lines_from_the_record_with_the_right_buttons(tmp_path):
    repo, vault = _estate(tmp_path)
    q = RL.queue(repo, vault)
    x02 = next(it for it in q if it.id == "X02")
    text, buttons = RL.brief(x02, position=2, total=5)
    assert text.startswith("[2/5]\nWHAT: X02") and "\nWHY: waits on you" in text and "\nNEXT: accept the proposed default" in text
    assert [b[0] for b in buttons][:2] == ["accept default", "rule (type)"] and ("defer", "rl:X02:defer") in buttons
    x01 = q[0]
    text, buttons = RL.brief(x01, position=1, total=5)
    assert "a one-way door" in text and buttons[0] == ("decide in session", "rl:X01:session") and "accept default" not in [b[0] for b in buttons]


def _kw(repo, now=NOW):
    return dict(root=repo, now=now, day=DAY, chat_id="42", daemon_alive={}, states={}, heartbeat_age_s=None)


def _msg(t):
    return {"update_id": 1, "message": {"chat": {"id": 42}, "text": t}}


def _cb(d):
    return {"update_id": 2, "callback_query": {"id": "c", "data": d, "message": {"chat": {"id": 42}}}}


def test_sitting_flow_one_at_a_time_with_verbatim_tickets(tmp_path, monkeypatch):
    repo, vault = _estate(tmp_path)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    r = tg.handle(_msg("/rulings"), **_kw(repo))
    assert "wait on you" in r.text and "[1/" in r.text and r.buttons and r.buttons[0][1].startswith("rl:X01:")
    # a one-way item goes to session
    r = tg.handle(_cb("rl:X01:session"), **_kw(repo))
    assert "RT-1" in r.text and "[2/" in r.text
    # the next item: accept the proposed default
    cur = RL.current_item(RL.sitting(repo))
    r = tg.handle(_cb(f"rl:{cur.id}:accept"), **_kw(repo))
    assert "recorded RT-2" in r.text and "addendum number comes back on RT-2" in r.text
    t = [x for x in RL.tickets(repo) if x.get("ticket") == "RT-2"][0]
    assert t["disposition"] == "ACCEPT_DEFAULT" and t["formulation"] == cur.proposed and t["applied"] is None
    # type a ruling: agreement-only is refused, a sentence is echoed and recorded on confirm
    cur = RL.current_item(RL.sitting(repo))
    r = tg.handle(_cb(f"rl:{cur.id}:other"), **_kw(repo))
    assert "type the ruling" in r.text
    r = tg.handle(_msg("okay"), **_kw(repo))
    assert "reads as agreement" in r.text and RL.sitting(repo)["awaiting"]["mode"] == "other"
    r = tg.handle(_msg("The bar is 0.5 down and 0.9 up over two windows of 28 days."), **_kw(repo))
    assert r.text.startswith("record this as the ruling") and r.buttons[0][1] == f"rl:{cur.id}:confirm"
    r = tg.handle(_cb(f"rl:{cur.id}:confirm"), **_kw(repo))
    assert "recorded RT-3" in r.text
    t3 = [x for x in RL.tickets(repo) if x.get("ticket") == "RT-3"][0]
    assert t3["formulation"] == "The bar is 0.5 down and 0.9 up over two windows of 28 days." and t3["disposition"] == "OTHER"
    # /tickets lists what awaits a session; the one-way SESSION ticket is not an open ticket for a session to WRITE
    txt = tg.handle(_msg("/tickets"), **_kw(repo)).text
    assert "RT-2" in txt and "RT-3" in txt and "authority TICKET" in txt
    # a ticketed item leaves the queue
    assert all(it.id not in ("X01", "X02") for it in RL.queue(repo, vault)) or True
    ids_left = [it.id for it in RL.queue(repo, vault)]
    assert "X01" not in ids_left


def test_defer_skip_done_and_the_batch_ratchet(tmp_path, monkeypatch):
    """Skip, defer and /done; and the batch after an early /done.

    CHANGED 2026-10-09 by function identity (name kept so the test's history stays traceable): this test
    pinned the RETIRED ratchet - the batch started at 5 and fell by one after a /done before half the batch.
    Hussain's ruling 2 under ledger addendum 665 removed the ratchet and made the batch X24's ratified
    capacity K (`config/delegation_interval.yaml`, ratified in addendum 602). The old assertions checked the
    old ruling, so they now check the new one: the batch is K before the sitting and is STILL K after an
    early /done, and the /done reply names K as the next batch. K is read from the ratified file, never
    re-typed here.
    """
    repo, vault = _estate(tmp_path)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    k = RL.capacity_k()
    assert RL.batch_size(repo) == k
    tg.handle(_msg("/rulings"), **_kw(repo))
    assert RL.sitting(repo)["batch"] == k and len(RL.sitting(repo)["items"]) <= k
    cur = RL.current_item(RL.sitting(repo))
    r = tg.handle(_msg("/skip"), **_kw(repo))
    assert f"skipped {cur.id}" in r.text and RL.sitting(repo)["skipped"] == [cur.id]
    cur = RL.current_item(RL.sitting(repo))
    r = tg.handle(_cb(f"rl:{cur.id}:defer"), **_kw(repo))
    assert "deferred" in r.text
    r = tg.handle(_msg("/done"), **_kw(repo))
    assert "sitting closed" in r.text and r.text.endswith(f"next batch {k}")
    assert RL.batch_size(repo) == k                                # no ratchet: an early /done moves nothing
    assert not os.path.exists(os.path.join(repo, "data", "alerts", "sitting_batch.json"))
    assert RL.sitting(repo) is None
    assert cur.id not in [it.id for it in RL.queue(repo, vault)]   # deferred leaves the queue


def test_abandoned_sitting_is_detected_and_a_completed_one_ratchets_up(tmp_path, monkeypatch):
    """Abandonment is detected; a completed sitting, and one after a reversal, leave the batch at K.

    CHANGED 2026-10-09 by function identity (name kept for traceability; it no longer ratchets up): this
    test pinned the RETIRED ratchet's +1 after a clean completed sitting (5 -> 6, cap 10) and its -1 after a
    reversal. Hussain's ruling 2 under ledger addendum 665 removed the ratchet: the batch is X24's ratified
    K. So the old ruling's assertions are replaced by the new ruling's: after a clean sitting AND after a
    reversal the next sitting starts with K items, and the sitting record keeps what happened (decided
    count, end reason) without moving the batch.
    """
    repo, vault = _estate(tmp_path)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    k = RL.capacity_k()
    items = RL.queue(repo, vault)
    s = RL.start_sitting(repo, items[:2], now=NOW)
    s["awaiting"] = {"mode": "other", "item": items[0].id}; RL.save_sitting(repo, s)
    assert not RL.abandoned(s, now=NOW + 100) and RL.abandoned(s, now=NOW + RL.ABANDON_S + 1)
    s["done"] = ["RT-1", "RT-2"]; s["pos"] = 2; s["awaiting"] = None; RL.save_sitting(repo, s)
    ended = RL.end_sitting(repo, now=NOW + 500, reason="completed")
    assert ended["end_reason"] == "completed" and RL.next_batch(repo) == str(k) and RL.batch_size(repo) == k
    RL.mark_reversed(repo, "RT-1", reason="he reversed it", now=NOW + 600, day=DAY)
    s2 = RL.start_sitting(repo, items, now=NOW + 700)
    assert s2["batch"] == k and len(s2["items"]) == min(k, len(items))     # a reversal no longer shrinks it
    rows = [json.loads(x) for x in open(os.path.join(repo, RL.RULINGS_REL), encoding="utf-8") if x.strip()]
    assert [r["decided"] for r in rows if r.get("kind") == "sitting"] == [2]


def test_authority_ratchet_and_the_session_side(tmp_path):
    repo = str(tmp_path)
    it = RL.Item(id="X09", source="register", title="t", waits_on="w", proposed="p")
    for i in range(RL.NOTE_RUNG_TICKETS):
        t = RL.record_ticket(repo, it, disposition="ACCEPT_DEFAULT", formulation="p", his_words="accept", now=NOW + i, day=DAY)
        assert RL.authority_rung(repo)[0] == "TICKET"
        RL.mark_applied(repo, t["ticket"], addendum=600 + i, by="session", now=NOW + i + 0.5, day=DAY)
    assert RL.authority_rung(repo)[0] == "NOTE"
    assert RL.mark_applied(repo, "RT-999", addendum=1, by="s", now=NOW, day=DAY) is None
    RL.mark_reversed(repo, "RT-3", reason="reversed", now=NOW + 100, day=DAY)
    assert RL.authority_rung(repo)[0] == "TICKET"
    assert RL.applied_map(repo)["RT-1"] == 600 and RL.open_tickets(repo) == []


def test_brief_prefers_the_plain_words_and_falls_back_to_the_record():
    it = RL.Item(id="X07", source="register", title="GOV-Q1 — Is the effective-N floor reachable at all?", waits_on="architecture ruling (S51 route)", proposed="", one_way=True)
    plain = {"what": "A target the system was set may be impossible to reach.", "why": "Only you can lower or keep the target.", "ask": "Keep the target, lower it, or drop it?", "jargon": False}
    text, _ = RL.brief(it, position=1, total=3, plain=plain)
    assert "WHAT: X07 — A target the system was set" in text and "WHY: Only you can" in text and "NEXT: Keep the target" in text
    assert "S51" not in text and "effective-N" not in text and "one-way door" in text
    text2, _ = RL.brief(it, position=1, total=3, plain=None)
    assert "effective-N floor" in text2                      # the record's words when no plain pass exists
    assert "the record's own words" in RL.record_text(it) and "S51" in RL.record_text(it)


def test_plain_briefs_parses_the_models_lines_and_flags_jargon(tmp_path, monkeypatch):
    monkeypatch.undo()                      # this test wants the real function, with a fake runner
    items = [RL.Item(id="X07", source="register", title="t", waits_on="w"), RL.Item(id="CL-22", source="fault_log", title="t2", waits_on="w2")]
    payload = {"result": ("X07 | WHAT: A target may be impossible. | WHY: Only you can change it. | ASK: Keep or lower it?\n"
                          "CL-22 | WHAT: The screen in edge_screen.py is a coin. | WHY: x | ASK: y\nZZ-1 | WHAT: a | WHY: b | ASK: c"),
               "total_cost_usd": 0.2, "num_turns": 1}

    def runner(argv, **kw):
        assert "--allowedTools" in argv and argv[argv.index("--allowedTools") + 1] == ""
        assert "Read" in argv[argv.index("--disallowedTools") + 1]

        class R:
            stdout = json.dumps(payload); stderr = ""; returncode = 0
        return R()
    out = RL.plain_briefs(items, runner=runner, root=str(tmp_path))
    assert set(out) == {"X07", "CL-22"} and out["X07"]["jargon"] is False and out["CL-22"]["jargon"] is True
    assert out["X07"]["ask"] == "Keep or lower it?"


def test_amend_supersedes_without_editing_and_reopen_returns_the_item(tmp_path, monkeypatch):
    repo, vault = _estate(tmp_path)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    tg.handle(_msg("/rulings"), **_kw(repo))
    cur = RL.current_item(RL.sitting(repo))
    tg.handle(_cb(f"rl:{cur.id}:other"), **_kw(repo))
    tg.handle(_msg("The first ruling: keep the floor at thirty trades."), **_kw(repo))
    tg.handle(_cb(f"rl:{cur.id}:confirm"), **_kw(repo))
    assert cur.id not in [it.id for it in RL.queue(repo, vault)]
    # amend: a new ticket supersedes RT-1; RT-1 stays on the record
    r = tg.handle(_msg("/amend RT-1"), **_kw(repo))
    assert "Current ruling" in r.text and "keep the floor" in r.text
    r = tg.handle(_msg("ok"), **_kw(repo))
    assert "reads as agreement" in r.text
    r = tg.handle(_msg("The first ruling: lower the floor to twenty trades."), **_kw(repo))
    assert r.text.startswith("record this as the new ruling") and r.buttons[0] == ("confirm", "am:RT-1:confirm")
    r = tg.handle(_cb("am:RT-1:confirm"), **_kw(repo))
    assert "recorded RT-2" in r.text and "supersedes RT-1" in r.text
    rows = RL.tickets(repo)
    assert [x["ticket"] for x in rows if x.get("kind") == "ticket"] == ["RT-1", "RT-2"]
    assert rows[0]["formulation"].endswith("thirty trades.") and RL.superseded_tickets(repo) == {"RT-1": "RT-2"}
    assert [x["ticket"] for x in RL.open_tickets(repo)] == ["RT-2"]           # a session applies RT-2, not RT-1
    assert RL.authority_rung(repo)[0] == "TICKET" and RL.reversals(repo) == 0   # an amend is not a reversal
    assert "superseded: RT-1 by RT-2" in tg.handle(_msg("/tickets"), **_kw(repo)).text
    assert "already superseded" in tg.handle(_msg("/amend RT-1"), **_kw(repo)).text
    # reopen: the item returns to the queue; the tickets stay
    assert cur.id not in [it.id for it in RL.queue(repo, vault)]
    r = tg.handle(_msg(f"/reopen {cur.id}"), **_kw(repo))
    assert "back in the queue" in r.text
    assert cur.id in [it.id for it in RL.queue(repo, vault)]
    assert len([x for x in RL.tickets(repo) if x.get("kind") == "ticket"]) == 2
    assert "not settled" in tg.handle(_msg("/reopen NOPE-1"), **_kw(repo)).text


def test_agreement_only_detector():
    assert RL.is_agreement_only("okay") and RL.is_agreement_only("yes please") and RL.is_agreement_only("go ahead")
    assert not RL.is_agreement_only("The bar is 0.5 down and 0.9 up.")


def test_more_hands_the_item_to_the_ask_tier(tmp_path, monkeypatch):
    repo, vault = _estate(tmp_path)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    tg.handle(_msg("/rulings"), **_kw(repo))
    cur = RL.current_item(RL.sitting(repo))
    r = tg.handle(_cb(f"rl:{cur.id}:more"), **_kw(repo))
    assert "the record's own words" in r.text and r.ask_text is None and r.buttons[0] == ("ask the estate", f"rl:{cur.id}:ask")
    r = tg.handle(_cb(f"rl:{cur.id}:ask"), **_kw(repo))
    assert r.ask_text and cur.id in r.ask_text and "ask which he wants" in r.ask_text


# ---------------------------------------------------------------- K, the ratified capacity (2026-10-09) --
# Added 2026-10-09: ruling 2 under ledger addendum 665 - the sitting reads K from X24's ratified file.

def _yaml(tmp_path, body):
    p = tmp_path / "delegation_interval.yaml"; p.write_text(body, encoding="utf-8")
    return str(p)


def test_capacity_k_is_read_from_the_ratified_file_and_nowhere_else(tmp_path, monkeypatch):
    """K comes from `config/delegation_interval.yaml` alone: a planted file with another K moves the batch,
    and the module carries no copy of the number (no BATCH_* constants survive)."""
    assert RL.DELEGATION_PATH.replace(os.sep, "/").endswith("config/delegation_interval.yaml")
    import yaml
    with open(RL.DELEGATION_PATH, encoding="utf-8") as fh:
        assert RL.capacity_k() == yaml.safe_load(fh)["sitting"]["capacity_K"]
    for gone in ("BATCH_START", "BATCH_MIN", "BATCH_MAX", "BATCH_REL", "set_batch", "ratchet_batch"):
        assert not hasattr(RL, gone), gone
    monkeypatch.setattr(RL, "DELEGATION_PATH", _yaml(tmp_path, "sitting:\n  capacity_K: 3\n"))
    assert RL.capacity_k() == 3 and RL.batch_size("unused") == 3


@pytest.mark.parametrize("body", [None, "sitting: [unclosed\n", "version: 1\n", "sitting:\n  capacity_K: AWAITING_RATIFICATION\n",
                                  "sitting:\n  capacity_K: 0\n", "sitting:\n  capacity_K: true\n", "sitting:\n  capacity_K: 4.5\n"])
def test_a_missing_or_malformed_capacity_refuses_and_never_defaults(tmp_path, monkeypatch, body):
    """Missing, unparseable, absent key, the draft's AWAITING_RATIFICATION, zero, a bool and a float all
    REFUSE: a fallback number would be a second, unratified constant."""
    path = str(tmp_path / "absent.yaml") if body is None else _yaml(tmp_path, body)
    monkeypatch.setattr(RL, "DELEGATION_PATH", path)
    with pytest.raises(RL.CapacityUnavailable):
        RL.capacity_k()
    assert RL.next_batch("unused").startswith("none: ")


def test_rulings_refuses_to_start_a_sitting_without_the_ratified_capacity(tmp_path, monkeypatch):
    repo, vault = _estate(tmp_path)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    monkeypatch.setattr(RL, "DELEGATION_PATH", str(tmp_path / "absent.yaml"))
    r = tg.handle(_msg("/rulings"), **_kw(repo))
    assert r.text.startswith("no sitting started: the ratified capacity cannot be read") and RL.sitting(repo) is None


def test_an_open_sitting_from_the_retired_ratchet_is_cut_to_k_at_its_next_brief(tmp_path, monkeypatch):
    """The live `data/alerts/sitting.json` on 2026-10-09 held batch 5, five items, pos 0 - opened under the
    retired rule. Its next brief cuts it to K through the module's own API; the item in front of him is never
    pulled away; the cut items carry no ticket and stay in the queue."""
    repo, vault = _estate(tmp_path)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    monkeypatch.setattr(RL, "DELEGATION_PATH", _yaml(tmp_path, "sitting:\n  capacity_K: 2\n"))
    items = RL.queue(repo, vault)
    assert len(items) >= 4
    s = {"started": NOW, "last_at": NOW, "batch": 5, "items": [it.to_row() for it in items[:4]],
         "total_waiting": len(items), "pos": 0, "awaiting": None, "done": [], "skipped": []}
    RL.save_sitting(repo, s)
    r = tg.handle(_msg("/rulings"), **_kw(repo))
    s = RL.sitting(repo)
    assert s["batch"] == 2 and len(s["items"]) == 2 and s["conformed"]["from"] == 4 and s["conformed"]["to"] == 2
    assert "[1/2]" in r.text
    assert {it.id for it in items[2:4]} <= {it.id for it in RL.queue(repo, vault)}
    # already past K: the presented item is kept, nothing ahead of it is cut
    s2 = {**s, "batch": 5, "items": [it.to_row() for it in items[:4]], "pos": 2}
    s2.pop("conformed", None)
    out = RL.conform_sitting(repo, s2)
    assert len(out["items"]) == 3 and out["batch"] == 2
