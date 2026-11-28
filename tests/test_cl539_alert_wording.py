"""F129 / CL-539: what reaches the phone. Hussain: "alerts on telegram are gibberish. it shouldve
said clearly it needs ibkr login"."""
import re
from pathlib import Path

import pytest

from adaptive_apex.alerts import content as C
from adaptive_apex.alerts import rules as R
from adaptive_apex.alerts import wording as W

#: What a phone reader cannot use: a record path, an id space, a ledger clause, a tool.
ENGINEERING = re.compile(r"data/|\.jsonl|\.py\b|CL-\d|R-[A-Z]|addendum \d|fix class|\bpid\b|ledger|lenses|HALT")

SAMPLES = [
    R.Candidate(R.P0, "kill_switch_unreadable:MISSING_FILE_FAIL_CLOSED:P0", "MISSING_FILE_FAIL_CLOSED", "T",
                ("MISSING: x", "y"), "data/kill_switch.json", 46),
    R.Candidate(R.P0, "kill_switch:parity_defect", "parity_defect", "T", ("fault",), "data/kill_switch.json", 46),
    R.Candidate(R.P0, "stuck_entry:BTC-USD:o1", "o1", "T",
                ("BTC-USD in ENTRY_SUBMITTED for 5.0 h (timeout 4 h, a priori)", "CL-63: x"), "data/live_state.json", 37),
    R.Candidate(R.P0, "daemon:tester", "tester", "T", ("a", "b"), "scripts/daemon_manager.py (pid files)", 49),
    R.Candidate(R.P1, "WO-2026-09-16-BT-G04", "WO-2026-09-16-BT-G04", "T", ("WO", "f"), "data/health/work_orders.jsonl", 50),
    R.Candidate(R.P1, "tester_station:t1:2026-11-01:3", "t1 paper run", "T", ("a",), "data/tester/loop_progress.jsonl", 43),
    R.Candidate(R.P1, "t2:S-1:REFUSED", "S-1", "T2 VERDICT: REFUSED", ("S-1 · REFUSED", "the cost is absent"), "data/tester/t2_status.json", 43),
    R.Candidate(R.P1, "cost:DRIFT:ISUS:ibkr", "ISUS/ibkr", "T", ("a",), "x", 45),
    R.Candidate(R.P1, "cost:REGISTER:AMD.US", "AMD.US", "T", ("a",), "x", 45),
    R.Candidate(R.P1, "fidelity:S-1:venue:WRONG", "S-1", "T", ("a",), "x", 45),
    R.Candidate(R.P1, "stale:BTC-USD:1d", "BTC-USD", "T", ("BTC-USD 1d via eodhd: last bar 2026-10-01, missing 3 bar(s)",), "x", 15),
    R.Candidate(R.P1, "executor_fault:ACCESS:2026-11-04", "ACCESS", "T", ("a",), "x", 50),
    R.Candidate(R.P1, "register_shape:open-items.md:abc", "open-items.md", "T", ("a",), "x", 50),
    R.Candidate(R.P1, "receipt_chain:TORN:abc", "TORN", "T", ("a",), "x", 50),
    R.Candidate(R.P1, "assignment:STALL:F1-X", "F1-X", "T", ("a",), "x", 50),
]


@pytest.mark.parametrize("c", SAMPLES, ids=lambda c: c.key)
def test_each_body_says_what_means_and_whose_act_without_engineering_words(c):
    what, means, act = W.plain(c)
    assert what and means and act
    assert act.startswith("Yours:") or act.startswith(W.NOTHING)
    text = " ".join((what, means, act))
    assert not ENGINEERING.search(text), text


def test_every_rule_in_rules_py_has_a_wording():
    """The census: a new rule cannot ship its engineering lines to the phone unnoticed."""
    src = Path(R.__file__).read_text(encoding="utf-8")
    keys = re.findall(r'Candidate\(\s*P[01],\s*f?"([^"{]*)', src)
    keys = [k for k in keys]
    # `kill_switch_unreadable` is built from `base`, and two keys are plain variables
    assert "kill_switch_unreadable:" in src and "addendum:" in src
    for k in keys:
        if not k:
            continue
        assert any(k.startswith(p) or p.startswith(k) for p in W.WORDED), k


def test_an_unworded_rule_says_so_rather_than_passing_as_plain():
    c = R.Candidate(R.P1, "newrule:1", "x", "T", ("engineering line",), "s", 1)
    out = W.plain(c)
    assert "not yet put in plain words" in out[0] and "engineering line" in out


def test_the_phone_copy_has_no_key_or_source_tail():
    text = C.render_plain(SAMPLES[3], data_day="2026-11-04")
    assert "daemon:tester" not in text and "pid files" not in text and "source:" not in text
    assert "2026-11-04" in text and "tester loop has stopped" in text


def test_a_repeat_and_an_escalation_say_so():
    text = C.render_plain(SAMPLES[3], data_day="2026-11-04", count=3, escalated=True)
    assert "still not fixed" in text and "repeat 3" in text


def test_the_body_is_escaped_for_telegram():
    c = R.Candidate(R.P1, "t2:S<b>:X", "S<b>", "T2 VERDICT: X", ("a", "b"), "s", 1)
    assert "S&lt;b&gt;" in C.render_plain(c, data_day="2026-11-04")


def test_a_ruling_quotes_the_decision_and_not_the_clause():
    c = R.Candidate(R.P1, "addendum:1060:rulings", "1060", "RULING RAISED",
                    ("addendum 1060: ONE RAISED for Hussain: spot only or not",
                     "a blank ruling bracket means HALT; the ledger entry is the record"), "MILESTONE_LEDGER.md", 50)
    what, _m, act = W.plain(c)
    assert "spot only or not" in what and "addendum" not in what and act.startswith("Yours:")
