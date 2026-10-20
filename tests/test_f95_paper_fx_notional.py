"""F95 / CL-332 and CL-345: where the fx per-order minimum is charged, and what paper's class figure is.

CL-332 said paper's notional-free fx figure leaves IBKR's USD 2.00 minimum out of the charge. The
reconciliation (ruling 737, condition 2; decision 3 under addendum 665): the paper twin charges a RATE
and T2 restates every paper fill with the deployed size's fixed fee, so the minimum reaches the JUDGED
charge through `framework_deployment.restate`, and putting it in paper as well double-counts it. These
tests pin that through the real registry, the real restatement and the real containment test.

CL-345 is pinned as a STATED GAP: the class figure sums a full spread per side where the registry
charges half (ruling R2, G22). That test is meant to START FAILING when G10 `CP-PAPER-SIG` replaces the
class figure with each instrument's registry rate — retire it then, deliberately, in G10's build.

The gate is `scripts/mc_f95_paper_fx_notional.py`; its pre-registration and records are under the
F95 folder of the artifacts directory.
"""
from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.testing import framework_deployment as FD
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, widest_open_fx_side_cost_bps
from adaptive_apex.testing.containment import contain_cost
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial

REPO = Path(__file__).resolve().parents[1]
#: A fixed day on the v3 (minimum-form) schedules, registered 2026-10-19 — never the clock.
ON = date(2026, 10, 20)
CROSSES = ("CHFSGD.FOREX", "CHFZAR.FOREX")
#: Two sizes where the USD 2.00 minimum binds (the deployed sizes T2 recorded on 2026-10-20 were
#: USD 4,752 and 1,993) and one where it does not.
BINDING = (2_000.0, 4_750.0)
PAPER_FX = SIDE_COST_BY_CLASS["fx"] * 1e4


def _deployment(inst: str, notional: float) -> tuple:
    """The block `framework_deployment.deploy` writes, built the same way from the same dial."""
    d = resolve_cost_dial(instrument=inst, on=ON, notional_usd=notional)
    assert isinstance(d, CostDial), d
    a = d.at_notional
    block = {"dial_at_deployed": {
        "per_fill_restatement_bps": round((a["flat_round_trip_bps"] + a["impact_round_trip_bps"]) / 2.0, 4),
        "all_in_round_trip_bps": round(a["total_round_trip_bps"], 4), "notional_usd": notional}}
    return d, block


@pytest.mark.parametrize("inst", CROSSES)
@pytest.mark.parametrize("notional", BINDING)
def test_t2_restates_the_fx_minimum_at_the_deployed_size(inst, notional):
    """The minimum reaches the judged charge: paper's fill plus T2's restatement covers the all-in."""
    d, block = _deployment(inst, notional)
    flat_side = d.at_notional["flat_round_trip_bps"] / 2.0
    assert flat_side > d.dial_bps / 2.0, "at this size the minimum must bind for the test to mean anything"
    restated = FD.restate([PAPER_FX], block)[0]
    assert restated - PAPER_FX == pytest.approx(flat_side, abs=1e-4)
    assert restated >= d.at_notional["total_round_trip_bps"] / 2.0


@pytest.mark.parametrize("inst", CROSSES)
@pytest.mark.parametrize("notional", BINDING)
def test_the_cl332_remedy_double_counts_and_the_ruled_design_contains(inst, notional):
    """CL-332's remedy (all-in in paper) plus T2's restatement charges the minimum twice and is refused
    at condition (c); condition 2's design (the registry RATE in paper) is contained."""
    d, block = _deployment(inst, notional)
    rt = d.at_notional["total_round_trip_bps"]
    flat_side = d.at_notional["flat_round_trip_bps"] / 2.0
    cl332 = FD.restate([rt / 2.0] * 30, block)
    g10 = FD.restate([d.dial_bps / 2.0] * 30, block)
    assert cl332[0] - rt / 2.0 == pytest.approx(flat_side, abs=1e-4)
    assert not contain_cost(cl332, round_trip_dial_bps=rt).contained
    assert contain_cost(g10, round_trip_dial_bps=rt).contained


def test_the_twin_a_size_where_the_minimum_does_not_bind_adds_nothing():
    """The twin of the two tests above: at USD 100,000 the minimum is not binding, nothing is restated
    and CL-332's remedy and condition 2's design coincide."""
    for inst in CROSSES:
        d, block = _deployment(inst, 100_000.0)
        assert d.at_notional["flat_round_trip_bps"] == pytest.approx(0.0, abs=1e-9)
        assert FD.restate([1.0], block) == [1.0]


def test_stated_gap_cl345_the_class_figure_sums_a_full_spread_per_side():
    """CL-345, a STATED GAP and not a claim the figure is right. The paper fx figure is the widest open
    fx row's spread_bps + commission_bps; the registry charges spread_bps / 2 + commission_bps a side
    (ruling R2). RETIRE THIS DELIBERATELY when G10 replaces the class figure."""
    reg = build_default_registry()
    open_fx = [s for s in reg.schedules if s.asset_class == "fx" and s.effective_to is None]
    widest = max(open_fx, key=lambda s: s.spread_bps + s.commission_bps)
    assert PAPER_FX == pytest.approx(widest.spread_bps + widest.commission_bps)
    assert widest_open_fx_side_cost_bps(reg) == pytest.approx(PAPER_FX)
    assert PAPER_FX > widest.spread_bps / 2.0 + widest.commission_bps


def _gate():
    spec = importlib.util.spec_from_file_location("mc_f95", REPO / "scripts" / "mc_f95_paper_fx_notional.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_gate_contains_g10_everywhere_and_its_plant_goes_red():
    g = _gate()
    clean = g.containment_worlds(20261020, PAPER_FX, n_worlds=200)
    assert clean["W2"] and clean["W3"], clean
    with g.planted("g10_fed_class_rate"):
        planted = g.containment_worlds(20261020, PAPER_FX, n_worlds=200)
    assert not planted["W3"]


def test_the_gate_equity_identity_holds_and_its_plant_goes_red():
    g = _gate()
    ok = g.world_identity(7)
    assert ok["W4"] and ok["W5"] and ok["trades"] >= 6
    with g.planted("identity_no_exit_charge"):
        assert not g.world_identity(7)["W4"]


def test_the_gate_restate_plant_breaks_double_counting_evidence():
    """restate_dropped is the plant for W1; on the store-free worlds it must break W2 too, because the
    over-charge W2 measures is the restatement itself."""
    g = _gate()
    with g.planted("restate_dropped"):
        assert not g.containment_worlds(20261020, PAPER_FX, n_worlds=200)["W2"]
