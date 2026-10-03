"""R6's third verdict, and the pre-screen that is deliberately absent.

Ledger addendum 487. Two things these pins exist to hold, and the second
matters more than the first:

1. A cell's edge compared against its own cost band yields one of THREE
   states, with the two reasons for CANNOT_EVALUATE kept apart: INSIDE_BAND
   is about the STRATEGY, BAND_UNRESOLVED is about the MEASUREMENT.
2. **No path grants multiplicity relief.** `break_cost_screen_selection.py`
   measured that dividing the hurdle by the survivors of an edge-vs-cost
   comparison inflates FWER to 0.1865 against alpha 0.05 — 3.8x, and 0.3380
   at a 10% keep rate — while the same cells under the candidate-count
   divisor land at 0.0520. So `counts_as_trial` is unconditional, and these
   tests assert there is no branch, parameter or state that turns it off.

And the power half of the genomics result did NOT transfer, which is why no
pre-screen is built at all: measured as true discoveries, the cost filter
gains only at a marginal net edge (0.058 -> 0.090) and loses elsewhere
(21.885 -> 10.057 at edge 0.10; 61.585 -> 28.250 at 0.20).
"""

import json
import os

import pytest

from adaptive_apex.research.cost_abstain import (
    BAND_UNRESOLVED, INSIDE_BAND, CostAbstainMisuse, CostVerdict,
    MeasuredBand, cost_verdict, measured_band)
from adaptive_apex.research.robustness_gate import DoorState

STORE = "data/health/per_instrument_cost.jsonl"
BAND = MeasuredBand(point_bps=192.8, width_bps=30.0)      # [162.8, 222.8]


# ---- the three states ---------------------------------------------------

def test_an_edge_above_the_BOUND_passes():
    """**Renamed and re-pointed 2026-10-02 (`G31 CP-COVERAGE-CONSUMERS`).**

    ~~`test_an_edge_above_the_worst_case_passes`, asserting the basis says
    "clears the cost band's WORST case".~~ The property is unchanged — an edge
    above the bound PASSES — but **the words "worst case" WERE the defect.**
    Two band types reached `cost_verdict` through one duck-typed interface and
    meant different things by `worst_case_bps`: `MeasuredBand` returns `point +`
    half the observed RANGE, `cost_surface.CostBand` returns `point + u_c`, a
    1-sigma dispersion covering 57.7% of a rectangular range. The comparison
    applied two strictnesses and nothing said which.

    A band now DECLARES `bound_bps` and `bound_basis`, and the recorded basis
    names which strictness was applied — so this asserts the bound and the
    declaration, not the old noun.
    """
    v = cost_verdict(edge_bps=300.0, band=BAND)
    assert v.state is DoorState.PASSED
    assert v.not_sure is False and v.unmeasured is False
    assert "clears the cost band's BOUND" in v.basis
    # the record must say WHICH strictness was applied, or the verdict cannot
    # be audited after the fact
    assert "Bound basis:" in v.basis
    assert "half the observed range" in v.basis


def test_a_band_that_does_NOT_declare_its_bound_is_REFUSED():
    """`G31`. There is deliberately no fallback to `worst_case_bps`: a band
    that cannot say what its bound is cannot be decided against, and guessing
    is how the asymmetry got in."""
    class Nameless:
        resolved = True
        point_bps = 100.0
        best_case_bps = 90.0
        worst_case_bps = 110.0       # present, but says nothing about itself

    with pytest.raises(CostAbstainMisuse, match="does not declare"):
        cost_verdict(edge_bps=200.0, band=Nameless())


def test_an_edge_below_the_best_case_fails():
    v = cost_verdict(edge_bps=100.0, band=BAND)
    assert v.state is DoorState.FAILED
    assert v.not_sure is False
    assert "below the cost band's BEST case" in v.basis


def test_an_edge_inside_the_band_is_not_sure():
    """R6's verdict proper. The register's own words: *a cell inside its own
    cost band returns NOT SURE and PARKS*."""
    for e in (162.8, 192.8, 222.8):
        v = cost_verdict(edge_bps=e, band=BAND)
        assert v.state is DoorState.CANNOT_EVALUATE, e
        assert v.cannot_evaluate_because == INSIDE_BAND
        assert v.not_sure is True
        assert "NOT SURE" in v.basis and "INSIDE its own cost band" in v.basis


def test_the_boundaries_are_inside_the_band_not_outside_it():
    """A band is closed. An edge exactly at the worst case is not a pass:
    it pays only if the worst case is exactly true, which is the state R6
    exists to refuse to call."""
    assert cost_verdict(edge_bps=222.8, band=BAND).not_sure is True
    assert cost_verdict(edge_bps=222.80001, band=BAND).state is DoorState.PASSED
    assert cost_verdict(edge_bps=162.8, band=BAND).not_sure is True
    assert cost_verdict(edge_bps=162.79999, band=BAND).state is DoorState.FAILED


