"""F12 `ENSEMBLE-STATION` — the station as ruled (ledger addendum 814).

CL-326: one averaged position, charged c/2 * |delta p-bar|. CL-51: the judge
sees the station; the merge reads gross development-span correlation at 0.95;
a merged member's trial count is the clusters its members occupy. The
pre-registration is `research/R-F12-station-build.md` §0; the gate is
`scripts/mc_f12_station.py`. These are the unit pins.
"""

from __future__ import annotations

import inspect
import math
import random

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import spec_ensemble as se
from adaptive_apex.research import station_doors as sd
from adaptive_apex.strategy_testing import kill_criteria as kc
from adaptive_apex.testing import forward_holds as fh


def _series(seed=1, n=900, drift=0.0004, vol=0.012):
    import datetime
    rng = random.Random(seed)
    px, out = 100.0, []
    day0 = datetime.date(2015, 1, 1)
    for i in range(n):
        px *= math.exp(drift + rng.gauss(0.0, vol))
        out.append(((day0 + datetime.timedelta(days=i)).isoformat(), px))
    return out


FAMILY = "ts_momentum"


def _grid():
    return rs.GRIDS[FAMILY][0]


def _positions(series, params):
    return sd.member_positions(series, rs.SINGLE[FAMILY], params, rs.WARMUP)


def _dates_logret(series):
    return ([series[i][0] for i in range(rs.WARMUP, len(series))],
            sd.bar_logrets(series, rs.WARMUP))


# ---- S0: a one-member station IS single_returns --------------------------
@pytest.mark.parametrize("cost", [0.0, 0.0011, 0.016])
def test_a_one_member_station_is_single_returns(cost):
    s = _series()
    dates, lr = _dates_logret(s)
    for params in _grid():
        st = se.ensemble({"m": _positions(s, params)}, dates=dates, logret=lr,
                         cost=cost, omitted={"rest": "one-member twin"})
        ref = rs.single_returns({"X": s}, FAMILY, params, cost)
        assert len(ref) == len(st.net)
        assert max(abs(a - b) for a, b in zip(ref, st.net)) < 1e-12


# ---- S1 / S2: gross identity, net never charged more --------------------
def test_gross_station_equals_the_average_of_gross_streams_and_net_is_never_dearer():
    s = _series(seed=2)
    dates, lr = _dates_logret(s)
    pos = {sd.member_key(p): _positions(s, p) for p in _grid()}
    cost = 0.016
    st = se.ensemble(pos, dates=dates, logret=lr, cost=cost)
    gross_streams = {k: dict(zip(dates, se.ensemble(
        {k: v}, dates=dates, logret=lr, cost=0.0,
        omitted={"x": "twin"}).net)) for k, v in pos.items()}
    net_streams = {k: dict(zip(dates, se.ensemble(
        {k: v}, dates=dates, logret=lr, cost=cost,
        omitted={"x": "twin"}).net)) for k, v in pos.items()}
    g = se.average_streams(gross_streams).returns
    n = se.average_streams(net_streams).returns
    # ~~assert max(abs(st.gross[i] - g[d]) for i, d in enumerate(dates)) < 1e-12~~
    # *(Struck 2026-11-17, F12 / CL-362 RATIFIED, ledger 8e7c4dc9: the station
    # earns the constant mix ln(1 + p(e^r - 1)), which is NOT the average of
    # the members' log streams between 0 and 1. By concavity of the log it is
    # never below that average, so S1 becomes an inequality plus the form.)*
    prev = 0.0
    for i, d in enumerate(dates):
        assert st.gross[i] == se.constant_mix(prev, lr[i])
        assert st.gross[i] >= g[d] - 1e-15
        prev = st.positions[i]
    assert all(st.net[i] >= n[d] - 1e-15 for i, d in enumerate(dates))


