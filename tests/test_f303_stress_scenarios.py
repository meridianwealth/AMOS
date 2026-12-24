"""F303 / CL-1310, CL-1311 (session A7): plants and twins.

Each RED plant is the fault the register row names, on the same path as its GREEN twin. Written
before the wiring and run on it (research/data/R-F303/plants_before_wiring.txt).
"""
from __future__ import annotations

import ast
import datetime as dt
import math
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))


def _tl():
    from adaptive_apex.research import timing_luck as TL
    return TL


def _sr():
    from adaptive_apex.research import stress_replay as SR
    return SR


def _rs():
    import run_specifications as rs
    return rs


def _weekdays(start: str, n: int) -> list:
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _series(n=1400, start="2015-01-01", seed=7, tom_premium=0.0):
    """A daily close series; `tom_premium` is added to the turn-of-month days' return
    (the last trading day of a month and the first three of the next)."""
    rng = random.Random(seed)
    dates = _weekdays(start, n)
    turn = set()
    for i in range(1, n):
        if dates[i][:7] != dates[i - 1][:7]:
            turn.update(range(i - 1, min(n, i + 3)))
    px, out = 100.0, []
    for i, d in enumerate(dates):
        r = rng.gauss(0.0002, 0.01) + (tom_premium if i in turn else 0.0)
        px *= math.exp(r)
        out.append((d, px))
    return out


def _seasonality_reading(series, family="seasonality", interval="1d", params=None):
    rs = _rs()
    params = params or {"d": 3}
    n = len(series)
    dates = [series[i][0] for i in range(rs.WARMUP, n)]
    dev_end = dates[int(len(dates) * 0.6)]
    return _tl().reading(
        family=family, interval=interval, series=series,
        step=lambda s: rs.single_returns({"X.US": s}, family, params, 0.001),
        first_index=rs.WARMUP, dates=dates, dev_end_date=dev_end)


# ---------------------------------------------------------------- CL-1310 timing luck
def test_cl1310_lag_moves_only_the_label_and_refuses_a_lead():
    TL = _tl()
    s = [("2020-01-0%d" % (i + 1), 100.0 + i, 7) for i in range(5)]
    lag = TL.lagged(s, 2)
    assert [b[1:] for b in lag] == [b[1:] for b in s]
    assert [b[0] for b in lag] == ["2020-01-01", "2020-01-01", "2020-01-01", "2020-01-02",
                                   "2020-01-03"]
    with pytest.raises(ValueError):
        TL.lagged(s, -1)


def test_cl1310_plant_a_calendar_rule_is_swept_over_its_cycle():
    """RED on HEAD (no module): the turn-of-month rule is stepped on one calendar only."""
    rec = _seasonality_reading(_series())
    assert rec["state"] == "SWEPT" and rec["gates"] is False
    assert rec["offsets"] == list(range(21))
    h = rec["holdout"]
    assert h["state"] == "MEASURED" and h["offsets"] == 21
    assert h["sharpe_spread"] > 0 and h["sharpe_min"] <= h["sharpe_base"] <= h["sharpe_max"]


def test_cl1310_twin_a_real_calendar_effect_sits_at_the_top_of_its_placebos():
    """A planted turn-of-month premium: the base alignment beats its shifted placebos."""
    rec = _seasonality_reading(_series(tom_premium=0.004))
    for w in ("development", "holdout"):
        assert rec[w]["base_share_at_or_below"] >= 0.95, rec[w]
        assert rec[w]["best_offset"] in (0, 1, 20)


def test_cl1310_twin_a_price_rule_is_calendar_free():
    rec = _seasonality_reading(_series(), family="ma_cross",
                               params={"N": 50})
    assert rec["state"] == "CALENDAR_FREE"


def test_cl1310_a_sub_day_series_is_not_swept():
    rec = _seasonality_reading(_series(), interval="4h")
    assert rec["state"] == "NOT_MEASURED" and "calendar shift" in rec["reason"]


def test_cl1310_an_undeclared_calendar_is_named_not_swept(monkeypatch):
    TL = _tl()
    monkeypatch.delitem(TL.CYCLE_BARS, "seasonality")
    rec = _seasonality_reading(_series())
    assert rec["state"] == "UNDECLARED" and "NOT swept" in rec["reason"]


def test_cl1310_annual_cycle_steps_a_month_at_a_time():
    assert _tl().offsets_for(252) == list(range(0, 252, 21))
    assert _tl().offsets_for(21) == list(range(21))


def test_cl1310_every_declared_family_is_a_stepped_rule():
    """A declared cycle names a stepped rule: an admitted one, or a library candidate
    (halloween) that is not admitted yet."""
    from adaptive_apex.research import rule_library as RL
    rs = _rs()
    assert set(_tl().CYCLE_BARS) <= set(rs.SINGLE) | set(RL.CANDIDATES)


