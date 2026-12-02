"""F95 / CL-801: the paper twin charges the registry RATE on each fill's own bar
date, an UNPRICED fill is never a number, and decision readers restate the
paper path EXACTLY at the judge day.

R-CL801-1 option T-prime, RULED by Hussain, "approved", ledger addendum 1538.
Four steps and gate: research/R-CL801-1-paper-sig-condition-3.md, gate
scripts/mc_cl801_paper_rate.py. Each test names the invariant of the gate it
plants (I1 exactness, I2 never a number, I3 bar date in the store, I5 size
invariance). The rate model below is the gate's `rate_on`: a schedule
registered on REG, with a version step on STEP.
"""

import importlib

import pytest

from adaptive_apex.testing import paper_rate as PR
from adaptive_apex.testing.t1_paper import step_paper
from adaptive_apex.testing.telemetry_store import read_shape


def _series(prices):
    from datetime import date, timedelta
    d0 = date(2024, 1, 1)
    return [(str(d0 + timedelta(days=i)), p) for i, p in enumerate(prices)]


def _cycles():
    px = [100 + (i % 5) * 0.1 for i in range(260)]
    px += [101 + i for i in range(15)] + [80.0] * 10
    px += [80 + (i % 5) * 0.1 for i in range(30)]
    px += [81 + i for i in range(15)] + [60.0] * 10
    return _series(px)


ARGS = dict(strategy_id="S-801|X.US", family="breakout", instrument="X.US",
            params={"N": 20, "M": 10}, cost_side=5.51 / 1e4,
            start_after="2000-01-01")
R0, R1 = 12.0 / 1e4, 30.0 / 1e4


def _model(reg, step):
    """The gate's rate_on: (day, known_by) -> rate a side, or None."""
    def rate_on(day, known_by):
        if day < reg or known_by < reg:
            return None
        if step is not None and day >= step and known_by >= step:
            return R1
        return R0

    def side_rate_on(instrument, day, price, *, known_by=None, registry=None):
        day = str(day)[:10]
        kb = str(known_by)[:10] if known_by is not None else day
        r = rate_on(day, kb)
        if r is None:
            return PR.SideRate(None, {"status": PR.UNPRICED, "instrument": instrument,
                                      "on": day, "known_by": kb,
                                      "reason": "no schedule known (test model)"})
        return PR.SideRate(r, {"status": PR.PRICED, "instrument": instrument,
                               "on": day, "known_by": kb, "side_bps": r * 1e4})
    return rate_on, side_rate_on


def _run(tmp_path, name, side_rate=None, **kw):
    s, t = tmp_path / f"{name}_s.jsonl", tmp_path / f"{name}_t.jsonl"
    extra = {} if side_rate is None else {"side_rate": side_rate}
    r = step_paper(s, t, series=_cycles(), **dict(ARGS, **kw), **extra)
    return s, t, r


def _rows(p):
    import json
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _trade_days(tmp_path):
    _s, t, _r = _run(tmp_path, "probe")
    return [r["decided_on"] for r in read_shape(t, "trade")]


def test_each_fill_is_charged_the_rate_on_its_own_bar_date(tmp_path, monkeypatch):
    """I3 plant (R-CL801-1 option T-prime, ledger addendum 1538): with a
    version step between two fills, each stored charge is the rate in force
    on that fill's bar date, never the newest."""
    days = _trade_days(tmp_path)
    assert len(days) >= 4
    _rate_on, sro = _model(reg="2000-01-01", step=days[2])
    monkeypatch.setattr(PR, "side_rate_on", sro)
    _s, t, r = _run(tmp_path, "i3", side_rate=PR.registry_side_rate("X.US"))
    rows = read_shape(t, "trade")
    assert [x["shortfall"]["explicit"] for x in rows] == pytest.approx(
        [(R0 if d < days[2] else R1) * 1e4 for d in days])
    assert all(x["cost"]["status"] == "PRICED" for x in rows)
    closes = dict(_cycles())
    buy = r["trades"][0]
    assert buy["fill"] == pytest.approx(closes[buy["date"]] * (1 + R0))


