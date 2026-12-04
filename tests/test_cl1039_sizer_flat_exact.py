"""F101 / CL-1039: the T2 sizer's deployed flat is replayed INTO each fill's
charge, never subtracted from a step afterwards.

Research and pre-registration: research/R-CL1039-sizer-flat-cross-term.md;
gate scripts/mc_cl1039_flat_replay.py. The reference everywhere is the REAL
engine (`t1_paper.step_paper`) charging each fill rate + flat: the path a fill
that paid both would have made. Measured on the live stores 2026-12-04, the
additive netting it replaces missed that path by up to 4.80 bps a step.
"""

import json

import pytest

from adaptive_apex.testing import paper_rate as PR
from adaptive_apex.testing.evidence_sizing import (
    EnvelopeMisuse, evidence_sizing, fixed_fee_series, net_of_fixed_fees)
from adaptive_apex.testing.t1_paper import step_paper
from adaptive_apex.testing.telemetry_store import read_shape

RATE = 12.0 / 1e4          # a side, a priori (a live dial's order)
FLAT = 150.0 / 1e4         # a side, derived from data: live flats run to 165 bps
JUDGE = "2026-12-04"


def _series(prices):
    from datetime import date, timedelta
    d0 = date(2024, 1, 1)
    return [(str(d0 + timedelta(days=i)), p) for i, p in enumerate(prices)]


def _cycles(scale=1.0):
    px = [100 + (i % 5) * 0.1 for i in range(260)]
    px += [101 + i for i in range(15)] + [80.0] * 10
    px += [80 + (i % 5) * 0.1 for i in range(30)]
    px += [81 + i for i in range(15)] + [60.0] * 10
    return _series([p * scale for p in px])


def _priced(rate):
    def side_rate(day, price):
        return PR.SideRate(rate, {"status": PR.PRICED, "on": str(day)[:10]})
    return side_rate


def _registry_model(monkeypatch):
    def side_rate_on(instrument, day, price, *, known_by=None, registry=None):
        return PR.SideRate(RATE, {"status": PR.PRICED, "instrument": instrument,
                                  "on": str(day)[:10], "side_bps": RATE * 1e4})
    monkeypatch.setattr(PR, "side_rate_on", side_rate_on)


def _run(tmp_path, name, rate, legs=(("S-1039|X.US", 1.0),)):
    s, t = tmp_path / f"{name}_s.jsonl", tmp_path / f"{name}_t.jsonl"
    for key, scale in legs:
        step_paper(s, t, strategy_id=key, family="breakout",
                   instrument=key.split("|")[1], params={"N": 20, "M": 10},
                   cost_side=5.51 / 1e4, start_after="2000-01-01",
                   series=_cycles(scale), side_rate=_priced(rate))
    return s, t


def _rows(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _rets(path):
    eq = [e for _, e in path]
    return [b / a - 1 for a, b in zip(eq, eq[1:]) if a > 0]


def _engine_path(tmp_path, name, rate, legs=(("S-1039|X.US", 1.0),)):
    from adaptive_apex.testing.forward_exposure import bar_path
    s, _t = _run(tmp_path, name, rate, legs)
    return bar_path(_rows(s), "S-1039")


def test_the_restated_path_with_the_flat_is_the_engine_at_rate_plus_flat(tmp_path, monkeypatch):
    """PLANT (I1). The sizer's path, replayed from a store charged the rate
    alone with the deployed flat added to each fill's charge, equals the
    engine's own path at rate + flat on every bar to 1e-9: entries and exits,
    the cross term g x flat and the flat^2 term included."""
    _registry_model(monkeypatch)
    s, t = _run(tmp_path, "store", RATE)
    assert len(read_shape(t, "trade")) >= 4
    got = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-1039",
                               judge_day=JUDGE, flat_per_side=FLAT)
    want = _engine_path(tmp_path, "ref", RATE + FLAT)
    assert isinstance(got, list) and len(got) == len(want)
    for (d1, a), (d2, b) in zip(got, want):
        assert d1 == d2 and abs(a - b) <= 1e-9


