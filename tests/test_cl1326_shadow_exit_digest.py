"""F246 / CL-1326 — RULED by Hussain, ledger addendum 1693 ("yes"): a shadow-exit line still unanswered after
AMBER_PERSISTENCE_DAYS reaches him as ONE line in the existing alerts digest. No new channel, no new number.

THE GAP: an unanswered exit line reached only the reader's session start (`tools/hooks/session_start`), with
no age and no escalation, so a line the reader kept not answering was seen by no one else.

P1 (RED plant on 0dc82f75): a line raised AMBER_PERSISTENCE_DAYS ago and unanswered is one digest line, aged.
P1b (RED plant): `alerts.rules.digest` carries it.
P1 twin (GREEN): a younger line, an answered line, and a question with no line add nothing; one line per
question however many keys wait; the figure is the estate's own, not a new one.
"""
from __future__ import annotations

from adaptive_apex.alerts import rules as R
from adaptive_apex.health import receipt_findings as RF
from adaptive_apex.health import shadow_exit as SE

Q = "HC.x.planted"
REG = {Q: "2026-02-01"}
SHADOW = "SHADOW — not adopted by the detector gate, so not raised; it would read AMBER: 3 thing(s) wrong"
KEY = f"{Q} since 2026-02-03"


def _row(day, alarm=True, qid=Q):
    return {"run_on": day, "question_id": qid, "outcome": "SKIPPED" if alarm else "GREEN",
            "detail": SHADOW if alarm else "nothing wrong", "checker": "ALIVE"}


ROWS = [_row("2026-02-02", False), _row("2026-02-03"), _row("2026-02-04"), _row("2026-02-05")]


def _overdue(today, answers=(), rows=ROWS):
    return SE.overdue_lines(SE.state(rows, list(answers), today, registered=REG), today)


def test_p1_a_line_unanswered_for_the_persistence_figure_is_one_digest_line_with_its_age():
    out = _overdue("2026-02-06")                       # raised 2026-02-03, three days unanswered
    assert len(out) == 1
    assert Q in out[0] and KEY in out[0] and "3 days" in out[0] and SE.READER in out[0]


def test_p1b_the_alerts_digest_carries_the_line(tmp_path, monkeypatch):
    import json
    p = tmp_path / SE.HARNESS_LEDGER
    p.parent.mkdir(parents=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in ROWS), encoding="utf-8")
    monkeypatch.setattr(SE, "hand_shadowed", lambda changes=None: dict(REG))
    lines, _ = R.digest(str(tmp_path), day="2026-02-07")
    hit = [ln for ln in lines if KEY in ln]
    assert len(hit) == 1 and "4 days" in hit[0]


def test_twin_a_younger_line_adds_nothing():
    assert _overdue("2026-02-05") == []                # two days: the session-start line only


def test_twin_an_answered_line_adds_nothing():
    ans = [{"question": Q, "key": KEY, "answer": "false", "on": "2026-02-06", "by": SE.READER, "why": "w"}]
    assert _overdue("2026-02-06", ans) == []
    assert _overdue("2026-02-09", ans) == []


def test_twin_one_line_per_question_however_many_keys_wait():
    sub = Q + ".sub"
    rows = ROWS + [_row("2026-02-04", qid=sub), _row("2026-02-05", qid=sub)]
    out = _overdue("2026-02-08", rows=rows)
    assert len(out) == 1 and KEY in out[0] and "1 more" in out[0]


def test_twin_the_figure_is_the_estates_own():
    assert SE.OVERDUE_DAYS is RF.AMBER_PERSISTENCE_DAYS or SE.OVERDUE_DAYS == RF.AMBER_PERSISTENCE_DAYS


def test_twin_a_digest_with_no_shadow_store_says_nothing_of_it(tmp_path):
    lines, _ = R.digest(str(tmp_path), day="2026-02-07")
    assert not any("SHADOW EXIT" in ln or "shadow exit" in ln for ln in lines)