def test_an_unpriced_fill_is_recorded_unpriced_never_zero(tmp_path, monkeypatch):
    """I2 plant in the store (R-CL801-1 option T-prime, ledger addendum
    1538): a fill before its schedule is registered carries no number as its
    explicit cost and no venue fee, and says what the engine applied."""
    days = _trade_days(tmp_path)
    _rate_on, sro = _model(reg=days[2], step=None)
    monkeypatch.setattr(PR, "side_rate_on", sro)
    _s, t, _r = _run(tmp_path, "i2", side_rate=PR.registry_side_rate("X.US"))
    rows = read_shape(t, "trade")
    for x in rows[:2]:
        assert x["cost"]["status"] == "UNPRICED"
        assert isinstance(x["shortfall"]["explicit"], dict)
        assert x["shortfall"]["explicit"]["unpriced"]
        assert x["venue_fees_bps"] is None
        assert x["cost"]["equity_charge_bps"] == 0.0
    for x in rows[2:]:
        assert x["cost"]["status"] == "PRICED"
        assert x["shortfall"]["explicit"] == pytest.approx(R0 * 1e4)


def _reference_run(tmp_path, rate_on, judge):
    """The gate's reference path: each fill at its bar date's rate as known
    on the judge day, else the judge-day rate."""
    jr = rate_on(judge, judge)

    def ref(day, price):
        r = rate_on(day, judge)
        return PR.SideRate(r if r is not None else jr, {"status": "PRICED"})
    s, _t, _r = _run(tmp_path, "ref", side_rate=ref)
    from adaptive_apex.testing.forward_exposure import bar_path
    return bar_path(_rows(s), "S-801")


def test_the_restated_path_equals_the_reference_exactly(tmp_path, monkeypatch):
    """I1 plant (R-CL801-1 option T-prime item 4, ledger addendum 1538): the
    sizer's restated path, from a store with UNPRICED fills and a version
    step, equals the reference path at every bar to 1e-9, by exact replay."""
    days = _trade_days(tmp_path)
    rate_on, sro = _model(reg=days[1], step=days[3])
    monkeypatch.setattr(PR, "side_rate_on", sro)
    s, t, _r = _run(tmp_path, "i1", side_rate=PR.registry_side_rate("X.US"))
    judge = "2026-12-02"
    got = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-801", judge_day=judge)
    want = _reference_run(tmp_path, rate_on, judge)
    assert isinstance(got, list) and len(got) == len(want)
    for (d1, a), (d2, b) in zip(got, want):
        assert d1 == d2 and abs(a - b) <= 1e-9


def test_rows_written_before_the_build_are_restated_from_their_class_figure(tmp_path, monkeypatch):
    """Item 5 (R-CL801-1 option T-prime, ledger addendum 1538): a store of
    class-figure fills (the engine as it was, 5.51 bps) stays as stored and
    is restated exactly to the registry rates at the judge day."""
    days = _trade_days(tmp_path)
    rate_on, sro = _model(reg=days[2], step=None)
    monkeypatch.setattr(PR, "side_rate_on", sro)
    s, t, _r = _run(tmp_path, "legacy")                # no rate source: the old engine
    assert all("cost" not in x for x in read_shape(t, "trade"))
    judge = "2026-12-02"
    got = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-801", judge_day=judge)
    want = _reference_run(tmp_path, rate_on, judge)
    for (_d1, a), (_d2, b) in zip(got, want):
        assert abs(a - b) <= 1e-9


def test_a_judge_day_before_registration_reads_unmeasured(tmp_path, monkeypatch):
    """I2 plant in the reader (R-CL801-1 option T-prime item 3, ledger
    addendum 1538): with no rate on the bar date nor on the judge day, the
    path is UNMEASURED, never priced at zero."""
    days = _trade_days(tmp_path)
    _rate_on, sro = _model(reg="2099-01-01", step=None)
    monkeypatch.setattr(PR, "side_rate_on", sro)
    s, t, _r = _run(tmp_path, "um", side_rate=PR.registry_side_rate("X.US"))
    got = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-801",
                               judge_day="2026-12-02")
    assert not isinstance(got, list) and got.points is None
    assert PR.UNMEASURED in got.why


