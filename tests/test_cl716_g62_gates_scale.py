"""F181 / CL-716 (RULED by Hussain, ledger note under addendum 1231, "recommendation
taken"): ARCH-06 section 43's G6-2 gates SCALE (G6), and the pilot stays on G5 and
the t2-envelope-v1 envelope.

The defects planted here, as they stood at dba19475:
(a) `t2_live_gate.next_ramp_step` steps a holder above the pilot on cost evidence
    alone. G6-2 is never asked, so once the ramp is wired every holder scales, the
    no-edge ones included (scripts/mc_cl716_g62_money_path.py: O0 scales 100% of
    nulls by bar 63). No function sized an order above the pilot under a G6-2 guard.
(b) `scheduler.allocate` reads `eligibility_from_evidence`, the G6-2 test, for its
    slots, which are the envelope's PILOT slots ("chosen by the slot allocator in
    T2-gate order", addendum 183). So no holder could take a pilot until its
    1,260-bar window closed: a CL-704 build line that addendum 1198 never ruled.
"""
import inspect

import pytest

from adaptive_apex.testing import t2_live_gate as G
from adaptive_apex.testing.scheduler import (
    Candidate, allocate, eligibility_from_evidence, pilot_eligibility_from_evidence)

OPEN = {"status": "SIZED", "edge_lower_95": 0.05, "g62_lower_95": None,
        "g62_basis": "G6-2 window open: 400 of 1260 pre-registered bars"}
MET = {"status": "SIZED", "edge_lower_95": 0.05, "g62_lower_95": 0.02}
FAILED = {"status": "SIZED", "edge_lower_95": -0.01, "g62_lower_95": -0.01}
BELOW = {"status": "UNSIZED_BELOW_FLOOR", "edge_lower_95": 0.05,
         "g62_lower_95": None, "n_informative": 17}
RAMP_OK = dict(precision_met=True, dials_crossed=[], capacity_remeasured_at_new_size=True)


# ------------------------------------------------------------ (a) the ramp

def test_plant_a_ramp_step_with_g62_unmet_is_refused():
    with pytest.raises(G.ScaleNotAuthorised, match="G6-2"):
        G.next_ramp_step(current_fraction=0.0, evidence=OPEN, **RAMP_OK)
    with pytest.raises(G.ScaleNotAuthorised, match="G6-2"):
        G.next_ramp_step(current_fraction=0.25, evidence=FAILED, **RAMP_OK)


def test_twin_a_ramp_step_with_g62_met_steps():
    assert G.next_ramp_step(current_fraction=0.0, evidence=MET, **RAMP_OK) == 0.25
    assert G.next_ramp_step(current_fraction=0.25, evidence=MET, **RAMP_OK) == 0.50


def test_the_ramp_cannot_be_called_without_the_evidence():
    """A guard with an opt-out default is not a guard: `evidence` has none."""
    p = inspect.signature(G.next_ramp_step).parameters["evidence"]
    assert p.default is inspect.Parameter.empty
    with pytest.raises(G.ScaleNotAuthorised):
        G.next_ramp_step(current_fraction=0.0, evidence=None, **RAMP_OK)


# ----------------------------------------------- (a) any size above the pilot

def test_plant_an_order_above_the_pilot_without_g62_is_refused():
    with pytest.raises(G.ScaleNotAuthorised, match="G6-2"):
        G.order_notional_gbp(requested_gbp=100.0, pilot_notional_gbp=25.0, evidence=OPEN)
    with pytest.raises(G.ScaleNotAuthorised):
        G.order_notional_gbp(requested_gbp=25.01, pilot_notional_gbp=25.0, evidence=None)


def test_twin_the_pilot_needs_no_g62_and_scale_with_g62_met_is_sized():
    # section 43: G5 authorises non-zero capital; the pilot is not a scale increase
    assert G.order_notional_gbp(requested_gbp=25.0, pilot_notional_gbp=25.0, evidence=None) == 25.0
    assert G.order_notional_gbp(requested_gbp=10.0, pilot_notional_gbp=25.0, evidence=OPEN) == 10.0
    assert G.order_notional_gbp(requested_gbp=100.0, pilot_notional_gbp=25.0, evidence=MET) == 100.0


def test_a_pilot_that_is_not_a_positive_number_is_refused():
    with pytest.raises(G.LiveGateMisuse):
        G.order_notional_gbp(requested_gbp=25.0, pilot_notional_gbp=0.0, evidence=None)
    with pytest.raises(G.LiveGateMisuse):
        G.order_notional_gbp(requested_gbp=float("nan"), pilot_notional_gbp=25.0, evidence=MET)


def test_t2s_order_site_sizes_through_the_guard():
    """`scripts/t2_live_run.py` decides the notional T2 orders (live) and records
    (`dry_order`, which the bar loop sends): both come through the guard."""
    import pathlib
    src = (pathlib.Path(G.__file__).resolve().parents[2] / "scripts" / "t2_live_run.py").read_text(
        encoding="utf-8")
    assert "order_notional_gbp(" in src
    assert '"notional_gbp": envelope["pilot_notional_gbp"]' not in src


# ------------------------------------------------------ (b) the pilot slot

def _alloc(tmp_path, block):
    c = Candidate("P", "spot_equity", edge=0.3, regime_weight=0.8,
                  downside_rho=0.1, footprint=1.0)
    return allocate(tmp_path / "t.jsonl", trigger="t2_gate_met", decided_on="2026-11-16",
                    envelope={"spot_equity": {"slots": 1}}, envelope_version="v0",
                    candidates=[c], incumbents={}, evidence={"P": block})


def test_plant_a_sized_holder_with_its_window_open_takes_its_pilot_slot(tmp_path):
    r = _alloc(tmp_path, OPEN)
    assert r.filled and r.filled[0][0] == "P"


def test_twin_a_below_floor_holder_still_gets_no_pilot_slot(tmp_path):
    r = _alloc(tmp_path, BELOW)
    assert r.filled == ()
    row = [x for x in r.table if x["strategy_id"] == "P"][0]
    assert row["outcome"] == "ineligible" and "floor" in row["reason"]


def test_a_window_closed_g62_failure_keeps_its_pilot_slot(tmp_path):
    """(3v) was NOT adopted: a G6-2 failure stops scale, never the pilot."""
    assert pilot_eligibility_from_evidence(FAILED)[0] is True
    assert eligibility_from_evidence(FAILED)[0] is False
    r = _alloc(tmp_path, FAILED)
    assert r.filled and r.filled[0][0] == "P"


def test_the_scale_test_is_unchanged_and_the_pilot_test_reads_no_bound():
    assert eligibility_from_evidence(OPEN)[0] is False
    assert eligibility_from_evidence(MET)[0] is True
    for block in (None, {}, {"status": "NO_EVIDENCE"}, BELOW, {"status": "WEIRD"}):
        assert pilot_eligibility_from_evidence(block)[0] is False
