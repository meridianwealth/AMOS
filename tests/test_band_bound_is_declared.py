r"""`G31 CP-COVERAGE-CONSUMERS` — one name, two statistics, and a gate that
could not tell them apart.

**THE AUDIT.** `G27` measured that `CostBand.worst_case_bps` is `point + u_c`
and covers **57.08% / 57.43%** of the range (simulated) while being named a
worst case, then deliberately re-pointed no caller — which gates want a 1-sigma
dispersion and which want a coverage interval is a decision per gate. This row
is that audit.

**WHAT IT FOUND.** Exactly one consumer DECIDES against the figure —
`research/cost_abstain.py`'s `cost_verdict`, which reads it as `hi` and returns
PASS / FAIL / NOT SURE. Everything else either reads
`worst_case_floor_bps` as a floor (`prospecting/cost_coverage.py`, correct), or
reports it (`scripts/loop_background.py`'s abstain message), or asserts the
arithmetic (the MC gates, which want `point + u_c` by definition).

**AND THE DECIDING CONSUMER ACCEPTED TWO BAND TYPES THAT DISAGREED ABOUT THE
NAME.**

      cost_surface.CostBand        worst_case_bps = point + u_c
                                   a STANDARD UNCERTAINTY; 57.7% of a
                                   rectangular range

      cost_abstain.MeasuredBand    worst_case_bps = point + (max - min)/2
                                   HALF THE OBSERVED RANGE, which
                                   per_instrument_cost's own basis string calls
                                   *"a crude scale estimate ... not a sigma
                                   claim"*

So the same comparison applied **two different strictnesses depending on which
object arrived**, through a duck-typed interface, with nothing recording which.
A cell evaluated against a `CostBand` was PASSED whenever its edge cleared a
57% interval. Measured on the live XRP band: an edge of 87.149 bps, between
`point + u_c` = 85.2336 and the bound = 89.0649, **returned PASSED before this
row and returns NOT SURE after it.**

**THE REPAIR.** A band must DECLARE `bound_bps` and `bound_basis`. There is
deliberately **no fallback to `worst_case_bps`**: a band that cannot say what
its bound is cannot be decided against, and guessing is how the asymmetry got
in. `MeasuredBand.bound_bps` equals its `worst_case_bps`, so the live path is
unchanged; `CostBand.bound_bps` is the `k = sqrt(3)` coverage bound, which is
the correction.

**WHAT IS NOT REPAIRED HERE, AND IT IS FILED.** The half-range is a BIASED-LOW
estimator of a half-width: for `n` samples the range has expectation
`m(n-1)/(n+1)`, so the half-range understates by `(n+1)/(n-1)` — **2.00x at
n = 3 and 1.18x at n = 12**, both confirmed by simulation against the closed
form, and the estate holds rows at both. Correcting a registered width is a
cost act, so it is `G33 CP-RANGE-BIAS` and not this row.
"""
from __future__ import annotations

import datetime as dt
import math
import random
import statistics

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.execution.cost_surface import GUM_K_RECTANGULAR, surface
from adaptive_apex.research.cost_abstain import (
    CostAbstainMisuse,
    MeasuredBand,
    cost_verdict,
)
from adaptive_apex.research.robustness_gate import DoorState

AS_OF = dt.date(2026, 10, 2)


def live_band(instrument="XRP-USD"):
    return surface(instrument_id=instrument, venue_id="kraken",
                   account_class="retail_spot", side="BUY", size_usd=10_000.0,
                   as_of=AS_OF, registry=build_default_registry(),
                   fee_state_root=None)


# ------------------------------------------- both bands declare their bound

def test_BOTH_band_types_declare_a_bound_and_a_basis():
    for b in (live_band(), MeasuredBand(point_bps=200.0, width_bps=50.0)):
        assert isinstance(b.bound_bps, float)
        assert b.bound_basis, type(b).__name__


def test_the_two_bases_are_DIFFERENT_which_is_the_whole_finding():
    """If these ever read the same, one band is lying about its statistics."""
    cb = live_band().bound_basis
    mb = MeasuredBand(point_bps=200.0, width_bps=50.0).bound_basis
    assert cb != mb
    assert "expanded uncertainty" in cb and "sqrt(3)" in cb
    assert "half the observed range" in mb and "NOT a sigma" in mb


def test_the_CostBand_bound_is_the_COVERAGE_bound_not_its_worst_case():
    b = live_band()
    assert b.bound_bps == pytest.approx(b.coverage_bound_bps())
    assert b.bound_bps > b.worst_case_bps
    assert b.bound_bps == pytest.approx(
        b.point_bps + GUM_K_RECTANGULAR * b.width.bps)


