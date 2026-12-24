"""F305 / CL-1314 — the champion-challenger comparison (testing/champion_challenger.py) and its record on the T2
station's status (scripts/t2_live_run.py `_champion_challenger`).

RED plants (the fault, written before the build and run on its base): no module compares an incumbent with a
challenger over the same days, and the T2 status carries no such record. GREEN twins: the same paths, healthy.
"""
from __future__ import annotations

import importlib.util
import math
import pathlib
import random

import pytest

from adaptive_apex.testing import champion_challenger as cc

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _t2():
    spec = importlib.util.spec_from_file_location("t2_live_run_cl1314", ROOT / "scripts" / "t2_live_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _legs(n, *, sr_a, sr_b, rho, seed, vol=0.01):
    rng = random.Random(seed)
    a, b = [], []
    for _ in range(n):
        z1 = rng.gauss(0, 1)
        z2 = rho * z1 + math.sqrt(1 - rho * rho) * rng.gauss(0, 1)
        a.append(vol * (sr_a + z1))
        b.append(vol * (sr_b + z2))
    days = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]
    return dict(zip(days, a)), dict(zip(days, b))


def _leg(sid, rets, stage="paper"):
    return {"strategy_id": sid, "stage": stage, "returns": rets}


# --- RED plants: the fault -------------------------------------------------------------------------------------

def test_plant_a_challenger_with_a_real_lead_is_found_on_the_same_days():
    """The fault: nothing compares two strategies over the same days. A challenger whose per-day Sharpe is
    0.3 above a highly correlated incumbent's is found AHEAD at the horizon."""
    a, b = _legs(cc.HORIZON_DAYS, sr_a=0.0, sr_b=0.3, rho=0.9, seed=7)
    rec = cc.compare(_leg("I", a), _leg("C", b))
    assert rec["verdict"] == "CHALLENGER_AHEAD"
    assert rec["paired_days"] == cc.HORIZON_DAYS
    assert rec["test"]["lower_95"] > 0


def test_plant_the_t2_status_carries_a_champion_challenger_record(tmp_path):
    """The fault: the T2 station pilots each strategy alone and records no comparison. Its helper pairs an
    incumbent with the other strategy on its instrument."""
    t2 = _t2()
    reg = [{"strategy_id": "S1", "instrument": "AMD.US"}, {"strategy_id": "S2", "instrument": "AMD.US"},
           {"strategy_id": "S3", "instrument": "WM.US"}]
    status = {"S1": {"state": "READY_AWAITING_LIVE_FLAG"}, "S2": {"state": "REFUSED"}, "S3": {"state": "REFUSED"}}
    t1 = [{"strategy_id": "S1", "bar_equity": [["2026-12-01", 1.0], ["2026-12-02", 1.01]]},
          {"strategy_id": "S2", "bar_equity": [["2026-12-01", 1.0], ["2026-12-02", 0.99]]}]
    rec = t2._champion_challenger(reg, status, [], t1)
    assert rec["incumbents"] == ["S1"]
    assert [(p["incumbent"], p["challenger"]) for p in rec["pairs"]] == [("S1", "S2")]
    assert rec["live_leg"] == cc.LIVE_LEG_ABSENT


# --- GREEN twins and the mechanism -----------------------------------------------------------------------------

def test_twin_equal_strategies_are_undecided_not_ahead():
    a, b = _legs(cc.HORIZON_DAYS, sr_a=0.05, sr_b=0.05, rho=0.9, seed=11)
    rec = cc.compare(_leg("I", a), _leg("C", b))
    assert rec["verdict"] == "UNDECIDED"


def test_twin_t2_helper_records_no_incumbent_and_says_why():
    rec = _t2()._champion_challenger([{"strategy_id": "S1", "instrument": "X"}], {"S1": {"state": "REFUSED"}},
                                      [], [])
    assert rec["incumbents"] == [] and rec["pairs"] == []
    assert "no incumbent" in rec["why"]


