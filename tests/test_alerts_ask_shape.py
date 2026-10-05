"""The reply SHAPE and the one-question thread (2026-10-05; research/R-ASK-telegram-delegate.md section 9).

Structural, not trusted: whatever the model writes, the owner receives at most three lines and 420
characters above the line, the rest behind "more"; one closed question with tappable options when the
model asks instead of answering; an answer to that question continues the same session.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.alerts import ask, telegram as tg

DAY = "2026-10-05"
NOW = 1_791_200_000.0


def _runner(payload, calls=None):
    calls = calls if calls is not None else []

    def runner(argv, **kw):
        calls.append(argv)

        class R:
            stdout = json.dumps(payload); stderr = ""; returncode = 0
        if not ask.is_claude_argv(argv):
            R.stdout = "pre"
        return R()
    runner.calls = calls
    return runner


def test_parse_reply_splits_short_and_more_and_flags_jargon():
    text = ("WHAT: the paper book made six trades in twenty-two days.\nWHY: the entry rule fires rarely on daily bars.\n"
            "NEXT: ask whether the floor of thirty trades is the right bar.\n<<MORE>>\nEvidence: data/forward/telemetry.jsonl rows 1-109.")
    s = ask.parse_reply(text)
    assert s["short"].count("\n") == 2 and s["more"].startswith("Evidence") and s["question"] is None
    assert s["jargon"] is False and s["lines"] == 3
    s2 = ask.parse_reply("WHAT: see `adaptive_apex/alerts/ask.py`.\nWHY: x\nNEXT: y")
    assert s2["jargon"] is True


def test_parse_reply_cuts_an_overlong_short_part_into_more():
    long = "\n".join(f"line {i}: " + "word " * 20 for i in range(8))
    s = ask.parse_reply(long)
    assert s["short"].count("\n") <= 2 and len(s["short"]) <= ask.SHORT_MAX_CHARS
    assert s["more"].startswith("[cut from the short reply]") and "line 7" in s["more"]
    one = "x" * 900
    s = ask.parse_reply(one)
    assert len(s["short"]) <= ask.SHORT_MAX_CHARS and s["more"]


def test_parse_reply_reads_one_question_with_options():
    text = "<<ASK>>\nWhich loop looks slow to you?\n- the creation loop\n- the tester\n- the fabric\n<<END ASK>>\n<<MORE>>\nEach loop has its own ledger."
    s = ask.parse_reply(text)
    assert s["question"] == {"text": "Which loop looks slow to you?", "options": ["the creation loop", "the tester", "the fabric"]}
    assert s["short"] == "Which loop looks slow to you?" and s["more"].startswith("Each loop")


def test_run_ask_records_the_shape_sets_the_pending_question_and_resumes_the_thread(tmp_path):
    root = str(tmp_path)
    q = {"result": "<<ASK>>\nWhich loop?\n- creation\n- tester\n<<END ASK>>\n<<MORE>>\nmeaning", "total_cost_usd": 0.3, "num_turns": 2, "session_id": "sess-1"}
    r1 = ask.run_ask(root, "the loop looks slow", now=NOW, day=DAY, runner=_runner(q), preruns=False)
    assert r1.question["options"] == ["creation", "tester"] and r1.text == "Which loop?" and r1.session_id == "sess-1"
    p = ask.pending(root, now=NOW + 60)
    assert p["ask_id"] == "A-1" and p["session_id"] == "sess-1" and p["options"] == ["creation", "tester"]
    assert ask.pending(root, now=NOW + ask.PENDING_TTL_S + 1) is None       # a question expires
    a = {"result": "WHAT: the tester waits on the thirty-trade floor.\nWHY: six trades in twenty-two days.\nNEXT: nothing is broken; the floor is the bar.\n<<MORE>>\nrows", "total_cost_usd": 0.2, "num_turns": 1, "session_id": "sess-1"}
    rn = _runner(a)
    r2 = ask.run_ask(root, "tester", now=NOW + 120, day=DAY, runner=rn, resume="sess-1", resume_ask_id="A-1", preruns=False)
    argv = [c for c in rn.calls if ask.is_claude_argv(c)][0]
    assert "--resume" in argv and argv[argv.index("--resume") + 1] == "sess-1"
    assert r2.ask_id == "A-1" and r2.resumed and r2.question is None and r2.more == "rows"
    assert ask.pending(root, now=NOW + 130) is None                           # answered: the thread closes
    rows = ask.asks(root)
    assert [r["kind"] for r in rows] == ["ask", "answer", "ask", "answer"] and rows[-1]["short_lines"] == 3
    assert ask.more_for(root, "A-1") == "rows" and ask.session_for(root, "A-1") == "sess-1"


def test_a_resumed_run_is_charged_its_increment_not_the_sessions_total(tmp_path):
    root = str(tmp_path)
    q = {"result": "<<ASK>>\nWhich?\n- a\n- b\n<<END ASK>>", "total_cost_usd": 0.66, "num_turns": 2, "session_id": "s9"}
    ask.run_ask(root, "slow", now=NOW, day=DAY, runner=_runner(q), preruns=False)
    a = {"result": "WHAT: x\nWHY: y\nNEXT: z", "total_cost_usd": 1.50, "num_turns": 3, "session_id": "s9"}
    r = ask.run_ask(root, "a", now=NOW + 60, day=DAY, runner=_runner(a), resume="s9", resume_ask_id="A-1", preruns=False)
    assert abs(r.cost_usd - 0.84) < 1e-9
    assert abs(ask.spent_today(ask.asks(root), DAY) - 1.50) < 1e-9


def test_prompt_puts_the_question_first_and_last_around_the_data():
    p = ask.build_prompt_ordered("what is open?", "DATA ROWS")
    assert p.startswith("what is open?") and p.rstrip().endswith("what is open?") and "DATA ROWS" in p


def test_telegram_routes_an_answer_to_the_pending_question_and_new_starts_fresh(tmp_path):
    root = str(tmp_path)
    ask.set_pending(root, ask_id="A-4", session_id="s4", options=["a", "b"], now=NOW)
    kw = dict(root=root, now=NOW + 10, day=DAY, chat_id="42", daemon_alive={}, states={}, heartbeat_age_s=None)
    msg = lambda t: {"update_id": 1, "message": {"chat": {"id": 42}, "text": t}}
    r = tg.handle(msg("the tester"), **kw)
    assert r.ask_text == "the tester" and r.ask_resume == "s4" and r.ask_resume_id == "A-4"
    r = tg.handle(msg("new: what is the newest addendum?"), **kw)
    assert r.ask_text == "what is the newest addendum?" and r.ask_resume is None
    cb = lambda data: {"update_id": 2, "callback_query": {"id": "c", "data": data, "message": {"chat": {"id": 42}}}}
    r = tg.handle(cb("opt:A-4:1"), **kw)
    assert r.ask_text == "b" and r.ask_resume == "s4"
    r = tg.handle(cb("opt:A-9:0"), **kw)
    assert "no longer open" in r.text
    assert tg.option_buttons("A-4", ["x" * 50, "y"]) == [("x" * 32, "opt:A-4:0"), ("y", "opt:A-4:1")]
    assert tg.ask_buttons("A-1", has_more=True)[-1] == ("more", "more:A-1")


def test_more_callback_returns_the_stored_elaboration_without_a_new_run(tmp_path):
    root = str(tmp_path)
    ask._append(root, ask.ASKS_REL, {"kind": "answer", "ask_id": "A-2", "at": NOW, "day": DAY, "more": "the long evidence"})
    kw = dict(root=root, now=NOW, day=DAY, chat_id="42", daemon_alive={}, states={}, heartbeat_age_s=None)
    cb = lambda data: {"update_id": 3, "callback_query": {"id": "c", "data": data, "message": {"chat": {"id": 42}}}}
    assert tg.handle(cb("more:A-2"), **kw).text == "the long evidence"
    assert "nothing more" in tg.handle(cb("more:A-3"), **kw).text


def test_loop_posts_a_question_as_option_buttons_and_an_answer_with_more(tmp_path):
    import scripts.loop_alerts as la

    class S:
        def __init__(self):
            self.sent = []; self.chat_id = "42"; self.token = "t" * 20

        def send(self, text, *, silent=False, buttons=None):
            self.sent.append({"text": text, "buttons": buttons}); return {"ok": True, "message_id": 1}
    s = S(); root = str(tmp_path)
    q = {"result": "<<ASK>>\nWhich loop?\n- creation\n- tester\n<<END ASK>>", "total_cost_usd": 0.3, "num_turns": 2, "session_id": "s"}
    w = la.make_worker(root, s, [], clock=lambda: NOW, runner=_runner(q))
    w.post(w.run_sync("slow"))
    assert s.sent[-1]["buttons"] == [("creation", "opt:A-1:0"), ("tester", "opt:A-1:1")] and "Which loop?" in s.sent[-1]["text"]
    a = {"result": "WHAT: a\nWHY: b\nNEXT: c\n<<MORE>>\nlong", "total_cost_usd": 0.2, "num_turns": 1, "session_id": "s"}
    w2 = la.make_worker(root, s, [], clock=lambda: NOW + 5, runner=_runner(a))
    w2.post(w2.run_sync("tester", resume="s", resume_ask_id="A-1"))
    assert s.sent[-1]["buttons"][-1] == ("more", "more:A-1") and "WHAT: a" in s.sent[-1]["text"] and "long" not in s.sent[-1]["text"]