# ---- the two CANNOT_EVALUATE reasons are not one ------------------------

def test_an_unresolved_band_is_a_different_refusal_from_not_sure():
    """Addendum 485: every venue-measured row on record has no observed
    dispersion, so its band is UNRESOLVED. That is the estate not knowing how
    wrong its cost figure is — not a statement about the strategy."""
    b = MeasuredBand(point_bps=160.0, width_bps=None)
    assert b.resolved is False
    v = cost_verdict(edge_bps=5000.0, band=b)
    assert v.state is DoorState.CANNOT_EVALUATE
    assert v.cannot_evaluate_because == BAND_UNRESOLVED
    assert v.unmeasured is True
    assert v.not_sure is False            # NOT the R6 verdict
    assert "UNRESOLVED" in v.basis
    assert "is NOT a width of zero" in v.basis
    assert v.best_case_bps is None and v.worst_case_bps is None


def test_an_unresolved_band_refuses_to_produce_a_case_at_all():
    b = MeasuredBand(point_bps=160.0, width_bps=None)
    for prop in ("best_case_bps", "worst_case_bps"):
        with pytest.raises(CostAbstainMisuse):
            getattr(b, prop)


# ---- NO PATH GRANTS MULTIPLICITY RELIEF --------------------------------

def test_every_verdict_counts_as_a_trial_with_no_exception():
    """The load-bearing pin. Survivor-divided FWER on an edge-vs-cost
    selection was measured at 0.1865 against alpha 0.05, so there must be no
    way to reach a verdict here that does not count."""
    bands = [BAND, MeasuredBand(point_bps=160.0, width_bps=None),
             MeasuredBand(point_bps=13373.7, width_bps=100.0)]
    edges = [-5000.0, 0.0, 1.0, 162.8, 192.8, 300.0, 1e6]
    seen = set()
    for b in bands:
        for e in edges:
            v = cost_verdict(edge_bps=e, band=b)
            assert v.counts_as_trial is True, (e, b)
            seen.add(v.state)
    assert seen == {DoorState.PASSED, DoorState.FAILED,
                    DoorState.CANNOT_EVALUATE}   # all three reached


def test_counts_as_trial_takes_no_argument_and_has_no_setter():
    """Not merely True today: structurally unconditional."""
    v = cost_verdict(edge_bps=300.0, band=BAND)
    assert isinstance(CostVerdict.counts_as_trial, property)
    assert CostVerdict.counts_as_trial.fset is None
    with pytest.raises(Exception):
        object.__setattr__                      # frozen dataclass
        v.counts_as_trial = False               # type: ignore[misc]


def test_the_module_exposes_no_prescreen_entry_point():
    """The pre-screen was measured and refused (the power gain does not
    transfer). If a future session adds one, it must change this test and
    read the reason."""
    import adaptive_apex.research.cost_abstain as ca
    public = {n for n in dir(ca) if not n.startswith("_")}
    for forbidden in ("prescreen", "pre_screen", "skip_cell", "filter_cells",
                      "cost_infeasible", "survivors"):
        assert forbidden not in public, forbidden


# ---- a point estimate cannot answer the question -----------------------

def test_a_bare_number_is_refused_as_a_band():
    for bad in (192.8, 0, None):
        with pytest.raises(CostAbstainMisuse) as e:
            cost_verdict(edge_bps=300.0, band=bad)
        assert "point estimate is refused" in str(e.value) or "required" in str(e.value)


def test_a_missing_edge_is_refused_rather_than_read_as_not_sure():
    with pytest.raises(CostAbstainMisuse) as e:
        cost_verdict(edge_bps=None, band=BAND)
    assert "has not been tested" in str(e.value)


def test_an_object_without_the_band_surface_is_refused():
    class NotABand:
        pass
    with pytest.raises(CostAbstainMisuse):
        cost_verdict(edge_bps=300.0, band=NotABand())


def test_the_verdict_exposes_no_boolean_shortcut():
    """Same discipline as `GateVerdict`: *a caller writing `if gate.passed`
    would collapse CANNOT_EVALUATE into one of the other two by accident*."""
    v = cost_verdict(edge_bps=192.8, band=BAND)
    assert not hasattr(v, "passed")
    assert not hasattr(v, "ok")


# ---- the measured store composes with addendum 485 ---------------------

def test_a_measured_row_without_an_observed_width_yields_an_unresolved_band():
    row = {"instrument": "SAHARA-USD", "all_in_round_trip_bps": 192.8,
           "quoted_spread_width_bps": None}
    b = measured_band(row)
    assert b.resolved is False
    assert cost_verdict(edge_bps=300.0, band=b).unmeasured is True


