"""F68 `FORWARD-COST-BASIS` (CL-208, CL-209, CL-210), 2026-10-13: the forward
stage's cost comparisons each in one unit, the budget floor from the registry,
and T-R14's threshold under its own name. research/R-F68-forward-cost-basis.md
carries the research and the pre-registration; scripts/mc_f68_forward_cost_basis.py
is the gate.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import forward_edge_check as fe            # noqa: E402
from adaptive_apex.research.forward_feedback import (                   # noqa: E402
    F28Profile, ForwardFeedbackRefused, Telemetry, attribute)
from adaptive_apex.testing import containment as ct                     # noqa: E402
from adaptive_apex.testing import budget_estimator as be                # noqa: E402
from adaptive_apex.testing.cost_dial import resolve_cost_dial           # noqa: E402
from adaptive_apex.testing.promotion_judge import t2_promotion_gate     # noqa: E402

ON = "2026-10-13"


def _series(mean, sd, n, seed):
    rng = random.Random(seed)
    return [mean + rng.gauss(0.0, sd) for _ in range(n)]


def _gate(fills, rt):
    return t2_promotion_gate(
        parity_streak_unbroken=True, paper_trade_count=len(fills),
        expected_trade_range=(1, 10 ** 6),
        paper_shortfall_mean_bps=sum(fills) / len(fills), cost_dial_bps=rt,
        pooled_shortfalls_bps=fills, own_shortfalls_bps=fills)


# ------------------------------------------------------------ CL-208 (c)

def test_the_gate_contains_per_fill_against_half_the_round_trip_within_the_margin():
    rt = 20.0
    right = _series(10.0, 2.0, 120, seed=1)          # the model is right, per fill
    double = _series(18.0, 2.0, 120, seed=2)         # per fill 1.8x the model
    assert _gate(right, rt).conditions["c_shortfall_contained_in_dial"] is True
    g = _gate(double, rt)
    assert g.conditions["c_shortfall_contained_in_dial"] is False
    u = g.containment["units"]
    assert u["per_fill_dial_bps"] == 10.0 and u["margin"] == ct.COST_MARGIN
    assert u["contain_limit_bps"] == pytest.approx((1 + ct.COST_MARGIN) * 10.0)
    # the defect, kept reproducible: bare `contain` with the round trip passes it
    assert ct.contain(double, cost_dial_bps=rt).contained is True


def test_a_zero_or_negative_margin_is_refused_never_used():
    with pytest.raises(ct.ContainmentMisuse):
        ct.contain_cost([1.0] * 40, round_trip_dial_bps=10.0, margin=0.0)
    with pytest.raises(ct.ContainmentMisuse):
        ct.contain_cost([1.0] * 40, round_trip_dial_bps=0.0)


def test_the_margin_is_the_one_the_pre_registered_rule_adopts():
    """The shipped constant and the gate's adoption must agree, or the gate
    is RED; this pins the constant to its R1 basis."""
    assert ct.COST_MARGIN == 0.5
    assert "R-F68-1" in ct.R_F68_1 and "PROVISIONAL" in ct.R_F68_1
    rec = ct.contain_cost([5.0] * 30, round_trip_dial_bps=10.0).as_record()
    assert rec["units"]["ruling"] == ct.R_F68_1
    assert "units" not in ct.contain([5.0] * 30, cost_dial_bps=10.0).as_record()


def test_condition_d_is_unchanged_as_ruled():
    """~~(d)'s 25% of the round-trip dial with n in fills is the spec's own
    words; F68 does not touch it.~~ *(F68 / CL-1102, 2026-12-22: R-CL1102-1 RULED D1 (addendum 1845), (d)'s limit is 25% of the PER-FILL dial: the spec's words are unchanged and
    are read in the per-fill unit, so the limit is 0.125 x the round-trip dial.)*"""
    from adaptive_apex.testing.promotion_judge import shortfall_ci_gate
    r = shortfall_ci_gate([5.0 + 0.01 * i for i in range(40)], cost_dial_bps=10.0)
    assert r.limit == pytest.approx(1.25)   # ~~2.5~~ (D1, addendum 1845)


# ------------------------------------------------------------ CL-208 T-R7

def test_t_r7_compares_in_round_trips():
    prof = F28Profile(cost_dial_bps=100.0, delay_dial_bars=99.0)
    hit = attribute(Telemetry("S", observed_cost_bps=60.0, observed_delay_bars=0.0), prof)
    assert hit.cause == "cost crossed" and "per round trip" in hit.note
    quiet = attribute(Telemetry("S", observed_cost_bps=40.0, observed_delay_bars=0.0), prof)
    assert quiet.cause != "cost crossed"
    rt = attribute(Telemetry("S", observed_cost_bps=60.0, observed_delay_bars=0.0,
                             observed_cost_unit="round_trip"), prof)
    assert rt.cause != "cost crossed"


def test_an_unknown_cost_unit_is_refused():
    with pytest.raises(ForwardFeedbackRefused):
        attribute(Telemetry("S", observed_cost_bps=1.0, observed_cost_unit="per_side"),
                  F28Profile(cost_dial_bps=10.0))


def test_both_real_writers_produce_the_default_per_fill_unit():
    """forward_intake writes a per-fill mean (its own pin: 5.51, not 11.02);
    venue_telemetry writes one fill's fee — both are what the default says."""
    assert Telemetry("S").observed_cost_unit == "per_fill"
    assert F28Profile().cost_dial_unit == "round_trip"
    src = (REPO / "adaptive_apex" / "connectors" / "venue_telemetry.py").read_text(encoding="utf-8")
    assert '"observed_cost_bps": fill.fee_bps' in src