# ---------------------------------------------------------------- CL-1311 crisis replay
def _crash_series():
    """Daily closes 2019-06-03 .. 2020-12-31 with a planted 30% fall over 2020-02-20..2020-03-23."""
    dates = _weekdays("2019-06-03", 420)
    px, out = 100.0, []
    for d in dates:
        if "2020-02-20" <= d <= "2020-03-23":
            px *= math.exp(math.log(0.7) / 23)
        out.append((d, px))
    return out



def _w():
    SR = _sr()
    return SR.Window("PLANT", "2020-02-19", "2020-03-23", "all", "planted", "test")


def test_cl1311_plant_a_named_window_reports_the_path_through_it():
    """RED on HEAD (no module): no window is named and no path through one is reported."""
    SR = _sr()
    s = _crash_series()
    dated = [(s[i][0], math.log(s[i][1] / s[i - 1][1])) for i in range(1, len(s))]
    rec = SR.replay(dated=dated, closes=s, dev_end_date="2020-06-01", asset_class="equity",
                    windows=[_w()])
    w = rec["windows"][0]
    assert rec["gates"] is False and w["coverage"] == "FULL"
    assert w["buy_and_hold"]["max_drawdown"] == pytest.approx(0.30, abs=1e-6)
    assert w["strategy"]["max_drawdown"] == pytest.approx(0.30, abs=1e-6)
    assert w["judgement_window"] == "development"


def test_cl1311_twin_a_flat_strategy_shows_zero_against_the_market():
    SR = _sr()
    s = _crash_series()
    dated = [(d, 0.0) for d, _ in s[1:]]
    rec = SR.replay(dated=dated, closes=s, dev_end_date="2020-03-01", asset_class="equity",
                    windows=[_w()])
    w = rec["windows"][0]
    assert w["strategy"]["max_drawdown"] == 0.0 and w["strategy"]["nonzero_share"] == 0.0
    assert w["buy_and_hold"]["max_drawdown"] > 0.29
    assert w["judgement_window"] == "straddles"


def test_cl1311_a_window_the_series_does_not_reach_reads_none_never_dropped():
    SR = _sr()
    s = _crash_series()
    dated = [(d, 0.0) for d, _ in s[1:]]
    far = SR.Window("FAR", "2008-09-15", "2009-03-09", "all", "planted", "test")
    rec = SR.replay(dated=dated, closes=s, dev_end_date=None, asset_class=None,
                    windows=[far, _w()])
    assert [w["coverage"] for w in rec["windows"]] == ["NONE", "FULL"]
    assert rec["covered"] == 1


def test_cl1311_every_named_window_carries_its_dates_basis():
    SR = _sr()
    assert len(SR.WINDOWS) >= 4
    for w in SR.WINDOWS:
        assert w.start <= w.end and w.scope in ("all", "equity", "crypto")
        assert w.source.strip() and w.definition.strip()
        dt.date.fromisoformat(w.start), dt.date.fromisoformat(w.end)


# ---------------------------------------------------------------- the wiring
def _judge_survivor_src():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)
              and n.name == "judge_survivor")
    return ast.get_source_segment(src, fn)


def test_wiring_plant_judged_row_carries_both_records():
    """RED on HEAD: the sweep's judged row carried neither."""
    body = _judge_survivor_src()
    assert "_tl.reading(" in body and '"timing_luck": _timing_luck' in body
    assert "_sr.replay(" in body and '"stress_replay": _stress_replay' in body


def test_wiring_twin_verdict_formed_before_the_records():
    """The records gate nothing: `final` is formed before either is computed."""
    body = _judge_survivor_src()
    final_at = body.index("final = ")
    assert body.index("_tl.reading(") > final_at
    assert body.index("_sr.replay(") > final_at


# ---------------------------------------------------------------- CL-1310 the basket's phase
def test_cl1310_plant_a_basket_is_swept_over_every_phase_of_its_cycle():
    """RED before the wiring: the bucket stage judged a basket at phase 0 only."""
    import numpy as np
    from adaptive_apex.research import basket_hold as bh
    rng = np.random.default_rng(4)
    R = rng.normal(0.0003, 0.012, size=(4, 600))
    fees = [0.002] * 4
    rec = _tl().phase_sweep(path_for=lambda p: bh.judge_returns(R, fees, phase=p).returns,
                            every=bh.EVERY, base_phase=bh.PHASE, dev_n=400)
    assert rec["state"] == "SWEPT" and rec["gates"] is False
    assert rec["offsets"] == list(range(bh.EVERY))
    h = rec["holdout"]
    assert h["state"] == "MEASURED" and h["offsets"] == bh.EVERY
    base = bh.judge_returns(R, fees).returns[400:]
    m = sum(base) / len(base)
    sd = math.sqrt(sum((r - m) ** 2 for r in base) / (len(base) - 1))
    assert h["sharpe_base"] == pytest.approx(m / sd)


def test_wiring_the_bucket_stage_records_the_phase_sweep_and_never_reads_it():
    src = (REPO / "adaptive_apex" / "research" / "premium_stage.py").read_text(encoding="utf-8")
    assert "_tl.phase_sweep(" in src and '"timing_luck": _phase_luck' in src
    assert src.count("_phase_luck") == 2