def test_two_members_turning_in_opposite_directions_on_one_bar_pay_nothing():
    """The CL-326 mechanism in one bar: a enters as b exits, p-bar is flat."""
    dates = ["d0", "d1", "d2", "d3"]
    lr = [0.0, 0.01, 0.01, 0.01]
    st = se.ensemble({"a": [0, 1, 1, 1], "b": [1, 0, 0, 0]},
                     dates=dates, logret=lr, cost=0.02)
    old = se.average_streams({
        "a": dict(zip(dates, [0.0, -0.01, 0.01, 0.01])),
        "b": dict(zip(dates, [-0.01, 0.01 - 0.01, 0.0, 0.0]))}).returns
    assert st.positions == (0.5, 0.5, 0.5, 0.5)
    # ~~assert st.net[1] == pytest.approx(0.5 * 0.01)~~ *(struck 2026-11-17,
    # F12 / CL-362 RATIFIED, ledger 8e7c4dc9: the half-long bar earns the
    # constant mix; the CL-326 mechanism, no charge on d1, is unchanged)*
    assert st.net[1] == se.constant_mix(0.5, 0.01)       # no charge on d1
    assert st.net[1] > old["d1"]


def test_the_station_has_no_performance_parameter():
    params = set(inspect.signature(se.ensemble).parameters)
    # *(2026-11-17, F12 / CL-361 (a+) RATIFIED, ledger 3070381a:)* `charge`
    # joins the set. It is the cost model (the registry per order, or a rate)
    # and reads no return, rank or score, so it is not a performance knob.
    assert params == {"member_positions", "dates", "logret", "cost", "bets",
                      "weighting", "omitted", "charge"}
    assert se.WEIGHTINGS == ("members", "bets")


def test_the_station_refuses_what_its_rule_forbids():
    with pytest.raises(se.EnsembleMisuse, match="ensemble of nothing"):
        se.ensemble({}, dates=[], logret=[], cost=0.0)
    with pytest.raises(se.EnsembleMisuse, match="pre-picked"):
        se.ensemble({"best": [1, 1]}, dates=["a", "b"], logret=[0, 0], cost=0)
    with pytest.raises(se.EnsembleMisuse, match="partition"):
        se.ensemble({"a": [1], "b": [0]}, dates=["x"], logret=[0.0], cost=0,
                    bets=[("a",)])
    with pytest.raises(se.EnsembleMisuse, match="weighting"):
        se.ensemble({"a": [1], "b": [0]}, dates=["x"], logret=[0.0], cost=0,
                    weighting="by_sharpe")


def test_bet_weighting_gives_a_merged_member_one_share():
    st = se.ensemble({"a": [1], "b": [1], "c": [0]}, dates=["x"],
                     logret=[0.0], cost=0.0, bets=[("a", "b"), ("c",)],
                     weighting="bets")
    assert st.weights == {"a": 0.25, "b": 0.25, "c": 0.5}
    assert st.positions == (0.5,)
    st2 = se.ensemble({"a": [1], "b": [1], "c": [0]}, dates=["x"],
                      logret=[0.0], cost=0.0, bets=[("a", "b"), ("c",)])
    assert st2.positions == (pytest.approx(2 / 3),)


# ---- the merge -----------------------------------------------------------
def _correlated(rng, base, rho, n):
    return [rho * b + math.sqrt(1 - rho * rho) * rng.gauss(0, 1) for b in base]


def test_complete_linkage_never_holds_a_pair_below_the_line_and_single_chains():
    rng = random.Random(3)
    n = 4000
    z = [rng.gauss(0, 1) for _ in range(n)]
    a = z
    b = _correlated(rng, z, 0.97, n)
    c = _correlated(rng, b, 0.97, n)         # a~c about 0.94, below the line
    rho_ac = se._corr(a, c)
    assert rho_ac < se.MERGE_LINE <= min(se._corr(a, b), se._corr(b, c))
    complete = se.merge_members({"a": a, "b": b, "c": c})
    single = se.merge_members({"a": a, "b": b, "c": c}, linkage="single")
    assert single == (("a", "b", "c"),)
    assert len(complete) == 2
    for g in complete:
        for i, x in enumerate(g):
            for y in g[i + 1:]:
                assert se._corr({"a": a, "b": b, "c": c}[x],
                                {"a": a, "b": b, "c": c}[y]) >= se.MERGE_LINE