def test_a_measured_row_with_a_width_yields_a_resolved_band():
    row = {"instrument": "SAHARA-USD", "all_in_round_trip_bps": 192.8,
           "quoted_spread_width_bps": 30.0}
    b = measured_band(row)
    assert b.resolved is True
    assert b.best_case_bps == pytest.approx(162.8)
    assert b.worst_case_bps == pytest.approx(222.8)
    assert cost_verdict(edge_bps=192.8, band=b).not_sure is True


def test_a_row_without_a_point_is_refused():
    with pytest.raises(CostAbstainMisuse) as e:
        measured_band({"instrument": "X-USD"})
    assert "no point to band" in str(e.value)


def test_every_shipped_row_answers_r6_exactly_when_it_has_a_width():
    """The INVARIANT over the live store, not a snapshot of it.

    The first spelling asserted *"not one row can answer R6"*, which was true
    of the 105 rows on record when it was written and **false fifteen minutes
    later**: a live measurement run appended 103 rows at a 1.0 s spacing and
    **38 of them carry an OBSERVED width**, because at that moment the book
    moved. It passed alone and failed in the suite, which is what pinning a
    snapshot of growing production data earns. (It is also the first evidence
    that addendum 485's dispersion retention works on real books.)

    So the pin is the rule instead: a row can answer R6 exactly when it has a
    width, no row ever reaches NOT SURE without one, and every verdict counts.
    """
    if not os.path.exists(STORE):
        pytest.skip("no per-instrument cost store on this machine")
    rows = [json.loads(l) for l in
            open(STORE, encoding="utf-8").read().splitlines() if l.strip()]
    assert rows
    # **A THIRD STATE ARRIVED 2026-10-03 and the invariant now covers it.**
    # A second writer appends `source: roll_15m` rows, 14 of which carry
    # `all_in_round_trip_bps: null` as an honest refusal — *"NO SPREAD FIGURE
    # — Roll's own identifying assumption is UNIDENTIFIED"*. A row with no
    # POINT cannot be banded either way, and `measured_band` raises for it
    # deliberately: that is a declared absence, not a failure.
    #
    # Checked rather than assumed: not one of those rows carries a width
    # without a point, so the store is internally consistent and the test was
    # simply reading rows it was never about.
    pointless = [r for r in rows if r.get("all_in_round_trip_bps") is None]
    for r in pointless:
        assert r.get("quoted_spread_width_bps") is None, (
            f"{r.get('instrument')}: a width with no point is incoherent — a "
            "band cannot be wider than a figure that does not exist")
        with pytest.raises(CostAbstainMisuse, match="no all_in_round_trip_bps"):
            measured_band(r)

    for r in [x for x in rows if x.get("all_in_round_trip_bps") is not None]:
        band = measured_band(r)
        has_width = r.get("quoted_spread_width_bps") is not None
        assert band.resolved is has_width, r.get("instrument")
        # an edge far above any plausible cost: it may PASS only where a width
        # exists, and must read BAND_UNRESOLVED where none does
        v = cost_verdict(edge_bps=1e6, band=band)
        assert v.counts_as_trial is True
        if has_width:
            assert v.state is DoorState.PASSED
            assert v.unmeasured is False
        else:
            assert v.unmeasured is True
            assert v.not_sure is False      # never NOT SURE without a width
        # and an edge placed ON the point is NOT SURE exactly when banded
        on_point = cost_verdict(edge_bps=float(r["all_in_round_trip_bps"]),
                                band=band)
        assert on_point.not_sure is has_width, r.get("instrument")


# ---- the ruling that dissolved, asserted against the code --------------

def test_not_sure_needs_no_new_trial_type():
    """`G23`'s cell held that this needed a governance act because
    `TrialType` is closed. It does not: `TrialType` enumerates the KIND OF
    ACT and a trial's ANSWER is `result_summary`, which is free text. A
    cost-abstained cell is still an EPISODE."""
    from adaptive_apex.research.trial_registry import Trial, TrialType
    members = {m.value for m in TrialType}
    assert members == {"episode", "sweep variant", "pilot adjustment",
                       "estimator config", "phase re-ruling",
                       "held-out batch"}
    t = Trial(trial_id="T1", date="2026-10-01",
              trial_type=TrialType.EPISODE,
              basis="a cost-abstained creation cell, which is an episode",
              result_summary="NOT SURE — edge inside its own cost band")
    assert t.is_resolved is True
    assert t.trial_type is TrialType.EPISODE
    # the outcome field is FREE TEXT, so no vocabulary needed widening: any
    # string is accepted and none is enumerated anywhere.
    assert "str" in str(Trial.__dataclass_fields__["result_summary"].type)
    assert Trial(trial_id="T2", date="2026-10-01",
                 trial_type=TrialType.EPISODE,
                 basis="any outcome string is accepted by the record",
                 result_summary="anything at all").is_resolved is True
