"""F102 (fault CL-348): the forward stage trades the averaged position.

Pre-registration `research/R-F102-forward-averaged-trading.md` §0; the gate on
real cells is `scripts/mc_f102_averaged_trading.py`. These tests run on a
seeded synthetic series, so they need no cache.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import random

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import held_book as hb
from adaptive_apex.research import forward_edge_check as fec
from adaptive_apex.research import station_doors as sd
from adaptive_apex.testing import averaged_position as ap
from adaptive_apex.testing import forward_holds as fh
from adaptive_apex.testing import framework_deployment as fd
from adaptive_apex.testing import intake
from adaptive_apex.testing import t0_parity as t0
from adaptive_apex.testing import t1_paper as t1

FAMILY = "ma_cross"
SIDE = 0.004


def _series(n=1100, seed=11):
    rng = random.Random(seed)
    d0, px, out = dt.date(2020, 1, 1), 100.0, []
    for i in range(n):
        px *= math.exp(rng.gauss(0.0003, 0.015))
        out.append(((d0 + dt.timedelta(days=i)).isoformat(), px))
    return out


SERIES = _series()


def _station():
    grid = rs.GRIDS[FAMILY][0]
    labels = {d: "calm" for d, _ in SERIES}
    b = sd.build(SERIES, rs.SINGLE[FAMILY], grid, cost=2 * SIDE, labels=labels,
                 warmup=rs.WARMUP)
    return b, b.station.record()


B, RECORD = _station()
SPEC = ap.station_spec(FAMILY, RECORD)


# ------------------------------------------------------------- the kernel
def test_a_full_entry_and_exit_are_the_zero_one_engines_arithmetic():
    eq, h, side, v, q = ap.rebalance(1.0, 0.0, 1.0, SIDE)
    assert side == "buy" and q == 1.0 and h == eq
    assert eq == pytest.approx(1.0 / (1.0 + SIDE), rel=1e-15)
    eq2, h2, side2, _, q2 = ap.rebalance(eq, eq, 0.0, SIDE)
    assert side2 == "sell" and q2 == 1.0 and h2 == 0.0
    assert eq2 == pytest.approx(eq * (1 - SIDE), rel=1e-15)


def test_a_partial_order_lands_on_its_target_after_its_own_cost():
    for start_w, target in ((0.0, 0.4), (0.6, 0.2), (0.2, 0.8), (1.0, 0.6)):
        E, H = 1.3, 1.3 * start_w
        e2, h2, _, v, q = ap.rebalance(E, H, target, SIDE)
        assert h2 / e2 == pytest.approx(target, abs=1e-12)
        assert e2 == pytest.approx(E - SIDE * v, rel=1e-15)
        assert q == round(abs(target - start_w), 12)


def test_the_kernel_refuses_a_free_fill_and_an_impossible_book():
    for bad in (dict(cost_side=0.0), dict(cost_side=-1e-4)):
        with pytest.raises(ap.ExecutionMisuse):
            ap.rebalance(1.0, 0.0, 0.5, **bad)
    with pytest.raises(ap.ExecutionMisuse):
        ap.rebalance(1.0, 0.0, 1.2, SIDE)
    with pytest.raises(ap.ExecutionMisuse):
        ap.rebalance(1.0, 1.5, 0.5, SIDE)


def test_no_family_grid_has_a_parameter_named_like_the_station_key():
    for fam, (grid, cand) in rs.GRIDS.items():
        for p in list(grid) + [cand]:
            assert ap.STATION_KEY not in p, fam


# ------------------------------------------------------------- the spec
def test_the_spec_reproduces_every_member_from_the_grid():
    st = SPEC[ap.STATION_KEY]
    assert st["members"] == sorted(sd.member_key(p) for p in rs.GRIDS[FAMILY][0])
    assert [sd.member_key(p) for p in st["member_params"]] == st["members"]
    assert st["weighting"] == RECORD["weighting"]


@pytest.mark.parametrize("mutate", [
    lambda r: {**r, "members": r["members"][1:]},
    lambda r: {**r, "members": r["members"] + ["N=999"]},
    lambda r: {**r, "omitted": [["N=50", "no series"]]},
    lambda r: {**r, "weighting": "best"},
    lambda r: {**r, "bets": r["bets"][1:]},
    lambda r: {**r, "kind": "candidate"},
])
def test_a_station_the_grid_cannot_reproduce_is_refused_by_name(mutate):
    with pytest.raises(ap.StationUnreproducible):
        ap.station_spec(FAMILY, mutate(RECORD))


def test_the_path_is_the_judged_station_bar_for_bar():
    path = ap.position_path(FAMILY, SPEC, SERIES)
    assert [path[d] for d in B.station.dates] == list(B.station.positions)
    assert any(0.0 < p < 1.0 for p in path.values())


def test_a_point_path_is_its_zero_one_signal_as_a_float():
    cand = rs.GRIDS[FAMILY][1]
    path = ap.position_path(FAMILY, cand, SERIES)
    sig = t0._rule_signals(FAMILY, cand, SERIES)
    assert path == {d: float(s) for d, s in sig.items()}


def test_forward_params_answers_each_kind():
    assert ap.forward_params({"family": FAMILY}) is rs.GRIDS[FAMILY][1]
    assert ap.forward_params({"family": "buy_and_hold"}) == {}
    assert ap.forward_params({"family": FAMILY, "judged_object": RECORD}) == SPEC
    assert ap.forward_params({"family": FAMILY, "judged_object":
                              {"kind": "candidate", "params": {}}}) is rs.GRIDS[FAMILY][1]


# ------------------------------------------------------------- T0
def test_rule_signals_refuses_a_station_spec_rather_than_round_it():
    with pytest.raises(t0.ParityDefect):
        t0._rule_signals(FAMILY, SPEC, SERIES)


def test_t0_records_p_bar_and_refuses_a_drifted_member_set(tmp_path):
    par, frz = tmp_path / "p.jsonl", tmp_path / "f.jsonl"
    r1 = t0.run_parity(par, frz, strategy_id="S", family=FAMILY, instrument="I",
                       params=SPEC, spec_hash="h", series=SERIES[:-5])
    assert r1["signal"] == B.station.positions[-6]
    r2 = t0.run_parity(par, frz, strategy_id="S", family=FAMILY, instrument="I",
                       params=SPEC, spec_hash="h", series=SERIES)
    assert r2["verdict"] == "PARITY_OK" and not r2["flips"]
    drifted = json.loads(json.dumps(SPEC))
    drifted[ap.STATION_KEY]["member_params"][0]["N"] = 51
    with pytest.raises(t0.ParityDefect):
        t0.run_parity(par, frz, strategy_id="S", family=FAMILY, instrument="I",
                      params=drifted, spec_hash="h", series=SERIES)


def test_a_restated_p_bar_is_a_flip(tmp_path):
    par, frz = tmp_path / "p.jsonl", tmp_path / "f.jsonl"
    t0.run_parity(par, frz, strategy_id="S", family=FAMILY, instrument="I",
                  params=SPEC, spec_hash="h", series=SERIES)
    restated = SERIES[:-3] + [(d, p * 1.4) for d, p in SERIES[-3:]]
    # the recorded newest signal is compared against its recomputation; a
    # vendor move large enough to move one member moves p-bar, and is filed
    r = t0.run_parity(par, frz, strategy_id="S", family=FAMILY, instrument="I",
                      params=SPEC, spec_hash="h", series=restated)
    moved = ap.station_positions(FAMILY, SPEC, restated)
    flipped = [d for d, _ in SERIES[-3:] if moved[d] != dict(zip(
        B.station.dates, B.station.positions))[d]]
    # only the newest bar was RECORDED; it is a flip exactly when it moved
    want = "DEFECT_DATA_REVISION" if SERIES[-1][0] in flipped else "PARITY_OK"
    assert r["verdict"] == want


# ------------------------------------------------------------- T1
def _run(fn, tmp_path, tag, params, start):
    return fn(tmp_path / f"s{tag}", tmp_path / f"t{tag}", strategy_id="X",
              family=FAMILY, instrument="I", params=params, series=SERIES,
              cost_side=SIDE, start_after=start)


def test_on_a_zero_one_path_the_averaged_engine_is_step_paper(tmp_path):
    start = SERIES[rs.WARMUP + 1][0]
    a = _run(t1.step_paper, tmp_path, 1, rs.GRIDS[FAMILY][1], start)
    b = _run(t1.step_paper_averaged, tmp_path, 2, rs.GRIDS[FAMILY][1], start)
    assert [t["date"] for t in a["trades"]] == [t["date"] for t in b["trades"]]
    assert all(t["qty"] == 1.0 for t in b["trades"])
    for (d1, e1), (d2, e2) in zip(a["bar_equity"], b["bar_equity"]):
        assert d1 == d2 and e2 == pytest.approx(e1, rel=1e-12)
    assert a["held"] == b["held"] and len(a["bar_equity"]) == len(b["bar_equity"])


def test_the_station_engine_trades_only_when_p_bar_changes(tmp_path):
    start = SERIES[rs.WARMUP][0]
    r = _run(t1.step_paper_averaged, tmp_path, 3, SPEC, start)
    pbar = list(B.station.positions)
    # a decision at bar i (from the first bar after admission) is an order at
    # bar i + 1 exactly when it differs from the target the book HOLDS; the
    # last bar's decision is still pending
    booked, orders = 0.0, 0
    for i in range(1, len(pbar) - 1):
        if pbar[i] != booked:
            orders += 1
            booked = pbar[i]
    assert len(r["trades"]) == orders
    assert any(0 < t["qty"] < 1 for t in r["trades"])
    tele = [json.loads(l) for l in (tmp_path / "t3").read_text().splitlines()]
    assert all(row["fills"][0]["qty"] == t["qty"]
               for row, t in zip(tele, r["trades"]))
    px = dict(SERIES)
    for t in r["trades"]:
        want = px[t["date"]] * (1 + SIDE if t["side"] == "buy" else 1 - SIDE)
        assert t["fill"] == pytest.approx(want, rel=1e-15)
    assert r["object"] == "station" and 0.0 <= r["position"] <= 1.0
    assert r["target"] in pbar


def test_the_station_engine_is_idempotent_and_resumes(tmp_path):
    cut = SERIES[:-40]
    start = SERIES[rs.WARMUP][0]
    whole = _run(t1.step_paper_averaged, tmp_path, 4, SPEC, start)
    st, te = tmp_path / "s5", tmp_path / "t5"
    t1.step_paper_averaged(st, te, strategy_id="X", family=FAMILY, instrument="I",
                           params=SPEC, series=cut, cost_side=SIDE, start_after=start)
    again = t1.step_paper_averaged(st, te, strategy_id="X", family=FAMILY,
                                   instrument="I", params=SPEC, series=SERIES,
                                   cost_side=SIDE, start_after=start)
    assert again["equity"] == pytest.approx(whole["equity"], rel=1e-12)
    rerun = t1.step_paper_averaged(st, te, strategy_id="X", family=FAMILY,
                                   instrument="I", params=SPEC, series=SERIES,
                                   cost_side=SIDE, start_after=start)
    assert rerun["bars_this_step"] == 0 and rerun["trades_this_step"] == 0


def test_the_averaged_engine_refuses_what_step_paper_refuses(tmp_path):
    with pytest.raises(t1.PaperMisuse):
        _run(t1.step_paper_averaged, tmp_path, 6, SPEC, "")
    with pytest.raises(t1.PaperMisuse):
        t1.step_paper_averaged(tmp_path / "s", tmp_path / "t", strategy_id="X",
                               family=FAMILY, instrument="I", params=SPEC,
                               series=SERIES, cost_side=0.0, start_after="2020-01-01")


# ------------------------------------------------------------- intake / holds
def _strategy(obj=None):
    return intake.VerifiedStrategy(
        strategy_id="S-1", family=FAMILY, instrument="I", spec_hash="h",
        scorecard_status="passed", verified_on="2026-10-22", source_batch="B",
        judged_object=obj)


def test_a_point_row_is_written_without_the_new_key(tmp_path):
    reg = tmp_path / "r.jsonl"
    intake.admit(reg, _strategy())
    row = json.loads(reg.read_text().splitlines()[0])
    assert "judged_object" not in row


def test_a_station_row_carries_its_judged_object(tmp_path):
    reg = tmp_path / "r.jsonl"
    intake.admit(reg, _strategy(RECORD))
    row = json.loads(reg.read_text().splitlines()[0])
    assert row["judged_object"] == RECORD
    assert ap.is_station(ap.forward_params(row))


def test_a_reproducible_station_is_not_held_and_an_unreproducible_one_is(tmp_path, monkeypatch):
    class _Screened:
        testing_held, testing_allowed, status, source = False, True, "PASS", "stub"
    monkeypatch.setattr(fh, "screening_of", lambda *a, **k: _Screened())
    row = {"strategy_id": "S-1", "family": FAMILY, "instrument": "I",
           "judged_object": RECORD}
    assert fh.hold_reason(row, root=str(tmp_path), void=set()) is None
    bad = {**row, "judged_object": {**RECORD, "members": RECORD["members"][1:]}}
    why = fh.hold_reason(bad, root=str(tmp_path), void=set())
    assert why and fh.AVERAGED_HOLD in why and "cannot be reproduced" in why


# ------------------------------------------------------------- T2 restatement
DIAL = {"dial_at_deployed": {"per_fill_restatement_bps": 3.0,
                             "flat_round_trip_bps": 4.0,
                             "impact_round_trip_bps": 2.0}}


def test_a_full_order_is_restated_exactly_as_before():
    assert fd.restate([10.0, 7.0], DIAL) == [13.0, 10.0]
    assert fd.restate([10.0, 7.0], DIAL, [1.0, 1.0]) == [13.0, 10.0]


def test_a_partial_order_pays_the_flat_fee_at_its_own_size():
    assert fd.restate([10.0, 10.0], DIAL, [0.2, 0.5]) == [13.0 + 8.0, 13.0 + 2.0]
    for bad in (0.0, -0.1, 1.2):
        with pytest.raises(ValueError):
            fd.partial_flat_excess_bps(2.0, bad)


def test_the_forward_intake_adds_the_mean_partial_excess_only():
    from adaptive_apex.testing import forward_intake as fi
    full = [{"fills": [{"qty": 1.0}], "shortfall": {"explicit": 5.0}}] * 3
    part = [{"fills": [{"qty": 0.2}], "shortfall": {"explicit": 5.0}},
            {"fills": [{"qty": 1.0}], "shortfall": {"explicit": 5.0}}]
    assert fi._partial_excess(full, 2.0) == 0.0
    assert fi._partial_excess(part, 2.0) == pytest.approx(4.0)


# ------------------------------------------------------------- the replays
def test_held_book_replays_a_station_as_p_bar():
    r1, e1 = hb.replay_daily_returns(FAMILY, SPEC, SERIES, SIDE)
    r2, e2 = ap.replay_equity(ap.position_path(FAMILY, SPEC, SERIES), SERIES, SIDE)
    assert r1 == r2 and e1 == e2
    rp, _ = hb.replay_daily_returns(FAMILY, rs.GRIDS[FAMILY][1], SERIES, SIDE)
    assert rp != r1


def test_the_edge_check_keeps_a_fraction_and_a_point_keeps_its_bit():
    sig = {SERIES[1][0]: 0.4, SERIES[2][0]: 0.0}
    held = fec.positions(sig, SERIES[:4])
    assert held[SERIES[2][0]] == 0.4 and held[SERIES[3][0]] == 0.0
    held2 = fec.positions({SERIES[1][0]: 1}, SERIES[:3])
    assert held2[SERIES[2][0]] == 1 and isinstance(held2[SERIES[2][0]], int)


def test_the_metrics_walk_measures_a_station_by_episodes():
    import scripts.measure_strategy_metrics as msm
    eq, maxdd, closed, wins, gw, gl, curve, sr, ur = msm._station_walk(
        FAMILY, SPEC, SERIES, SIDE)
    path = ap.position_path(FAMILY, SPEC, SERIES)
    vals = [path[d] for d, _ in SERIES if d in path]
    exits = sum(1 for i in range(1, len(vals)) if vals[i] == 0 and vals[i - 1] > 0)
    assert len(closed) == exits and len(curve) == len(SERIES)
    _, final = ap.replay_equity(path, SERIES, SIDE)
    assert eq == pytest.approx(final, rel=1e-9)


def test_t0_rebase_keeps_a_fraction_and_an_int():
    import scripts.t0_rebase as rb
    assert rb._signal("1") == 1 and isinstance(rb._signal("1"), int)
    assert rb._signal("0.4") == 0.4


def test_maturity_counts_full_unit_fills_and_a_zero_one_count_is_unchanged():
    from adaptive_apex.prospecting import boundary_learning as bl
    part = [{"shape": "trade", "strategy_id": "S", "fills": [{"qty": 0.2}]}] * 30
    full = [{"shape": "trade", "strategy_id": "T", "fills": [{"px": 1.0, "qty": 1.0}]}] * 30
    _, rep = bl.matured_outcomes(telemetry=part + full, state=[],
                                 handoffs={"S": "p", "T": "p"})
    assert "6 fills" in rep["immature_sample"]["S"]
    assert "30 fills" in rep["immature_sample"]["T"]
