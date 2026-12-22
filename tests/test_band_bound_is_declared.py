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

**WHAT IS NOT REPAIRED HERE, AND IT IS FILED AS `G33 CP-RANGE-BIAS`.** The
half-range understates the half-width it is used as.

~~For `n` samples the range has expectation `m(n-1)/(n+1)`, so the half-range
understates by `(n+1)/(n-1)` — 2.00x at n = 3 and 1.18x at n = 12.~~
**CORRECTED 2026-10-03 when `G33` was built: that factor is UNIFORM-DERIVED and
the data refutes uniformity**, so quoting it here as the estate's bias was
importing a formula from outside the regime that justifies it — the error `G28`
had just removed from the impact form, repeated one day later in the fix for it.

Measured across the store: **65 rows have all three samples identical, 38 have
exactly two distinct values, and NOT ONE has three.** So every resolved width is
half of ONE observed difference between two book states, and the median sits
exactly at an endpoint of the range in 38 of 38 resolved cases against 7.6
expected under uniformity (P < 0.0001). A two-valued sample has no shape to
estimate.

What `G33` declared instead holds for ANY distribution: an observed range never
exceeds the true range, so the half-range is a **LOWER BOUND** on the
half-width.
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

def test_the_uniform_correction_is_ARITHMETICALLY_right_and_REFUTED_HERE():
    """**Renamed and re-pointed 2026-10-03 (`G33 CP-RANGE-BIAS`), and the
    rename is the finding.**

    ~~`test_the_half_range_is_BIASED_LOW_and_the_factor_is_recorded`~~ pinned
    `(n+1)/(n-1)` as *the* correction factor. **The arithmetic is right and the
    APPLICATION is not**: that factor is derived for a UNIFORM quantity, and
    the estate's samples are not uniform and not nearly. Quoting it as the
    estate's bias was importing a formula from outside the regime that
    justifies it — the same error `G28` had just removed from the impact form,
    committed one day later in the fix for it.

    Both halves are asserted here so neither can drift: the algebra holds, and
    the data refutes its use.

    *Dated note, 2026-12-21 (F10 / CL-1460, session A10): this tripwire FIRED*
    *and the question it reopened was answered, so (b) now tests the premise.*
    ~~(b) asserted every resolved width has its median at an endpoint~~: from
    release r20261207-0ba5bb7, 66 of 259 resolved rows have three distinct
    tick states. They are a book at one tick with occasional reads tens of
    ticks wide (ETH-USD reads 1 tick, then 27 or 104), which puts the median
    inside the range whenever two wide reads land together while moving
    FURTHER from uniform. The refusal's own evidence was the TIES ("two of
    every three reads are IDENTICAL"): 193 of those 259 rows carry a tie
    against 124.7 expected if reads were uniform on each row's own range,
    P ~ 7e-34. (b) now asserts `range_shape_census` reads REFUTED, and the
    tripwire fires when the TIES stop refuting uniformity; a uniform world
    reads NOT REFUTED (`tests/test_cl1460_range_shape_census.py`, the twin).
    `research/R-CL1460-range-shape-reopened.md`.
    """
    m, rng = 1.0, random.Random(3)

    # (a) the algebra is correct FOR A UNIFORM quantity
    for n, want_factor in ((3, 2.000), (12, 1.182)):
        sims = [(max(xs) - min(xs)) / 2.0
                for xs in ([rng.uniform(0, m) for _ in range(n)]
                           for _ in range(20_000))]
        got = statistics.fmean(sims)
        closed = m * (n - 1) / (2 * (n + 1))
        assert got == pytest.approx(closed, abs=5e-3), n
        assert (n + 1) / (n - 1) == pytest.approx(want_factor, abs=1e-3)

    # (b) and the estate's own samples are NOT uniform, so it may not be used.
    #     Under uniformity the middle of three draws is itself uniform on
    #     [min, max], so landing on an endpoint has probability zero. CL-561:
    #     a venue book's state is integer price ticks where the row carries
    #     that unit; exact bps can move as the same ticks sit at a new mid.
    import json
    import os
    store = os.path.join("data", "health", "per_instrument_cost.jsonl")
    if not os.path.exists(store):
        pytest.skip("no per-instrument cost store in this environment")
    from adaptive_apex.execution.per_instrument_cost import range_shape_census
    rows = []
    for line in open(store, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        if row.get("quoted_spread_width_bps") is None:
            continue
        rows.append(row)
    census = range_shape_census(rows)
    if census["verdict"] == "NO EVIDENCE":
        pytest.skip("no resolved widths in state units in this environment")
    assert census["verdict"] == "REFUTED", (
        f"{census['ties_observed']} of {census['resolved_in_state_units']} "
        f"resolved rows carry a tie against "
        f"{census['ties_expected_if_uniform']} expected if reads were uniform "
        f"on each row's own range (P = {census['p_value']:.3g}, alpha "
        f"{census['alpha']}); the ties no longer refute uniformity, so the "
        "distributional question (G33 CP-RANGE-BIAS) reopens")


def test_the_MeasuredBand_basis_declares_a_LOWER_BOUND_not_a_known_bias():
    """**Re-pointed 2026-10-03 (`G33`).** ~~`"biased LOW by (n+1)/(n-1)"`~~ —
    that factor is uniform-derived and the data refutes uniformity, so the
    basis now says the one thing that holds for ANY distribution: an observed
    range never exceeds the true range, so half of it is a LOWER BOUND."""
    mb = MeasuredBand(point_bps=200.0, width_bps=50.0).bound_basis
    assert "LOWER BOUND" in mb
    assert "NOT a sigma" in mb
    assert "G33" in mb
    # the refuted factor must not be quoted as though it applied
    assert "(n+1)/(n-1)" not in mb


# ------------------------------------------- the WIDTH's own declaration
#
# **These five pins exist because the break-test found nothing covering them.**
# `G33` changed `fold_samples` and FOUR of five planted defects came back GREEN:
# the refuted uniform correction applied anyway, the lower-bound declaration
# dropped, the basis stripped of "LOWER BOUND", and the distinct-sample count
# hidden. Code with no pin is code that ships its own reversal unnoticed.

def _folded(samples, interval_s=1.2):
    from adaptive_apex.execution.per_instrument_cost import fold_samples
    return fold_samples(
        [{"quoted_spread_bps": v, "half_spread_bps": v / 2.0,
          "all_in_round_trip_bps": 160.0 + v,
          "profile": {}, "fee_tier": {"taker_bps": 80.0}} for v in samples],
        interval_s=interval_s)


def test_the_width_is_EXACTLY_half_the_raw_range_and_is_NOT_rescaled():
    """**The refuted correction must not be applied.** `(n+1)/(n-1)` is
    uniform-derived and the data refutes uniformity, so scaling by it would
    import a formula from outside its regime."""
    row = _folded([10.0, 10.0, 14.0])
    assert row["quoted_spread_width_bps"] == pytest.approx(2.0)
    # the uniform correction at n=3 would double it
    assert row["quoted_spread_width_bps"] != pytest.approx(4.0)


def test_the_width_declares_itself_a_LOWER_BOUND():
    row = _folded([10.0, 10.0, 14.0])
    assert row["spread_width_is_lower_bound"] is True
    assert "LOWER BOUND ON THE HALF-WIDTH" in row["spread_dispersion_basis"]
    assert "NOT AN ESTIMATE" in row["spread_dispersion_basis"]


def test_the_basis_RECORDS_that_the_uniform_correction_is_refuted():
    """A reader who reaches for `(n+1)/(n-1)` must find the refutation at the
    figure, not only in the register."""
    basis = _folded([10.0, 10.0, 14.0])["spread_dispersion_basis"]
    assert "REFUTED" in basis
    assert "(n+1)/(n-1)" in basis, "the factor must be NAMED to be refused"
    assert "not uniform" in basis
    assert "P < 0.0001" in basis


def test_the_DISTINCT_sample_count_is_recorded_and_is_the_deciding_figure():
    """Two distinct values out of three is what makes the width half of ONE
    difference. If this is not recorded, a reader sees `n=3` and assumes three
    observations of a distribution."""
    assert _folded([10.0, 10.0, 14.0])["spread_distinct_samples"] == 2
    assert _folded([10.0, 11.0, 14.0])["spread_distinct_samples"] == 3
    # all-identical resolves NO width at all, which is addendum 485's rule
    row = _folded([10.0, 10.0, 10.0])
    assert row["quoted_spread_width_bps"] is None
    assert row["spread_distinct_samples"] == 1


def test_the_basis_NAMES_the_real_fix_rather_than_only_the_defect():
    """What would actually resolve this is more samples spaced so the touch
    moves — these are 1.2s apart and read the same book, which is addendum
    485's finding reappearing as a quantity."""
    basis = _folded([10.0, 10.0, 14.0])["spread_dispersion_basis"]
    assert "more samples" in basis
    assert "485" in basis
