"""F168 / CL-685 (R-CL685-1): the weekly trading headline.

Plants (each RED on the parent commit, where the reader does not exist, and each
naming the trap it guards): a replayed step must not erase a trade; a creation zero
must never read "no edge"; a missing store is ABSENT, never zero; nothing after the
week's last day is read; G6-2 counts only past its 1,260-bar window; no strategy
figure reaches the text. The twin: a healthy planted estate reads its exact counts.
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

from adaptive_apex.reporting import trading_headline as TH

MONDAY = "2026-11-16"          # headline day; the week read is 2026-11-09..2026-11-15
TUESDAY = "2026-11-17"
REPO = Path(__file__).resolve().parents[1]


def _write(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _estate(tmp_path, *, t1=None, passes=None):
    root = str(tmp_path)
    _write(root, TH.PASSES_REL, passes if passes is not None else [
        {"strategy_id": "BG-1", "family": "ma_cross", "run_on": "2026-11-10"},
        {"strategy_id": "HOLD-X-1d", "family": "buy_and_hold", "run_on": "2026-11-11"},
        {"strategy_id": "BG-2", "family": "macd", "run_on": "2026-11-02"},       # the week before
    ])
    _write(root, TH.T1_REL, t1 if t1 is not None else [
        {"strategy_id": "S-BG-1", "held": True, "equity": 1.0, "last_date": "2026-11-10", "trades_this_step": 1},
        {"strategy_id": "S-BG-1", "held": True, "equity": 1.0, "last_date": "2026-11-10", "trades_this_step": 0},
        {"strategy_id": "S-BG-2", "held": False, "equity": 1.0, "last_date": "2026-11-12", "trades_this_step": 0},
        {"strategy_id": "HOLD-X-1d", "held": True, "equity": 1.0, "last_date": "2026-11-13", "trades_this_step": 1},
    ])
    return root


def test_twin_healthy_estate_reads_its_exact_counts(tmp_path):
    h = TH.measure(_estate(tmp_path), day=MONDAY)
    assert (h.week, h.start, h.end) == ("2026-W46", "2026-11-09", "2026-11-15")
    assert (h.created_timing, h.created_hold) == (1, 1)
    assert (h.timing_legs, h.timing_legs_traded) == (2, 1)
    assert (h.trades_timing, h.trades_hold) == (1, 1)
    assert (h.legs, h.past_floor, h.g62_met) == (3, 0, 0)
    text = TH.render(h)
    assert "NOT G6-2" in text and "G6-2 met: 0 of 3" in text


def test_plant_replayed_step_does_not_erase_the_trade(tmp_path):
    """The last row of S-BG-1's step is a replay writing 0; a last-row reader reads 0."""
    h = TH.measure(_estate(tmp_path), day=MONDAY)
    assert h.trades_timing == 1 and h.timing_legs_traded == 1


def test_plant_creation_zero_never_reads_no_edge(tmp_path):
    """R-CL683-1, Hussain's direction: a zero is edge not yet found, never 'no edge'."""
    text = TH.render(TH.measure(_estate(tmp_path, passes=[]), day=MONDAY))
    assert "not yet found where or when" in text
    assert "no edge" not in text.lower()


def test_plant_missing_store_is_absent_never_zero(tmp_path):
    root = _estate(tmp_path)
    os.remove(os.path.join(root, TH.T1_REL))
    with pytest.raises(TH.HeadlineAbsent):
        TH.measure(root, day=MONDAY)
    (line,) = TH.head_lines(root, day=MONDAY)
    assert "ABSENT" in line and TH.T1_REL in line


def test_plant_nothing_after_the_week_is_read(tmp_path):
    """A trade and a pass dated after the week's Sunday leave the headline unchanged."""
    base = TH.measure(_estate(tmp_path), day=MONDAY)
    root = _estate(tmp_path, t1=[
        {"strategy_id": "S-BG-1", "held": True, "equity": 1.0, "last_date": "2026-11-10", "trades_this_step": 1},
        {"strategy_id": "S-BG-2", "held": False, "equity": 1.0, "last_date": "2026-11-12", "trades_this_step": 0},
        {"strategy_id": "HOLD-X-1d", "held": True, "equity": 1.0, "last_date": "2026-11-13", "trades_this_step": 1},
        {"strategy_id": "S-BG-2", "held": True, "equity": 1.0, "last_date": "2026-11-16", "trades_this_step": 1},
    ], passes=[
        {"strategy_id": "BG-1", "family": "ma_cross", "run_on": "2026-11-10"},
        {"strategy_id": "HOLD-X-1d", "family": "buy_and_hold", "run_on": "2026-11-11"},
        {"strategy_id": "BG-9", "family": "macd", "run_on": "2026-11-16"},
    ])
    assert TH.measure(root, day=MONDAY) == base


def test_cadence_monday_only(tmp_path):
    root = _estate(tmp_path)
    assert TH.head_lines(root, day=TUESDAY) == []
    (line,) = TH.head_lines(root, day=MONDAY)
    assert line.startswith("WEEKLY TRADING HEADLINE, week 2026-W46")


def _leg(sid, n_bars, step):
    """A leg with n_bars + 1 path points ending 2026-11-15, rising by `step` a bar."""
    import datetime as dt
    end = dt.date(2026, 11, 15)
    pts = [((end - dt.timedelta(days=n_bars - i)).isoformat(), (1 + step) ** i) for i in range(n_bars + 1)]
    return {"strategy_id": sid, "held": True, "equity": pts[-1][1], "last_date": pts[-1][0],
            "trades_this_step": 0, "bar_equity": [list(p) for p in pts]}


def test_plant_g62_counts_only_past_its_window(tmp_path):
    from adaptive_apex.testing.evidence_sizing import G62_WINDOW_BARS
    import random
    rng = random.Random(685)

    def noisy(sid, n):
        import datetime as dt
        end = dt.date(2026, 11, 15)
        eq, pts = 1.0, []
        for i in range(n + 1):
            pts.append(((end - dt.timedelta(days=n - i)).isoformat(), eq))
            eq *= 1 + 0.002 + rng.gauss(0, 0.01)
        return {"strategy_id": sid, "held": True, "equity": pts[-1][1], "last_date": pts[-1][0],
                "trades_this_step": 0, "bar_equity": [list(p) for p in pts]}

    root = _estate(tmp_path, t1=[noisy("S-BG-LONG", G62_WINDOW_BARS), noisy("S-BG-SHORT", G62_WINDOW_BARS - 1)])
    h = TH.measure(root, day=MONDAY)
    assert h.past_floor == 2
    assert h.g62_met == 1


def test_plant_no_strategy_figure_reaches_the_text(tmp_path):
    canary = 0.0123456789
    root = _estate(tmp_path, t1=[_leg("S-BG-C", 40, canary)])
    text = "\n".join(TH.head_lines(root, day=MONDAY))
    for shown in (f"{canary}", f"{canary:.4f}", f"{(1 + canary) ** 40:.4f}", "012345"):
        assert shown not in text
    from adaptive_apex.alerts import content
    assert content.violations(content.render_activity([text], data_day=MONDAY), []) == []


def test_loop_alerts_opens_the_activity_message_with_the_headline():
    """The sender R-CL685-1 names: the activity message is rendered from
    head_lines(...) + the section's lines, in that order."""
    tree = ast.parse((REPO / "scripts" / "loop_alerts.py").read_text(encoding="utf-8"))
    found = False
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "render_activity"
                and node.args and isinstance(node.args[0], ast.BinOp)):
            left = node.args[0].left
            found = isinstance(left, ast.Call) and getattr(left.func, "attr", "") == "head_lines"
    assert found