def test_paper_fills_bps_prices_an_unpriced_fill_at_the_judge_day(tmp_path, monkeypatch):
    """P1's reader (R-CL801-1 option T-prime item 3, ledger addendum 1538):
    `t2_live_run._paper_fills_bps` never reads an UNPRICED fill as zero. It
    prices it at the judge-day rate, or leaves it out where none exists."""
    days = _trade_days(tmp_path)
    _rate_on, sro = _model(reg=days[2], step=None)
    monkeypatch.setattr(PR, "side_rate_on", sro)
    _s, t, _r = _run(tmp_path, "pf", side_rate=PR.registry_side_rate("X.US"),
                     strategy_id="S-PF")
    run = importlib.import_module("scripts.t2_live_run")
    monkeypatch.setattr(run, "TELEMETRY", t)
    after = run._paper_fills_bps("S-PF", as_of="2026-12-02")
    assert after == pytest.approx([R0 * 1e4] * len(days))
    before = run._paper_fills_bps("S-PF", as_of=days[0])
    assert before == pytest.approx([R0 * 1e4] * (len(days) - 2))   # priced fills only
    assert 0.0 not in before


def test_without_a_rate_source_the_engine_is_unchanged(tmp_path):
    """Twin (R-CL801-1 option T-prime, ledger addendum 1538): a step with no
    `side_rate` charges `cost_side` and writes no cost record, as before."""
    _s, t, r = _run(tmp_path, "twin")
    rows = read_shape(t, "trade")
    assert rows and all("cost" not in x for x in rows)
    assert all(x["shortfall"]["explicit"] == pytest.approx(5.51) for x in rows)
    closes = dict(_cycles())
    assert r["trades"][0]["fill"] == pytest.approx(closes[r["trades"][0]["date"]] * (1 + 5.51 / 1e4))


def test_rebalance_takes_a_zero_charge_only_when_unpriced():
    """T-R1 kept (R-CL801-1 option T-prime, ledger addendum 1538): the
    averaged engine's order refuses a zero charge unless the bar is
    UNPRICED."""
    from adaptive_apex.testing.averaged_position import ExecutionMisuse, rebalance
    with pytest.raises(ExecutionMisuse):
        rebalance(1.0, 0.0, 0.5, 0.0)
    eq, _h, side, _v, qty = rebalance(1.0, 0.0, 0.5, 0.0, unpriced=True)
    assert side == "buy" and eq == pytest.approx(1.0) and qty == pytest.approx(0.5)


def test_the_real_registry_rate_is_half_the_dial_and_size_invariant():
    """I5 (R-CL801-1 option T-prime, ledger addendum 1538): on the real
    registry the side rate is the dial over two, equal at two notionals, and
    a date before any schedule is UNPRICED."""
    from adaptive_apex.testing.cost_dial import resolve_cost_dial
    r = PR.side_rate_on("BTC-USD", "2026-12-02", 90000.0)
    assert r.priced and r.record["status"] == PR.PRICED
    d0 = resolve_cost_dial(instrument="BTC-USD", on="2026-12-02", notional_usd=100.0)
    d1 = resolve_cost_dial(instrument="BTC-USD", on="2026-12-02", notional_usd=10000.0)
    assert d0.dial_bps == d1.dial_bps
    assert r.rate == pytest.approx(d0.dial_bps / 2 / 1e4)
    early = PR.side_rate_on("BTC-USD", "2020-01-01", 9000.0)
    assert early.rate is None and early.record["status"] == PR.UNPRICED


def test_the_runner_hands_each_leg_its_registry_rate_source():
    """Wiring (R-CL801-1 option T-prime item 1, ledger addendum 1538): the T1
    runner steps every leg with the registry's per-bar rate source."""
    import scripts.t1_paper_run as run
    src = open(run.__file__, encoding="utf-8").read()
    assert "side_rate=registry_side_rate(inst)" in src