def test_t2_helper_counts_a_live_fill_as_an_incumbent():
    rec = _t2()._champion_challenger(
        [{"strategy_id": "S1", "instrument": "X"}, {"strategy_id": "S2", "instrument": "X"}],
        {}, [{"strategy_id": "S2", "fill": {"px": 1.0}}, {"strategy_id": "S1", "fill": None}], [])
    assert rec["incumbents"] == ["S2"]


def test_t2_helper_fails_open_and_says_so():
    rec = _t2()._champion_challenger(None, {"S1": {"state": "READY_AWAITING_LIVE_FLAG"}}, [], [])
    assert "error" in rec


def test_incumbent_ahead_is_the_mirror():
    a, b = _legs(cc.HORIZON_DAYS, sr_a=0.3, sr_b=0.0, rho=0.9, seed=7)
    assert cc.compare(_leg("I", a), _leg("C", b))["verdict"] == "INCUMBENT_AHEAD"


def test_a_live_leg_against_a_paper_leg_carries_no_verdict():
    a, b = _legs(cc.HORIZON_DAYS, sr_a=0.0, sr_b=0.5, rho=0.9, seed=3)
    rec = cc.compare(_leg("I", a, "live"), _leg("C", b, "paper"))
    assert rec["verdict"] == "MIXED_STAGE" and "test" not in rec


def test_an_unknown_stage_is_refused():
    with pytest.raises(cc.ComparisonMisuse):
        cc.compare(_leg("I", {}, "backtest"), _leg("C", {}))


def test_before_the_horizon_the_read_is_interim_with_its_interval():
    a, b = _legs(40, sr_a=0.0, sr_b=0.5, rho=0.9, seed=3)
    rec = cc.compare(_leg("I", a), _leg("C", b))
    assert rec["verdict"] == "INTERIM" and "test" in rec
    assert rec["window"]["n"] == 40


def test_the_verdict_is_fixed_on_the_first_horizon_days():
    """Days after the horizon never move the verdict: the window is the FIRST HORIZON_DAYS paired days."""
    a, b = _legs(cc.HORIZON_DAYS + 80, sr_a=0.0, sr_b=0.3, rho=0.9, seed=7)
    first = dict(list(a.items())[:cc.HORIZON_DAYS]), dict(list(b.items())[:cc.HORIZON_DAYS])
    r_all = cc.compare(_leg("I", a), _leg("C", b))
    r_first = cc.compare(_leg("I", first[0]), _leg("C", first[1]))
    assert r_all["window"] == r_first["window"]
    assert r_all["test"] == r_first["test"] and r_all["verdict"] == r_first["verdict"]


def test_only_days_both_legs_ran_are_paired():
    a = {"2026-01-01": 0.01, "2026-01-02": 0.02, "2026-01-03": -0.01, "2026-01-05": 0.0}
    b = {"2026-01-02": 0.01, "2026-01-03": 0.00, "2026-01-04": 0.03, "2026-01-05": 0.02}
    rec = cc.compare(_leg("I", a), _leg("C", b), horizon_days=3)
    assert rec["paired_days"] == 3 and rec["window"] == {"from": "2026-01-02", "to": "2026-01-05", "n": 3}


def test_no_shared_day_is_no_overlap():
    rec = cc.compare(_leg("I", {"2026-01-01": 0.01}), _leg("C", {"2026-01-02": 0.01}))
    assert rec["verdict"] == "NO_OVERLAP"


def test_a_flat_leg_is_degenerate_not_a_verdict():
    a = {f"2026-01-{d:02d}": 0.0 for d in range(1, 28)}
    b = {k: 0.01 * (i % 3 - 1) for i, k in enumerate(a)}
    rec = cc.compare(_leg("I", a), _leg("C", b), horizon_days=20)
    assert rec["verdict"] == "DEGENERATE"


def test_pairing_narrows_the_interval_for_correlated_legs():
    a, b = _legs(cc.HORIZON_DAYS, sr_a=0.0, sr_b=0.1, rho=0.95, seed=5)
    xa, xb = list(a.values()), list(b.values())
    paired = cc.sharpe_difference(xa, xb)
    unpaired = cc.sharpe_difference(xa, xb, paired=False)
    assert paired["difference"] == unpaired["difference"]
    assert paired["se"] < 0.5 * unpaired["se"]