def test_the_additive_netting_it_replaces_misses_that_engine_path(tmp_path, monkeypatch):
    """GREEN on HEAD and after: the fault, stated as a fact about HEAD's
    route. The rate-restated path less `fixed_fee_series` misses the engine
    at rate + flat by more than 0.5 bps a step at a 150 bps flat, which is
    why T2 no longer subtracts it (CL-801's a-priori sizer tolerance)."""
    _registry_model(monkeypatch)
    s, t = _run(tmp_path, "store", RATE)
    trades = read_shape(t, "trade")
    path = PR.restated_bar_path(_rows(s), trades, "S-1039", judge_day=JUDGE)
    eq = [e for _, e in path]
    fees = fixed_fee_series([d for d, _ in path], [r["decided_on"] for r in trades],
                            flat_per_side=FLAT)
    fees = [f for (a, _b), f in zip(zip(eq, eq[1:]), fees) if a > 0]
    additive = net_of_fixed_fees(_rets(path), fees)
    exact = _rets(_engine_path(tmp_path, "ref", RATE + FLAT))
    assert max(abs(a - b) for a, b in zip(additive, exact)) > 0.5 / 1e4


def test_a_two_leg_strategy_is_exact_per_leg_before_the_legs_combine(tmp_path, monkeypatch):
    """PLANT (G3). Each leg is replayed with the flat on its own equity, then
    the legs combine by the one rule: the combined path equals the engine's
    two legs at rate + flat combined, where a 1/n_legs share of the aggregate
    return could not be once the legs' equities part."""
    _registry_model(monkeypatch)
    legs = (("S-1039|X.US", 1.0), ("S-1039|Y.US", 3.0))
    s, t = _run(tmp_path, "store2", RATE, legs)
    got = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-1039",
                               judge_day=JUDGE, flat_per_side=FLAT)
    want = _engine_path(tmp_path, "ref2", RATE + FLAT, legs)
    assert len(got) == len(want)
    for (_d1, a), (_d2, b) in zip(got, want):
        assert abs(a - b) <= 1e-9


def test_the_twin_without_a_flat_is_the_rate_replay_unchanged(tmp_path, monkeypatch):
    """TWIN, GREEN on HEAD and after: called as T2 called it before this
    build (no flat), the replay is the engine at the rate alone."""
    _registry_model(monkeypatch)
    s, t = _run(tmp_path, "store", RATE)
    got = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-1039", judge_day=JUDGE)
    want = _engine_path(tmp_path, "ref", RATE)
    for (_d1, a), (_d2, b) in zip(got, want):
        assert abs(a - b) <= 1e-9


def test_a_zero_flat_is_bit_for_bit_the_path_without_one(tmp_path, monkeypatch):
    """A flat of 0.0 (HOLD-BTC-USD.CC-1d's dial today) changes nothing."""
    _registry_model(monkeypatch)
    s, t = _run(tmp_path, "store", RATE)
    a = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-1039", judge_day=JUDGE)
    b = PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-1039",
                             judge_day=JUDGE, flat_per_side=0.0)
    assert a == b


@pytest.mark.parametrize("bad", [-1e-4, float("nan"), float("inf")])
def test_a_negative_or_non_finite_flat_is_refused(tmp_path, monkeypatch, bad):
    _registry_model(monkeypatch)
    s, t = _run(tmp_path, "store", RATE)
    with pytest.raises(ValueError):
        PR.restated_bar_path(_rows(s), read_shape(t, "trade"), "S-1039",
                             judge_day=JUDGE, flat_per_side=bad)


def test_fees_already_in_the_path_are_recorded_and_not_netted_again():
    """PLANT (pre-mortem 1 and 3). With `fees_in_path`, every statistic is
    the returns' own (the flat is not subtracted a second time) and the
    record still says what fee the path carries, over how many fill steps."""
    rets = [0.004, -0.002, 0.003, 0.001] * 10
    fees = [0.0] * len(rets)
    fees[3], fees[17] = 0.015, 0.015
    plain = evidence_sizing(rets)
    rec = evidence_sizing(rets, fixed_fees=fees, fees_in_path=True)
    assert rec.status == plain.status and rec.sized_fraction == plain.sized_fraction
    assert rec.netted_steps == 2 and rec.netted_total == pytest.approx(0.03)
    assert "IN the path" in rec.netted_basis and "CL-1039" in rec.netted_basis
    with pytest.raises(EnvelopeMisuse):
        evidence_sizing(rets, fees_in_path=True)


def test_t2_replays_the_flat_and_does_not_net_it_again():
    """PLANT (the wiring). T2's sizer hands the deployed flat to the replay
    and tells the sizer the fee is already in the path; it still writes the
    flat as a number for `HC.cost.fixed_fee_parity` (pre-mortem 2)."""
    import pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "t2_live_run.py"
    src = p.read_text(encoding="utf-8")
    body = src[src.index("def _budget_for"):]
    body = body[:body.index("\ndef ", 1)]
    assert "flat_per_side=_flat" in body
    assert "fees_in_path=fixed_fees is not None" in body
    assert 'rec["fixed_fee_per_side_bps"]' in body