# ------------------------------------------------------------ CL-209

def test_the_floor_is_the_registrys_tight_to_the_pound():
    f = be.registry_cost_floor_gbp(instrument="CHFZAR.FOREX", on=ON, venue="ibkr",
                                   gbp_usd=1.0)
    fl = f["floor_gbp"]
    at = resolve_cost_dial(instrument="CHFZAR.FOREX", on=ON, notional_usd=fl)
    below = resolve_cost_dial(instrument="CHFZAR.FOREX", on=ON, notional_usd=fl - 1)
    assert at.at_notional["flat_round_trip_bps"] <= at.dial_bps
    assert below.at_notional["flat_round_trip_bps"] > below.dial_bps
    assert "registry" in f["basis"]


def test_a_percentage_venue_floors_at_its_minimum_and_an_absent_instrument_says_so():
    f = be.registry_cost_floor_gbp(instrument="BTC-USD", on=ON, venue="kraken", gbp_usd=1.0)
    assert f["floor_gbp"] == be.VENUE_MINIMUM_GBP["kraken"]
    g = be.registry_cost_floor_gbp(instrument="NOPE.XX", on=ON, venue="ibkr", gbp_usd=1.0)
    assert g["floor_gbp"] is None and "ABSENT" in g["why"]


def test_estimate_budget_uses_the_floor_it_is_given_and_never_the_table():
    f = {"floor_gbp": 4235.0, "basis": "registry X"}
    r = be.estimate_budget(strategy_id="S", venue="ibkr", declared_side_cost_bps=0.297,
                           median_dollar_volume=None, capital_gbp=1000.0,
                           forward_returns=[], current_drawdown=0.0,
                           ruled_dd_limit=0.30, floor=f)
    assert r.floor_gbp == 4235.0 and "registry X" in r.basis
    with pytest.raises(be.BudgetMisuse):
        be.estimate_budget(strategy_id="S", venue="ibkr", declared_side_cost_bps=0.297,
                           median_dollar_volume=None, capital_gbp=1000.0,
                           forward_returns=[], current_drawdown=0.0,
                           ruled_dd_limit=0.30, floor={"floor_gbp": None, "why": "x"})


def test_the_t2_station_writes_the_registry_floor(monkeypatch):
    spec = importlib.util.spec_from_file_location("t2", REPO / "scripts" / "t2_live_run.py")
    t2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t2)
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert "registry_cost_floor_gbp(" in src and "floor=floor" in src


# ------------------------------------------------------------ CL-210

def test_t_r14_names_its_threshold_breakeven_and_keeps_the_legacy_keyword():
    xs = [0.0001] * 40
    a = fe.edge_state(xs, block=1, breakeven=0.0005).as_record()
    b = fe.edge_state(xs, block=1, sesoi=0.0005).as_record()
    assert a == b and "breakeven" in a and "sesoi" not in a
    assert "break-even" in a["basis"] and a["threshold"] == fe.THRESHOLD_NAME
    with pytest.raises(fe.EdgeCheckMisuse):
        fe.edge_state(xs, block=1, breakeven=0.0005, sesoi=0.0005)
    with pytest.raises(fe.EdgeCheckMisuse):
        fe.edge_state(xs, block=1)
    assert fe.sesoi_per_bar is fe.breakeven_per_bar


def test_the_verdict_ledgers_threshold_text_no_longer_says_sesoi_for_t_r14():
    from adaptive_apex.testing.forward_judge import THRESHOLDS_IN_FORCE
    t = THRESHOLDS_IN_FORCE["t_r14"]
    assert "BREAK-EVEN" in t and "registered-cost SESOI" not in t


# ------------------------------------------------------------ the gate

def test_the_gate_is_green_with_every_plant_red_and_deterministic():
    spec = importlib.util.spec_from_file_location(
        "g", REPO / "scripts" / "mc_f68_forward_cost_basis.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    out = {k: g.LEGS[k](20261013) for k in ("C", "T", "B", "N")}
    assert all(v["twin"]["green"] for v in out.values())
    assert all(not p["green"] for v in out.values() for p in v["plants"])
    rec = json.loads((REPO / "artifacts" / "mc_f68_forward_cost_basis.json")
                     .read_text(encoding="utf-8"))
    assert rec["verdict"].startswith("GREEN") and rec["adoption"]["adopted_delta"] == ct.COST_MARGIN
