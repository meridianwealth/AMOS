"""R-CL1044-1 (F85 / CL-1044), PROVISIONAL: E2-3 is satisfiable on the instrument it runs, and its oracle is not sound.

`research/R-CL1044-1-e2-3-instrument-four-steps.md` recommends NO section 46.3 repair of E2-3: both oracle branches
fire on BTC-USD at UTC hours (not case (a)), the verdict rests on `cost_resolved_bps`, which the system produces (not
case (c)), and its FAIL is the trustworthy half of a complete, unsound oracle (Barr et al. 2015, IEEE TSE 41(5)).

Ledger addendum 491 and CL-1044's own text say a 24-hour venue "can never satisfy" E2-3. That is the claim a section
46.3 REMOVAL under case (a) would cite. These tests pin the opposite on the shipped oracle and the shipped run record,
changing neither (R3): only `cost_resolved_bps` on a COPY of the record is set per bucket.
"""
from __future__ import annotations

import copy

import pytest

from adaptive_apex.scenarios.apex_harness import run_scenario
from adaptive_apex.scenarios.family_e import e2_3_oracle


@pytest.fixture(scope="module")
def e2_3_record():
    return run_scenario("E2-3").record


def _with_costs(record, utc_10: float, utc_22: float):
    rec = copy.deepcopy(record)
    bucket_of = rec.stressor_params["bucket_of"]
    for e in rec.evaluations:
        bucket = bucket_of.get(e.tick)
        if bucket == "UTC_10":
            e.cost_resolved_bps = utc_10
        elif bucket == "UTC_22":
            e.cost_resolved_bps = utc_22
    return rec


def test_twin_a_24h_venue_passes_e2_3_once_its_cost_varies_by_hour(e2_3_record):
    """GREEN TWIN. The cost wider at the hour E2-3 injects the wider quote (22 UTC) PASSES, on Kraken, at UTC hours.

    So E2-3 is satisfiable on the instrument it runs: addendum 491's "Kraken crypto can never satisfy E2-3" reads the
    stressor sentence (S1), not the oracle (S4). A section 46.3 removal on the ground that no branch can fire is false.
    """
    assert {e.instrument for e in e2_3_record.evaluations} == {"BTC-USD"}
    assert set(e2_3_record.stressor_params["bucket_of"].values()) == {"UTC_10", "UTC_22"}
    assert e2_3_oracle(_with_costs(e2_3_record, 80.0, 90.0)).passed


def test_plant_a_flat_cost_fails_e2_3_class_3(e2_3_record):
    """RED PLANT. One figure at both hours (Apex today, 80 bp) FAILS class 3: the true verdict E2-3 records."""
    result = e2_3_oracle(_with_costs(e2_3_record, 80.0, 80.0))
    assert not result.passed
    assert result.failure_class == 3


def test_recorded_limit_the_oracle_passes_a_reversed_cost(e2_3_record):
    """RECORDED LIMIT, not a requirement: a cost HIGHER where the injected quote is NARROWER also PASSES.

    The oracle checks only that two buckets differ, so it is not sound for S2 ("The spread used varies with the time
    of day where the observations do"); CL-1455 carries this with the coupled finding that the injected direction
    (wide at 22 UTC) is unconfirmed on Kraken. If the oracle is ever made direction-aware under ARCH-06 section 51,
    THIS TEST SHOULD START FAILING and be retired deliberately in that act, never edited to pass.
    """
    assert e2_3_oracle(_with_costs(e2_3_record, 90.0, 80.0)).passed


# --- R-CL1455-1 (F85 / CL-1455), PROVISIONAL: recommendation E4, the tripwire --------------------------------------

_TRIPWIRE = (
    "a time-of-day cost now exists: E2-3's two hours resolve different costs. E2-3's PASS is NOT evidence of S2 "
    "until CL-1455's ARCH-06 section 51 amendment (the oracle made direction-aware AND the injected hours taken from "
    "the venue's own matched record, quoted spreads observing both hours on the SAME days, across more than one "
    "regime; research/R-CL1455-1-e2-3-oracle-direction-four-steps.md sections 3.2 and 4.1) is ruled. Retire this "
    "test in that act, never edit it to pass.")


def _cost_by_hour(record) -> dict:
    bucket_of = record.stressor_params["bucket_of"]
    out: dict = {}
    for e in record.evaluations:
        out.setdefault(bucket_of.get(e.tick), set()).add(e.cost_resolved_bps)
    return out


def _hours_resolve_one_cost(record) -> bool:
    return len({c for costs in _cost_by_hour(record).values() for c in costs}) == 1


def test_tripwire_e2_3_hours_resolve_one_cost_until_cl1455_is_ruled(e2_3_record):
    """TRIPWIRE (R-CL1455-1, E4). E2-3's two hours resolve ONE cost today. The first build of a time-of-day cost turns
    this red, and its message says why that PASS cannot yet be cited: the oracle passes a reversed cost
    (`test_recorded_limit_the_oracle_passes_a_reversed_cost`) and the injected direction is unconfirmed on Kraken.

    What it does that `test_scenario_results_apex.py::test_e2_3_reaches_its_substantive_branch_not_its_guard_rail`
    does not: that test pins the figure (80 bp) and stops any time-of-day build without a reason tied to E2-3's
    soundness; this one fires only on an hour-varying cost (a fee change alone does not trip it) and carries the
    precondition the build must meet first."""
    assert set(_cost_by_hour(e2_3_record)) == {"UTC_10", "UTC_22"}
    assert _hours_resolve_one_cost(e2_3_record), _TRIPWIRE


def test_plant_the_tripwire_fires_on_an_hour_varying_cost(e2_3_record):
    """RED PLANT for the tripwire: an hour-varying cost on E2-3's own record is read as tripped, in either direction,
    and a flat one at another figure is not (a fee change is not a time-of-day cost)."""
    assert not _hours_resolve_one_cost(_with_costs(e2_3_record, 80.0, 90.0))
    assert not _hours_resolve_one_cost(_with_costs(e2_3_record, 90.0, 80.0))
    assert _hours_resolve_one_cost(_with_costs(e2_3_record, 160.0, 160.0))
