"""F246 / CL-1389 — an answer given on a day the nightly already wrote is read on THAT day's open set.

`shadow_exit.state` said "with today's empty receipt appended so an answer given today is read", but the
rule records each receipt's lines before applying that receipt's answers, so the line stayed raised for the
rest of the answer day (A14's gate, artifacts/cl1298_promotion_line/gate_run1.json arm X kind A, 40 of 40
worlds). Probe below is A14's own: key since 2026-02-03, answered 2026-02-05, a day with a receipt.

P1 (RED plant on 1fbc6563): a "false" or a "caught" given today clears today's line.
P1 twin (GREEN): an unanswered key stays raised today and the next day; an episode after the answered one
raises again; the gate's rule (`ruled_behaviour.shadow_exit_lines`) is unchanged.
"""
from __future__ import annotations

import pytest

from adaptive_apex.health import shadow_exit as SE

Q = "HC.x.planted"
REG = {Q: "2026-02-01"}
SHADOW = "SHADOW — not adopted by the detector gate, so not raised; it would read AMBER: 3 thing(s) wrong"
KEY = f"{Q} since 2026-02-03"


def _row(day, alarm=True):
    return {"run_on": day, "question_id": Q, "outcome": "SKIPPED" if alarm else "GREEN",
            "detail": SHADOW if alarm else "nothing wrong", "checker": "ALIVE"}


ROWS = [_row("2026-02-02", False), _row("2026-02-03"), _row("2026-02-04"), _row("2026-02-05")]


def _ans(word, on="2026-02-05"):
    return [{"question": Q, "key": KEY, "answer": word, "on": on, "by": "amos-assistant", "why": "w"}]


@pytest.mark.parametrize("word", ["false", "caught"])
def test_p1_an_answer_given_on_a_day_with_a_receipt_clears_that_days_line(word):
    st = SE.state(ROWS, _ans(word), "2026-02-05", registered=REG)[Q]
    assert st.open == []
    assert SE.lines({Q: st}) == []
    assert (st.false, st.adopted) == ((1, None) if word == "false" else (0, "2026-02-05"))


def test_p1_an_answer_given_before_the_nightly_ran_clears_that_days_line_too():
    st = SE.state(ROWS[:-1], _ans("false"), "2026-02-05", registered=REG)[Q]
    assert st.open == [] and st.false == 1


def test_p1_the_door_refuses_a_second_answer_on_the_same_day(tmp_path):
    SE.answer(tmp_path, Q, KEY, "false", by="amos-assistant", why="w", today="2026-02-05", rows=ROWS,
              registered=REG)
    with pytest.raises(ValueError):
        SE.answer(tmp_path, Q, KEY, "false", by="amos-assistant", why="w", today="2026-02-05", rows=ROWS,
                  registered=REG)


def test_twin_an_unanswered_key_stays_raised_today_and_tomorrow():
    for today in ("2026-02-05", "2026-02-06"):
        st = SE.state(ROWS, [], today, registered=REG)[Q]
        assert [k for k, _ in st.open] == [KEY] and st.false == 0
        assert len(SE.lines({Q: st})) == 1


def test_twin_a_new_episode_after_the_answered_one_raises_again():
    rows = ROWS + [_row("2026-02-06", False), _row("2026-02-07")]
    st = SE.state(rows, _ans("false"), "2026-02-07", registered=REG)[Q]
    assert [k for k, _ in st.open] == [f"{Q} since 2026-02-07"] and st.false == 1


def test_twin_the_gates_rule_still_records_lines_before_answers():
    from adaptive_apex.health import ruled_behaviour as RB
    receipts = [{"commit": 2, "alarms": [("a", "p", "WOULD_AMBER")]}]
    lines, adopted, false_n = RB.shadow_exit_lines(receipts, 1, {("a", "p"): (0, "false")},
                                                   alarms=SE.EPISODE_ALARMS)
    assert lines == [[("a", "p")]] and adopted is None and false_n == 1
