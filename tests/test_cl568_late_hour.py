"""R-CL568-1 (addendum 1086, Hussain, "yes"): a delay bound over a one-hour bar by at
most 60 s is scored at the next close; the paper stage changes with the judge; the rest
of R-CL521-2 stands. The gate is `scripts/mc_cl521_judge_late_fill.py`, invariant I9.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.research import fill_convention as fc
from adaptive_apex.testing import t1_paper as tp

UTC = dt.timezone.utc
BASE = dt.datetime(2026, 1, 5, 0, 0, tzinfo=UTC)


def _world(n=30, step_min=60):
    times = [BASE + dt.timedelta(minutes=step_min * i) for i in range(n)]
    series = [(t.strftime("%Y-%m-%d %H:%M"), 100.0 + i) for i, t in enumerate(times)]
    return series, {d: t for (d, _), t in zip(series, times)}


def _plan(series, close_at, bound, interval="1h", closure=None):
    return fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval=interval, close_utc=close_at,
                         fine=[], latency_s=bound, bounded=True, closure=closure or {})


@pytest.mark.parametrize("interval,bound,want", [
    ("1h", 3660.0, 3600.0),      # the case he ruled on
    ("1h", 3601.0, 3600.0),
    ("1h", 3661.0, 3661.0),      # one second past the margin: R-CL521-2
    ("1h", 3600.0, 3600.0),      # Kraken: the bound equals the bar, nothing to carve
    ("15m", 3660.0, 3660.0),     # "the rest stands, 15-minute bars included"
    ("4h", 3660.0, 3660.0),
    ("1h", None, None),
])
def test_the_ruled_case_and_nothing_else(interval, bound, want):
    assert fc.pricing_delay_s(interval, bound) == want


def test_a_one_hour_decision_at_ibkrs_bound_is_scored_at_the_next_close():
    series, close_at = _world()
    p = _plan(series, close_at, 3660.0, closure={series[20][0]: (BASE + dt.timedelta(hours=20),
                                                                  BASE + dt.timedelta(hours=30))})
    assert p.fill_bar[5] == 6 and p.late_priced_s == 3600.0


def test_one_second_past_the_margin_is_r_cl521_2():
    series, close_at = _world()
    p = _plan(series, close_at, 3661.0)
    assert p.fill_bar[5] == 7 and p.late_priced_s is None


def test_fifteen_minute_bars_do_not_move():
    series, close_at = _world(step_min=15)
    p = _plan(series, close_at, 3660.0, interval="15m")
    assert p.fill_bar[5] == 10 and p.late_priced_s is None


def test_the_hold_still_reads_the_bound():
    """The close is 30 s after the next close: priced at 3,600 s it would fit the
    session, but the bound runs past it, so the entry is still held."""
    series, close_at = _world()
    d5 = series[5][0]
    shut = (close_at[series[6][0]] + dt.timedelta(seconds=30), BASE + dt.timedelta(hours=20))
    p = _plan(series, close_at, 3660.0, closure={d5: shut})
    assert p.past_close[5] is True
    assert 5 in p.retimed({5: 1}).refused


def test_the_policy_word_reverts_it(monkeypatch):
    monkeypatch.setattr(fc, "LATE_HOUR_POLICY", "as_ruled_1064")
    series, close_at = _world()
    assert fc.pricing_delay_s("1h", 3660.0) == 3660.0
    assert _plan(series, close_at, 3660.0).fill_bar[5] == 7


def test_an_unknown_policy_word_refuses(monkeypatch):
    monkeypatch.setattr(fc, "LATE_HOUR_POLICY", "nearest")
    with pytest.raises(fc.FillConventionUndefined):
        fc.pricing_delay_s("1h", 3660.0)


def _twin(tmp_path, series, close_at, delay, tag):
    sig = {d: i >= 5 for i, (d, _) in enumerate(series)}
    saved = tp._rule_signals
    tp._rule_signals = lambda f, p, s: sig
    try:
        return tp.step_paper(tmp_path / f"{tag}_s.jsonl", tmp_path / f"{tag}_t.jsonl",
                             strategy_id="S", family="planted", instrument="X", params={},
                             series=series, cost_side=0.001, start_after=series[2][0], delay=delay)
    finally:
        tp._rule_signals = saved


def test_the_twin_fills_at_the_next_close_and_says_why(tmp_path):
    series, close_at = _world()
    ruled = _twin(tmp_path, series, close_at, tp.FillDelay(3660.0, "b", True, close_at), "a")
    carved = tp.FillDelay(3660.0, "b", True, close_at, price_seconds=3600.0)
    now = _twin(tmp_path, series, close_at, carved, "b")
    assert now["fill_rule"]["priced_at_s"] == 3600.0 and now["fill_rule"]["delay_s"] == 3660.0
    assert "priced_at_s" not in ruled["fill_rule"]
    assert now["hold_px"] < ruled["hold_px"]      # a rising series: one close earlier


def test_the_twin_holds_on_the_bound_even_when_the_price_would_fit(tmp_path):
    series, close_at = _world()
    d5 = series[5][0]
    closure = {d5: (close_at[series[6][0]] + dt.timedelta(seconds=30),
                    BASE + dt.timedelta(hours=20))}
    delay = tp.FillDelay(3660.0, "b", True, close_at, closure, price_seconds=3600.0)
    r = _twin(tmp_path, series, close_at, delay, "c")
    assert [u["decision_bar"] for u in r["unfillable"]] == [d5]


def test_the_runner_hands_the_twin_the_judges_answer():
    import scripts.t1_paper_run as run
    d = run.sub_day_delay("AMD.US", "1h", [("2026-11-04 15:30", 100.0)])
    assert d.seconds == fc.DELAY_BOUNDS["ibkr"].seconds and d.price_seconds == 3600.0
    d15 = run.sub_day_delay("AMD.US", "15m", [("2026-11-04 15:30", 100.0)])
    assert d15.price_seconds is None
    assert run.sub_day_delay("AMD.US", "1d", [("2026-11-04", 100.0)]) is None
