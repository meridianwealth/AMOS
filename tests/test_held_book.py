"""The held book fed and the g5 fade rate declared (item 14 S2, addendum 308).

Pins: the replay reproduces measure_strategy_metrics.measure()'s net for a
real admitted strategy (the deliberate second copy cannot drift); a
declared absence, an ambiguous zero and a negative score are excluded
with reasons, never weighted; a member with no frozen params or no series
is excluded; the fade rate is None WITH a reason when nothing has
resolved and a share when something has; and — the wire itself — the
audit's own stub detector finds no empty held_book or fade-rate constant
in loop_background.py or calibration_run.py any more.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.research.held_book import (
    fade_rate_for,
    held_book_members,
    latest_declared_scores,
    load_adjusted_series,
    load_held_book,
    replay_daily_returns,
)

REPO = pathlib.Path(__file__).resolve().parents[1]


def _script(name):
    p = REPO / "scripts" / name
    spec = importlib.util.spec_from_file_location(name[:-3], p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_replay_reproduces_the_measurement_scripts_net_for_a_real_strategy():
    frozen = [json.loads(l) for l in
              (REPO / "data/tester/t0_frozen.jsonl").read_text(encoding="utf-8").splitlines()
              if l.strip()]
    fz = next(r for r in frozen if r["strategy_id"] == "S-BG-0239")   # ma_cross AMD.US
    series = load_adjusted_series(fz["instrument"], REPO / "data" / "cache")
    assert len(series) > 1000
    msm = _script("measure_strategy_metrics.py")
    cost = 5.51 / 1e4
    # measure() cleans INTERNALLY (R-A1 MAD guard, not idempotent): hand it
    # the raw series, and the replay the once-cleaned one — the first run
    # of this pin handed measure() a cleaned series, it cleaned again, and
    # the two disagreed by 12% on a series that was in fact identical.
    ref = msm.measure(fz["family"], fz["params"], series, cost, 252)
    clean, _ = msm._clean_series(series)
    rets, equity = replay_daily_returns(fz["family"], fz["params"], clean, cost)
    assert (equity - 1) * 100 == pytest.approx(ref["net"], abs=0.05)
    assert len(rets) == len(clean) - 1


def test_scores_absence_zero_and_negative_are_excluded_with_reasons():
    rows = [
        {"shape": "period", "strategy_id": "A", "period_end": "2026-09-17", "running_score": 0.3},
        {"shape": "period", "strategy_id": "A", "period_end": "2026-09-18", "running_score": 0.4},
        {"shape": "period", "strategy_id": "B", "period_end": "2026-09-18",
         "running_score": {"not_applicable": "fewer than 20 points"}},
        {"shape": "period", "strategy_id": "C", "period_end": "2026-09-18", "running_score": 0.0},
        {"shape": "period", "strategy_id": "D", "period_end": "2026-09-18", "running_score": -0.2},
    ]
    s = latest_declared_scores(rows)
    assert s["A"] == (0.4, "")
    assert s["B"][0] is None and "absence" in s["B"][1]
    assert s["C"][0] is None and "ambiguous zero" in s["C"][1]
    assert s["D"][0] is None and "negative" in s["D"][1]


def test_members_need_a_score_frozen_params_and_a_series():
    reg = [{"strategy_id": "A", "family": "ma_cross", "instrument": "X.US"},
           {"strategy_id": "B", "family": "ma_cross", "instrument": "Y.US"},
           {"strategy_id": "C", "family": "ma_cross", "instrument": "Z.US"}]
    frozen = [{"strategy_id": "A", "family": "ma_cross", "params": {"N": 2}},
              {"strategy_id": "C", "family": "ma_cross", "params": {"N": 2}}]
    scores = {"A": (0.5, ""), "B": (0.5, ""), "C": (0.5, "")}
    series = [(f"2026-01-{i:02d}", 100.0 + i) for i in range(1, 29)]
    book, excluded = held_book_members(
        reg, frozen, scores,
        series_of=lambda inst: series if inst != "Z.US" else [],
        cost_of=lambda inst: 0.0005)
    assert [sid for sid, _, _ in book] == ["A"]
    assert "no frozen params" in excluded["B"] and "no cached series" in excluded["C"]
    assert book[0][2] == 0.5 and len(book[0][1]) == len(series) - 1


def test_fade_rate_is_none_with_a_reason_until_a_lesson_resolves():
    none, why = fade_rate_for("ma_cross", [])
    assert none is None and "UNMEASURED" in why and "not a rate of zero" in why
    lessons = [{"cause": "none crossed, score fell", "family": "ma_cross",
                "resolved": True, "resolution": "IMPLEMENTED"},
               {"cause": "none crossed, score fell", "family": "ma_cross",
                "resolved": True, "resolution": "REJECTED"},
               {"cause": "none crossed, score fell", "family": "breakout",
                "resolved": True, "resolution": "IMPLEMENTED"}]
    rate, why2 = fade_rate_for("ma_cross", lessons)
    assert rate == 0.5 and "1 of 2" in why2


def test_the_live_held_book_loads_and_names_what_it_excluded():
    book, report = load_held_book(REPO)
    assert report["admitted"] >= 8
    assert len(book) + len(report["excluded"]) == report["admitted"]
    for sid, rets, w in book:
        assert w > 0 and len(rets) > 100


def test_the_wire_has_no_empty_box_left_at_the_judge_call_sites():
    audit = _script("mc_learning_wire_audit.py")
    files = [REPO / "scripts" / "loop_background.py",
             REPO / "scripts" / "calibration_run.py"]
    stubs = audit.stub_calls(files)
    assert stubs == [], f"empty boxes at the judge call sites: {stubs}"
