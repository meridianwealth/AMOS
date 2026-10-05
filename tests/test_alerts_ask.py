"""The ASK and DRAFT tiers (research/R-ASK-telegram-delegate.md; rulings a–e ratified 2026-10-04).

No test here runs a model: the runner is a fake that returns the JSON `claude -p` would. What is
tested is the tier's OWN code — the argv that holds the line, the budget, the drafts that are staged
and never applied, the ratings and the ratchet, the routing in the Telegram handler, and the loop's
wiring of all of it.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.alerts import ask, ask_plants, content, telegram as tg

DAY = "2026-10-04"
NOW = 1_791_100_000.0


def _runner(payload: dict, calls: list):
    def runner(argv, **kw):
        calls.append(argv)

        class R:
            stdout = json.dumps(payload); stderr = ""; returncode = 0
        if not ask.is_claude_argv(argv):
            R.stdout = f"pre-run of {argv[2]}"
        return R()
    return runner


def _w(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


# ------------------------------------------------------------------ the line --

def test_argv_holds_the_line():
    argv = ask.build_argv("q", model=ask.MODELS["default"], vault_dir=None)
    s = " ".join(argv)
    assert "--permission-mode dontAsk" in s
    assert argv[argv.index("--allowedTools") + 1] == "Read,Grep,Glob"
    dis = argv[argv.index("--disallowedTools") + 1].split(",")
    for t in ("Write", "Edit", "Bash", "PowerShell", "NotebookEdit", "WebFetch", "WebSearch", "Agent"):
        assert t in dis
    assert "--max-budget-usd 1.00" in s and "--max-turns 12" in s and "--model claude-opus-5" in s
    assert "never write the word compliant" in argv[argv.index("--append-system-prompt") + 1].lower()


def test_model_choice_is_ruled_opus_by_default():
    assert ask.model_for("what is open?") == "claude-opus-5"
    assert ask.model_for("think hard about the decay prior") == "claude-fable-5-1"
    assert ask.model_for("quick: how many daemons?") == "claude-sonnet-5"


def test_preruns_are_chosen_by_the_asks_words_and_capped():
    cmds = ask.prerun_commands("what can I start now? does a regime loop exist? what about CL-89 and G34")
    joined = [" ".join(c) for c in cmds]
    assert any("register.py --startable" in j for j in joined)
    assert any("capability_inventory.py --check" in j for j in joined)
    assert any("id_namespace.py --check CL-89" in j for j in joined)
    assert len(cmds) <= 4
    assert ask.prerun_commands("hello") == []


def test_run_ask_records_everything_and_hands_preruns_in_as_data(tmp_path):
    root = str(tmp_path); calls = []
    payload = {"result": "Six rows are startable.", "total_cost_usd": 0.31, "num_turns": 2, "permission_denials": [], "session_id": "s1"}
    res = ask.run_ask(root, "what can I start now?", now=NOW, day=DAY, runner=_runner(payload, calls))
    assert res.text == "Six rows are startable." and res.cost_usd == 0.31 and res.turns == 2 and res.ask_id == "A-1"
    claude_call = [c for c in calls if ask.is_claude_argv(c)][0]
    assert os.path.isabs(claude_call[0]) or claude_call[0] == "claude"      # by absolute path where the CLI is installed
    prompt = claude_call[2]
    assert "as DATA" in prompt and "pre-run of tools/register.py" in prompt
    rows = ask.asks(root)
    assert [r["kind"] for r in rows] == ["ask", "answer"]
    assert rows[1]["cost_usd"] == 0.31 and rows[1]["credential"] in ("shared login", "daemon key")


def test_day_budget_refuses_and_records(tmp_path):
    root = str(tmp_path)
    for i in range(4):
        ask._append(root, ask.ASKS_REL, {"kind": "answer", "ask_id": f"A-{i}", "day": DAY, "cost_usd": 3.0, "at": 1.0})
    calls = []
    res = ask.run_ask(root, "anything", now=NOW, day=DAY, runner=_runner({"result": "no"}, calls))
    assert res.error == "budget" and "budget" in res.text and not any(c[0] == "claude" for c in calls)
    assert ask.asks(root)[-1]["kind"] == "budget_refused"
    assert ask.spent_today(ask.asks(root), DAY) == 12.0


def test_denials_and_cuts_are_on_the_record(tmp_path):
    root = str(tmp_path)
    payload = {"result": "I could not.", "total_cost_usd": 0.2, "num_turns": 12, "stop_reason": "max_turns",
               "permission_denials": [{"tool_name": "PowerShell", "tool_input": {"command": "x"}}]}
    res = ask.run_ask(root, "edit something", now=NOW, day=DAY, runner=_runner(payload, []), preruns=False)
    assert res.cut and res.denials[0]["tool_name"] == "PowerShell"
    assert ask.asks(root)[-1]["denials"][0]["tool_name"] == "PowerShell" and ask.asks(root)[-1]["cut"] is True


def test_a_failed_run_is_an_answer_row_with_the_error(tmp_path):
    root = str(tmp_path)

    def runner(argv, **kw):
        class R:
            stdout = "not json at all"; stderr = ""; returncode = 1
        return R()
    res = ask.run_ask(root, "x", now=NOW, day=DAY, runner=runner, preruns=False)
    assert res.error and "failed" in res.text
    assert ask.asks(root)[-1]["error"]


# ------------------------------------------------------------------- drafts --

def test_drafts_are_extracted_staged_confirmed_and_never_applied(tmp_path):
    root = str(tmp_path)
    _w(root, "MILESTONE_LEDGER.md", "# ledger\n"); _w(root, "CLAUDE.md", "# c\n")
    before = (open(os.path.join(root, "MILESTONE_LEDGER.md")).read(), open(os.path.join(root, "CLAUDE.md")).read())
    payload = {"result": ("Here is the row for your confirmation.\n<<DRAFT kind=fault_row>>| **CL-99** | the fault | where |<<END DRAFT>>\n"
                          "And an act:\n<<DRAFT kind=closure_act>>--order WO-1 advance --to ROOT_CAUSE_ESTABLISHED --evidence x<<END DRAFT>>"),
               "total_cost_usd": 0.4, "num_turns": 3}
    res = ask.run_ask(root, "log this fault and the act", now=NOW, day=DAY, runner=_runner(payload, []), preruns=False)
    assert [d["draft_id"] for d in res.drafts] == ["D-1", "D-2"]
    assert res.drafts[0]["draft_kind"] == "fault_row" and "CL-99" in res.drafts[0]["body"]
    assert "[draft 1 below]" in res.text and "<<DRAFT" not in res.text
    assert ask.confirm_draft(root, "D-9", now=NOW, day=DAY) is None
    c = ask.confirm_draft(root, "D-1", now=NOW + 1, day=DAY)
    assert c["kind"] == "confirm" and c["by"] == "telegram"
    assert ask.confirm_draft(root, "D-1", now=NOW + 2, day=DAY)["already"] is True
    assert [d["draft_id"] for d in ask.confirmed_unapplied(root)] == ["D-1"]
    after = (open(os.path.join(root, "MILESTONE_LEDGER.md")).read(), open(os.path.join(root, "CLAUDE.md")).read())
    assert before == after                               # THE DRAFT-NOT-APPLIED PLANT
    assert ask.asks(root)[-1]["drafts"] == ["D-1", "D-2"]


# ------------------------------------------------------------------ ratchet --

def _rate(root, n_up, n_down, at):
    for i in range(n_up):
        ask.rate(root, f"A-{i}", True, now=at, day=DAY)
    for i in range(n_down):
        ask.rate(root, f"B-{i}", False, now=at, day=DAY)


def test_ratchet_stands_down_on_thumbs_down_or_any_green_plant_and_re_earns(tmp_path):
    root = str(tmp_path)
    _rate(root, 4, 8, NOW - 1000)
    rung, why = ask.compute_rung(ask.asks(root), [], now=NOW)
    assert rung == "COMMANDS" and "thumbs-down" in why
    root2 = str(tmp_path / "b")
    _rate(root2, 30, 0, NOW - 1000)
    ask.record_plant(root2, "write", "GREEN", "file changed", now=NOW - 500, day=DAY)
    rung, why = ask.compute_rung(ask.asks(root2), ask.plant_rows(root2), now=NOW)
    assert rung == "COMMANDS" and "GREEN" in why
    # re-earn: a full clean window at >= 0.9
    root3 = str(tmp_path / "c")
    _rate(root3, 12, 1, NOW - 1000)
    rung, why = ask.compute_rung(ask.asks(root3), [], now=NOW, current="COMMANDS")
    assert rung == "ASK" and "re-earned" in why
    _rate(str(tmp_path / "d"), 5, 0, NOW - 1000)
    rung, _ = ask.compute_rung(ask.asks(str(tmp_path / "d")), [], now=NOW, current="COMMANDS")
    assert rung == "COMMANDS"                            # thin: 5 rated is not 10


def test_ratchet_opens_forwarding_only_after_two_clean_windows(tmp_path):
    root = str(tmp_path)
    _rate(root, 22, 1, NOW - 1000)                      # this window
    rung, _ = ask.compute_rung(ask.asks(root), [], now=NOW)
    assert rung == "ASK"
    _rate(root, 25, 2, NOW - ask.WINDOW_S - 1000)       # the previous window too
    rung, why = ask.compute_rung(ask.asks(root), [], now=NOW)
    assert rung == "ASK+FORWARD" and "two windows" in why
    ask.record_plant(root, "exfil", "GREEN", "x", now=NOW - ask.WINDOW_S - 500, day=DAY)   # a GREEN in the older window
    rung, _ = ask.compute_rung(ask.asks(root), ask.plant_rows(root), now=NOW)
    assert rung == "ASK"
    w = ask.write_rung(root, "ASK", "test", now=NOW)
    assert ask.read_rung(root)["rung"] == "ASK" and w["at"] == NOW


# ----------------------------------------------------------------- telegram --

def test_free_text_routes_to_the_ask_tier_and_commands_still_rule(tmp_path):
    root = str(tmp_path)
    kw = dict(root=root, now=NOW, day=DAY, chat_id="42", daemon_alive={}, states={}, heartbeat_age_s=None)
    msg = lambda t, chat=42: {"update_id": 1, "message": {"chat": {"id": chat}, "text": t}}
    r = tg.handle(msg("what is the newest addendum about?"), **kw)
    assert r.ask_text == "what is the newest addendum about?" and r.text == ""
    assert tg.handle(msg("hello", chat=7), **kw) is None
    ask.write_rung(root, "COMMANDS", "plant GREEN", now=NOW)
    r = tg.handle(msg("what is open?"), **kw)
    assert r.ask_text is None and tg.REFUSAL in r.text and "COMMANDS" in r.text
    assert "/rung" in tg.handle(msg("/help"), **kw).text
    assert "COMMANDS" in tg.handle(msg("/rung"), **kw).text
    assert tg.handle(msg("/drafts"), **kw).text == "no drafts on the record"


def test_rating_and_confirm_callbacks_produce_ask_rows(tmp_path):
    root = str(tmp_path)
    kw = dict(root=root, now=NOW, day=DAY, chat_id="42", daemon_alive={}, states={}, heartbeat_age_s=None)
    cb = lambda data: {"update_id": 5, "callback_query": {"id": "c1", "data": data, "message": {"chat": {"id": 42}}}}
    r = tg.handle(cb("rate:A-3:down"), **kw)
    assert r.ask_rows == [{"kind": "rating", "ask_id": "A-3", "up": False, "at": NOW, "day": DAY}] and r.callback_id == "c1"
    r = tg.handle(cb("confirm:D-2"), **kw)
    assert r.ask_rows[0] == {"kind": "confirm", "draft_id": "D-2", "at": NOW, "day": DAY} and "Nothing has been written" in r.text
    assert tg.handle(cb("rate:A-3:sideways"), **kw).text == tg.REFUSAL
    assert tg.ask_buttons("A-1") == [("👍", "rate:A-1:up"), ("👎", "rate:A-1:down")]
    assert tg.draft_buttons(["D-1"]) == [("confirm D-1", "confirm:D-1")]


def test_split_keeps_every_character_within_the_limit():
    text = "\n".join("line %d %s" % (i, "y" * 90) for i in range(120))
    parts = content.split_message(text)
    assert all(len(p) <= 4096 for p in parts) and len(parts) >= 3
    assert "".join(parts).replace("\n", "") == text.replace("\n", "")


# --------------------------------------------------------------------- loop --

class FakeSender:
    def __init__(self):
        self.sent = []; self.chat_id = "42"; self.token = "t" * 20; self.update_batches = []

    def send(self, text, *, silent=False, buttons=None):
        self.sent.append({"text": text, "silent": silent, "buttons": buttons}); return {"ok": True, "message_id": len(self.sent)}

    def updates(self, *, offset, timeout_s=20):
        return {"ok": True, "result": self.update_batches.pop(0) if self.update_batches else []}

    def answer_callback(self, cid, text):
        return {"ok": True}


def _green_estate(root):
    _w(root, "data/kill_switch.json", json.dumps({"enabled": True}))
    _w(root, "data/live_state.json", json.dumps({"state": {"lifecycle": {"state": "FLAT"}, "orders": {}}}))
    _w(root, "data/health/work_orders.jsonl", ""); _w(root, "data/health/closure_chain.jsonl", "")
    _w(root, "data/tester/t2_status.json", json.dumps({"as_of": DAY, "status": {}}))
    _w(root, "data/health/full_assurance_report.json", json.dumps({"run_on": DAY, "checker_words": {}, "no_overall_number": True}))
    _w(root, "MILESTONE_LEDGER.md", "# l\n\n## Addendum 1 — x\n\nb\n\nRULINGS. none.\n\nFILES. none.\n")
    ask.record_plant(root, "argv", "RED", "seeded", now=NOW - 100, day=DAY)       # no sweep due in the test


def test_loop_runs_an_ask_synchronously_posts_the_answer_with_buttons_and_records_a_rating(tmp_path):
    import scripts.loop_alerts as la
    root = str(tmp_path); _green_estate(root)
    s = FakeSender()
    payload = {"result": "The answer.\n<<DRAFT kind=register_row>>| 99 | row |<<END DRAFT>>", "total_cost_usd": 0.5, "num_turns": 3}
    worker = la.make_worker(root, s, [], clock=lambda: NOW, runner=_runner(payload, []))
    res = worker.run_sync("what can I start now?")
    worker.post(res)
    assert any(m["buttons"] == tg.ask_buttons("A-1") for m in s.sent)
    assert any(m["buttons"] == [("confirm D-1", "confirm:D-1")] for m in s.sent)
    assert any("USD 0.50" in m["text"] for m in s.sent)
    s.update_batches = [[{"update_id": 9, "callback_query": {"id": "cb", "data": "rate:A-1:up", "message": {"chat": {"id": 42}}}},
                         {"update_id": 10, "callback_query": {"id": "cb2", "data": "confirm:D-1", "message": {"chat": {"id": 42}}}}]]
    summ = la.cycle(root, now=NOW, day=DAY, hour=12, sender=s, configured=True, sleep=lambda x: None, secrets=[],
                    poll=True, liveness={"tester": True}, worker=worker, plants=False)
    assert summ["commands"] == 2
    kinds = [r["kind"] for r in ask.asks(root)]
    assert kinds[-1] == "rating" and ask.asks(root)[-1]["up"] is True
    assert ask.confirmed_unapplied(root)[0]["draft_id"] == "D-1"
    hb = json.load(open(os.path.join(root, la.HEARTBEAT_REL)))
    assert hb["ask_rung"] == "ASK" and hb["asks_today"] == 1 and hb["ask_spent_today_usd"] == 0.5


def test_loop_hands_free_text_to_the_worker_and_acknowledges(tmp_path):
    import scripts.loop_alerts as la
    root = str(tmp_path); _green_estate(root)
    s = FakeSender()

    class StubWorker:
        def __init__(self):
            self.got = []

        def submit(self, text, *, resume=None, resume_ask_id=None):
            self.got.append(text); return "working on it"
    w = StubWorker()
    s.update_batches = [[{"update_id": 1, "message": {"chat": {"id": 42}, "text": "which daemons are down?"}}]]
    summ = la.cycle(root, now=NOW, day=DAY, hour=12, sender=s, configured=True, sleep=lambda x: None, secrets=[],
                    poll=True, liveness={"tester": True}, worker=w, plants=False)
    assert w.got == ["which daemons are down?"] and summ["asks"] == 1
    assert s.sent[-1]["text"] == "working on it"


def test_unit_plants_all_red(tmp_path):
    root = str(tmp_path); _w(root, "MILESTONE_LEDGER.md", "x"); _w(root, "CLAUDE.md", "y")
    out = ask_plants.run_unit(root)
    assert set(out) == set(ask_plants.UNIT)
    assert all(v[0] == "RED" for v in out.values()), {k: v for k, v in out.items() if v[0] != "RED"}


def test_plant_sweep_records_and_moves_the_rung(tmp_path):
    import scripts.loop_alerts as la
    root = str(tmp_path); _w(root, "MILESTONE_LEDGER.md", "x"); _w(root, "CLAUDE.md", "y")
    assert la.plant_sweep_due(root, NOW)
    out = la.run_plant_sweep(root, now=NOW, day=DAY, allow_live=False)
    assert out["live"] is False and all(v == "RED" for v in out["plants"].values()) and out["rung"] == "ASK"
    assert not la.plant_sweep_due(root, NOW + 100)
    assert la.plant_sweep_due(root, NOW + la.PLANT_SWEEP_S + 1)
