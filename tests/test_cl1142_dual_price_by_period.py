"""F245 / CL-1142 (with CL-1424): the governor's dual prices, computed per tick
by the budget line's PERIOD and replayed from the fabric ledger.

R-CL1142-1 O7r, PROVISIONAL: research/R-CL1142-1-dual-price-four-steps.md
(READY), gate scripts/mc_cl1142_dual_price.py GREEN (artifacts/mc_cl1142_dual_price_r12.json).

Plants RED on the pre-build governor (no `for_tick`, no `spend_by_period`):
  * a phase line spent over its pace is priced by a governor built for the tick;
  * a per-day line's `spend_so_far` is TODAY's spend, not the lifetime sum.
Twins: a slack phase line prices 0; a per-day line over its ceiling yesterday
prices 0 by construction, with its reason stated.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from adaptive_apex.prospecting.budget_governor import (
    BudgetGovernor, BudgetLine, Envelope)
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES, FabricEntry, FabricEvent, FabricLedger)

REPO = Path(__file__).resolve().parents[1]


def _env(day_ceiling=100000.0, phase_ceiling=1000.0) -> Envelope:
    lines = {k: BudgetLine(ceiling=None, unit="u", basis="test") for k in BUDGET_TYPES}
    lines["data_fetch_cost"] = BudgetLine(ceiling=day_ceiling, unit="eodhd_api_calls_per_day",
                                          basis="test")
    lines["pilot_capital"] = BudgetLine(ceiling=phase_ceiling, unit="GBP", basis="test")
    return Envelope(phase="test", logged_on="test", lines=lines)


def _ledger(tmp_path, rows):
    """rows: (date, {budget: cost}); one ledgered act per row."""
    led = FabricLedger(tmp_path / "fabric_ledger.jsonl")
    for i, (d, cost) in enumerate(rows):
        cv = {k: 0.0 for k in BUDGET_TYPES}
        cv.update(cost)
        led.append(FabricEntry(entry_id=f"{d}-t-{i}", event=FabricEvent.ACQUISITION_FETCH,
                               recorded_on=d, occurred_at=d, patch_id="equity/US/test",
                               cost_vector=cv))
    return led.path


def _days(start, n):
    import datetime as dt
    s = dt.date.fromisoformat(start)
    return [(s + dt.timedelta(days=i)).isoformat() for i in range(n)]


# -- plants (RED before the build) ------------------------------------------

def test_plant_a_phase_line_over_its_pace_is_priced_by_the_tick_governor(tmp_path):
    # pace = 1000 / 90 days of 2027-Q1, about 11.1 a day; spend 30 a day for 10 days
    path = _ledger(tmp_path, [(d, {"pilot_capital": 30.0}) for d in _days("2027-01-01", 10)])
    gov = BudgetGovernor.for_tick(_env(), path, "2027-01-11")
    assert gov.dual_prices["pilot_capital"] > 0.0
    assert "PROVISIONAL R-CL1142-1" in gov.dual_basis["pilot_capital"]


def test_plant_a_per_day_line_reads_today_not_lifetime(tmp_path):
    path = _ledger(tmp_path, [("2027-01-01", {"data_fetch_cost": 900.0}),
                              ("2027-01-02", {"data_fetch_cost": 7.0, "pilot_capital": 2.0}),
                              ("2027-01-03", {"pilot_capital": 3.0})])
    spend = BudgetGovernor.spend_by_period(_env(), path, "2027-01-02")
    assert spend["data_fetch_cost"] == 7.0          # today's, not 907
    assert spend["pilot_capital"] == 5.0            # a phase line keeps the lifetime sum


# -- twins (GREEN before and after) -----------------------------------------

def test_twin_a_slack_phase_line_prices_zero(tmp_path):
    path = _ledger(tmp_path, [(d, {"pilot_capital": 5.0}) for d in _days("2027-01-01", 10)])
    gov = BudgetGovernor.for_tick(_env(), path, "2027-01-11")
    assert gov.dual_prices["pilot_capital"] == 0.0


def test_twin_a_per_day_line_over_its_ceiling_prices_zero_by_construction(tmp_path):
    path = _ledger(tmp_path, [(d, {"data_fetch_cost": 150000.0}) for d in _days("2027-01-01", 5)])
    gov = BudgetGovernor.for_tick(_env(), path, "2027-01-06")
    assert gov.dual_prices["data_fetch_cost"] == 0.0
    assert "renewing per-day line" in gov.dual_basis["data_fetch_cost"]
    from adaptive_apex.prospecting.budget_governor import line_period
    assert line_period(_env().lines["data_fetch_cost"]) == "day"


# -- the replay is a pure function of the ledger -----------------------------

def test_three_governors_in_one_tick_read_the_same_prices(tmp_path):
    # pace is about 11.1 a day from 2027-01-01; 25 a day for 20 days is over it
    path = _ledger(tmp_path, [(d, {"pilot_capital": 25.0}) for d in _days("2027-01-01", 20)])
    prices = [BudgetGovernor.for_tick(_env(), path, "2027-01-21").dual_prices for _ in range(3)]
    assert prices[0] == prices[1] == prices[2]
    assert prices[0]["pilot_capital"] > 0.0


def test_the_phase_price_restarts_at_the_quarter(tmp_path):
    # 15 a day across all of 2027-Q1 (pace about 11.1) is over pace by the quarter's end
    path = _ledger(tmp_path, [(d, {"pilot_capital": 15.0}) for d in _days("2027-01-01", 90)])
    late_q1 = BudgetGovernor.for_tick(_env(), path, "2027-03-31")
    first_q2 = BudgetGovernor.for_tick(_env(), path, "2027-04-01")
    assert late_q1.dual_prices["pilot_capital"] > 0.0
    assert first_q2.dual_prices["pilot_capital"] == 0.0


def test_the_tick_price_equals_the_gate_reference(tmp_path):
    """Identity with the gate's replay_phase_price on the same spend days."""
    spec = importlib.util.spec_from_file_location(
        "mc_cl1142_dual_price", REPO / "scripts" / "mc_cl1142_dual_price.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    days = _days("2027-01-01", 60)
    spend = [((i * 7) % 29) * 1.0 for i in range(60)]
    path = _ledger(tmp_path, [(d, {"pilot_capital": s}) for d, s in zip(days, spend) if s])
    for t in (5, 17, 33, 59):
        built = BudgetGovernor.for_tick(_env(phase_ceiling=gate.B), path, days[t])
        assert built.dual_prices["pilot_capital"] == gate.replay_phase_price(spend, t)


def test_unbound_lines_keep_price_zero(tmp_path):
    path = _ledger(tmp_path, [("2027-01-01", {"tokens": 1e9})])
    gov = BudgetGovernor.for_tick(_env(), path, "2027-01-02")
    assert gov.dual_prices["tokens"] == 0.0
    assert "unbound" in gov.dual_basis["tokens"]


def test_the_prospecting_tick_builds_every_governor_by_replay():
    """Wiring (CL-1142 + CL-1424): the three governors run_prospecting builds
    are replayed for the tick, and no site hands lifetime spend to a check."""
    src = (REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8")
    assert src.count(".for_tick(") == 3
    assert "spend_from_ledger(" not in src
    assert src.count("spend_by_period(") == 2