def test_the_delta_method_matches_the_iid_variance_of_one_sharpe_ratio():
    """Against a leg of zeros-mean noise vs. a constant-shifted copy, the HAC SE on an iid leg is close to
    Lo (2002)'s iid sqrt((1 + SR^2/2) / n) for each leg when the legs are independent."""
    rng = random.Random(2)
    n = 4000
    a = [0.01 * rng.gauss(0.05, 1) for _ in range(n)]
    b = [0.01 * rng.gauss(0.05, 1) for _ in range(n)]
    t = cc.sharpe_difference(a, b)
    iid = math.sqrt(2 * (1 + 0.5 * 0.05 ** 2) / n)
    assert abs(t["se"] - iid) / iid < 0.1


def test_days_needed_follows_bailey_lopez_de_prado():
    d = [0.02, -0.01] * 50          # mean 0.005, sd 0.015, no skew, kurtosis 1
    m, s = 0.005, 0.015
    sr = m / s
    want = math.ceil(1 + (1 + (1 - 1) / 4 * sr * sr) * (cc.Z_95 / sr) ** 2)
    assert cc.days_needed(d) == want
    assert cc.days_needed([0.01] * 10) is None


def test_paper_returns_read_bar_equity_and_keep_the_last_restated_row():
    rows = [{"strategy_id": "S", "bar_equity": [["2026-01-01", 1.0], ["2026-01-02", 1.1]]},
            {"strategy_id": "S", "bar_equity": [["2026-01-02", 1.05], ["2026-01-03", 1.05 * 1.02]]}]
    r = cc.paper_returns(rows)["S"]
    assert r["2026-01-02"] == pytest.approx(0.05) and r["2026-01-03"] == pytest.approx(0.02)


def test_a_non_positive_equity_breaks_the_chain():
    r = cc.daily_returns_from_equity([("d1", 1.0), ("d2", 0.0), ("d3", 1.0), ("d4", 1.1)])
    assert set(r) == {"d4"}


def test_pairs_are_by_instrument_and_multi_leg_rows_pair_on_their_first_leg():
    reg = [{"strategy_id": "A", "instrument": "X"}, {"strategy_id": "B", "instrument": "X"},
           {"strategy_id": "M", "instrument": None, "instruments": ["X", "Y"]},
           {"strategy_id": "Z", "instrument": "Y"}]
    assert cc.pairs_by_instrument(reg, ["A"]) == [("A", "B"), ("A", "M")]
    assert cc.pairs_by_instrument(reg, ["Q"]) == []


def test_the_station_record_states_the_live_leg_and_tallies():
    a, b = _legs(30, sr_a=0.0, sr_b=0.0, rho=0.5, seed=1)
    t1 = [{"strategy_id": "A", "bar_equity": []}, {"strategy_id": "B", "bar_equity": []}]
    eq_a, eq_b, ea, eb = [], [], 1.0, 1.0
    for d in a:
        ea *= 1 + a[d]
        eb *= 1 + b[d]
        eq_a.append([d, ea])
        eq_b.append([d, eb])
    t1 = [{"strategy_id": "A", "bar_equity": eq_a}, {"strategy_id": "B", "bar_equity": eq_b}]
    rec = cc.station_record(registry=[{"strategy_id": "A", "instrument": "X"},
                                      {"strategy_id": "B", "instrument": "X"}],
                            incumbents=["A"], t1_rows=t1)
    assert rec["tally"] == {"INTERIM": 1}
    p = rec["pairs"][0]
    assert p["stage"] == {"incumbent": "paper", "challenger": "paper"}
    assert "live leg absent" in p["stage_note"]["incumbent"]
    assert p["paired_days"] == 29


def test_the_gate_declares_its_plants_and_seeds():
    spec = importlib.util.spec_from_file_location("mc_cl1314", ROOT / "scripts" / "mc_cl1314_champion_challenger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert len(mod.R24["red"]) == 3 and mod.R24["seeds"]["fixed"] == [1314, 20261224]
    r = mod.run(1314, "mixed", 30)
    assert r["verdict"]["I3"] == "RED"