def test_an_undefined_correlation_merges_nothing():
    assert se.merge_members({"flat": [0.0] * 50, "x": [0.1, -0.1] * 25}) == (
        ("flat",), ("x",))


def test_the_merge_line_is_the_ruled_figure():
    assert se.MERGE_LINE == 0.95


def test_build_reads_the_merge_on_the_development_span_only():
    """S3: perturbing every holdout bar cannot move the bets."""
    s = _series(seed=4, n=1200)
    labels = {d: "x" for d, _ in s}
    a = sd.build(s, rs.SINGLE[FAMILY], _grid(), cost=0.001, labels=labels,
                 warmup=rs.WARMUP)
    cut = rs.WARMUP + a.dev_n
    s2 = s[:cut] + [(d, p * (1.3 if i % 2 else 0.8))
                    for i, (d, p) in enumerate(s[cut:])]
    b = sd.build(s2, rs.SINGLE[FAMILY], _grid(), cost=0.001, labels=labels,
                 warmup=rs.WARMUP)
    assert a.dev_n == b.dev_n
    assert a.station.bets == b.station.bets


def test_a_merged_members_trial_count_is_the_clusters_it_occupies():
    counts = se.bet_trial_counts([("a", "b"), ("c",), ("d", "e")],
                                 {"a": 1, "b": 1, "c": 2, "d": 3, "e": 4})
    assert [n for _, _, n in counts] == [1, 1, 2]
    with pytest.raises(se.EnsembleMisuse, match="no cluster"):
        se.bet_trial_counts([("a", "z")], {"a": 1})


# ---- D0: the exposure curve reproduces the ledger on a 0/1 path ---------
@pytest.mark.parametrize("seed", [5, 6, 7])
def test_the_exposure_curve_is_the_ledger_curve_on_a_zero_one_path(seed):
    s = _series(seed=seed, n=700)
    cost = 0.016
    for params in _grid():
        trades, closes = rs.trades_for({"X": s}, "X", FAMILY, params, cost)
        pos = _positions(s, params)
        exposure = [0.0] * rs.WARMUP + [1.0 if p else 0.0 for p in pos]
        ledger, n1 = kc.build_strategy_curve(trades, closes)
        expo, n2 = kc.build_exposure_curve(exposure, closes, cost)
        assert n1 == n2
        assert max(abs(x - y) for x, y in zip(ledger, expo)) < 1e-12
        r1 = kc.evaluate_kill_criteria(candidate="c", validator_asset="X",
                                       trades=trades, closes=closes)
        r2 = kc.evaluate_kill_criteria_exposure(
            candidate="c", validator_asset="X", exposure=exposure,
            closes=closes, cost=cost)
        assert (r1.kc1_pass, r1.kc2_pass, r1.kc3_evaluated, r1.kc3_pass) == (
            r2.kc1_pass, r2.kc2_pass, r2.kc3_evaluated, r2.kc3_pass)
        assert r1.kc3_episode == r2.kc3_episode


def test_an_exposure_outside_zero_one_is_refused():
    with pytest.raises(ValueError, match="outside"):
        kc.build_exposure_curve([0.0, 1.5], [1.0, 1.0], 0.0)