def test_the_MeasuredBand_bound_EQUALS_its_worst_case_so_the_live_path_is_unchanged():
    """The repair must not silently re-strict the path that is actually in
    use. `band_from_block` returns a `MeasuredBand`, so this is what
    `scripts/loop_background.py` decides against today."""
    m = MeasuredBand(point_bps=200.0, width_bps=50.0)
    assert m.bound_bps == pytest.approx(m.worst_case_bps)


# ------------------------------------------- the correction, demonstrated

def test_an_edge_between_u_c_and_the_BOUND_is_NOT_SURE_where_it_once_PASSED():
    """**The material consequence, on the live registry.** This is the cell
    that was being passed on a 57% interval."""
    b = live_band()
    edge = (b.worst_case_bps + b.bound_bps) / 2.0
    assert b.worst_case_bps < edge < b.bound_bps
    v = cost_verdict(edge_bps=edge, band=b)
    assert v.not_sure is True, (
        "an edge inside the coverage band is being decided, not parked")
    assert v.state is DoorState.CANNOT_EVALUATE


def test_an_edge_above_the_BOUND_still_passes():
    b = live_band()
    v = cost_verdict(edge_bps=b.bound_bps * 2.0, band=b)
    assert v.state is DoorState.PASSED


def test_an_edge_below_the_best_case_still_fails():
    b = live_band()
    v = cost_verdict(edge_bps=-1.0, band=b)
    assert v.state is DoorState.FAILED


def test_the_recorded_basis_NAMES_which_strictness_was_applied():
    """A verdict nobody can audit after the fact is the thing this row
    repaired. Both band types must leave their basis on the record."""
    for b in (live_band(), MeasuredBand(point_bps=200.0, width_bps=50.0)):
        v = cost_verdict(edge_bps=b.bound_bps * 3.0, band=b)
        assert "Bound basis:" in v.basis, type(b).__name__


# ------------------------------------------- no guessing

def test_a_band_without_a_declared_bound_is_REFUSED_with_no_fallback():
    class Nameless:
        resolved = True
        point_bps = 100.0
        best_case_bps = 90.0
        worst_case_bps = 110.0        # present, and says nothing about itself

    with pytest.raises(CostAbstainMisuse, match="does not declare"):
        cost_verdict(edge_bps=200.0, band=Nameless())


def test_the_refusal_EXPLAINS_the_asymmetry_rather_than_just_refusing():
    class Nameless:
        resolved = True
        point_bps = 100.0
        best_case_bps = 90.0
        worst_case_bps = 110.0

    try:
        cost_verdict(edge_bps=200.0, band=Nameless())
    except CostAbstainMisuse as exc:
        msg = str(exc)
        assert "coverage bound" in msg and "1-sigma" in msg
        assert "G31" in msg


def test_an_UNRESOLVED_band_still_abstains_before_the_bound_is_read():
    """Order matters: a band with no width must return BAND_UNRESOLVED rather
    than raising on a missing bound. The unmeasured state is a verdict, not a
    misuse."""
    v = cost_verdict(edge_bps=10.0,
                     band=MeasuredBand(point_bps=200.0, width_bps=None))
    assert v.unmeasured is True
    assert v.state is DoorState.CANNOT_EVALUATE


# ------------------------------------------- the filed bias, as arithmetic

def test_the_half_range_is_BIASED_LOW_and_the_factor_is_recorded():
    """`G33 CP-RANGE-BIAS`'s evidence, pinned here because this file is where
    the half-range's semantics are declared.

    For `n` draws from a bounded quantity the range has expectation
    `m(n-1)/(n+1)`, so the half-range understates the true half-width `m/2` by
    `(n+1)/(n-1)`. Simulated against the closed form at the two sample sizes
    the estate actually holds.
    """
    m, rng = 1.0, random.Random(3)
    for n, want_factor in ((3, 2.000), (12, 1.182)):
        sims = [(max(xs) - min(xs)) / 2.0
                for xs in ([rng.uniform(0, m) for _ in range(n)]
                           for _ in range(20_000))]
        got = statistics.fmean(sims)
        closed = m * (n - 1) / (2 * (n + 1))
        assert got == pytest.approx(closed, abs=5e-3), n
        assert (m / 2.0) / got == pytest.approx(want_factor, abs=0.03), n
        assert (n + 1) / (n - 1) == pytest.approx(want_factor, abs=1e-3)


def test_the_MeasuredBand_basis_POINTS_at_the_filed_row():
    """The bias must be discoverable from the band that carries it, or the row
    is the only record and a reader of the code will not find it."""
    mb = MeasuredBand(point_bps=200.0, width_bps=50.0).bound_basis
    assert "biased LOW" in mb
    assert "(n+1)/(n-1)" in mb
    assert "G33" in mb