# ---- D1: a one-member station's door inputs are the point's -------------
def test_a_one_member_stations_turnover_and_hold_are_the_points():
    s = _series(seed=8, n=800)
    params = _grid()[1]
    labels = {d: "x" for d, _ in s}
    b = sd.build(s, rs.SINGLE[FAMILY], [params, _grid()[0]], cost=0.0,
                 labels=labels, warmup=rs.WARMUP)
    key = sd.member_key(params)
    one = sd.StationBuild(**{**b.__dict__, "station": se.ensemble(
        {key: list(b.positions[key])},
        dates=list(b.station.dates), logret=list(b.logret), cost=0.0,
        omitted={"other": "twin"}), "positions": {key: b.positions[key]}})
    pos = b.positions[sd.member_key(params)]
    runs, run, changes, prev = [], 0, 0, 0
    for p in pos:
        if p != prev:
            changes += 1
        prev = p
        if p:
            run += 1
        elif run:
            runs.append(run)
            run = 0
    if run:
        runs.append(run)
    assert sd.round_trips_per_bar(one, len(pos)) == pytest.approx(
        changes / 2 / len(pos))
    runs.sort()
    assert sd.median_hold(one, len(pos)) == runs[(len(runs) - 1) // 2]


def test_the_plateau_minimum_is_the_judges_own():
    import scripts.loop_background as lb
    src = inspect.getsource(lb.judge_survivor)
    assert f"if n >= {sd.PLATEAU_MIN_BARS}]" in src


def test_leave_one_bet_out_fails_when_one_member_carries_the_average():
    dates = [f"d{i:04d}" for i in range(200)]
    lr = [0.01] * 200
    labels = {d: "x" for d in dates}
    # "good" is long and earns; "bad" and "worse" are never long — but the
    # cost of nothing is nothing, so make the lone carrier's removal negative
    good = [1] * 200
    churn = [i % 2 for i in range(200)]          # trades every bar
    b = sd.StationBuild(
        station=se.ensemble({"good": good, "churn": churn}, dates=dates,
                            logret=lr, cost=0.05),
        dated=(), dated_gross=(), dev_n=150,
        positions={"good": tuple(good), "churn": tuple(churn)},
        member_gross={}, warmup=0, weighting="members",
        logret=tuple(lr), single_linkage_bets=())
    r = sd.leave_one_bet_out(b, labels=labels)
    assert r.passed is False and "without good" in r.reason


def test_a_one_bet_station_has_no_plateau_neighbour():
    dates = ["a", "b"]
    b = sd.StationBuild(
        station=se.ensemble({"x": [1, 1], "y": [1, 1]}, dates=dates,
                            logret=[0.0, 0.0], cost=0.0, bets=[("x", "y")]),
        dated=(), dated_gross=(), dev_n=1, positions={"x": (1, 1), "y": (1, 1)},
        member_gross={}, warmup=0, weighting="members", logret=(0.0, 0.0),
        single_linkage_bets=())
    r = sd.leave_one_bet_out(b, labels={"a": 1, "b": 1})
    assert r.passed is None and "fewer than two" in r.reason


# ---- G1: the judged object reaches the intake ---------------------------
def test_a_station_pass_waits_on_averaged_trading_and_a_point_pass_does_not(tmp_path, monkeypatch):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "void_evidence.yaml").write_text("void: []\n",
                                                           encoding="utf-8")
    row = {"strategy_id": "S-1", "instrument": "NO-SUCH.X",
           "judged_object": {"kind": "station"}}
    why = fh.hold_reason(row, root=str(tmp_path), void=set())
    assert why and fh.AVERAGED_HOLD in why
    class _Screened:
        testing_held, testing_allowed, status, source = False, True, "PASS", "stub"
    monkeypatch.setattr(fh, "screening_of", lambda *a, **k: _Screened())
    point = {**row, "judged_object": {"kind": "candidate", "params": {}}}
    why2 = fh.hold_reason(point, root=str(tmp_path), void=set())
    assert not why2 or fh.AVERAGED_HOLD not in why2


def test_the_loop_judges_the_station_and_a_direct_caller_gets_the_point():
    import scripts.loop_background as lb
    assert lb.JUDGED_OBJECT == "station"
    assert inspect.signature(lb.judge_survivor).parameters[
        "judged_object"].default == "candidate"
    src = inspect.getsource(lb.run_cell_pipeline)
    assert "judged_object=JUDGED_OBJECT" in src
