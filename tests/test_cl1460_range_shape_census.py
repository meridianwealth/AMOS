r"""CL-1460 (F10): the spread-distribution tripwire fired, and the question it
reopened is answered by the statistic the refusal actually rests on.

`G33 CP-RANGE-BIAS` refused the uniform range correction `(n+1)/(n-1)`
because the samples are not uniform. Its evidence, 2026-10-03, was that the
median of three reads sat at an endpoint of their range in 38 of 38 resolved
rows, *"because two of every three reads are IDENTICAL"*. The live-lane
tripwire in `tests/test_band_bound_is_declared.py` re-tested the ENDPOINT
statistic, a proxy: a book that sits at one tick and sometimes widens by tens
of ticks gives interior medians whenever two widenings land in one read,
while being further from uniform, not nearer.

`per_instrument_cost.range_shape_census` tests the premise itself: given each
resolved row's own [min, max] in its state unit, how many rows would carry a
tie if the reads were iid uniform on that range, against how many do. The
plant is an excursion world (a point mass at the floor plus heavy-tailed
widenings, interior medians present) and must read REFUTED; its twin is a
uniform world on the same path and must read NOT REFUTED, because that is the
world in which the correction would apply and the tripwire must fire.
"""
from __future__ import annotations

import math
import random

import pytest

from adaptive_apex.execution import per_instrument_cost as pic


def _row(ticks, unit="tick"):
    tick_bps = 0.5
    raw = [t * tick_bps for t in ticks]
    row = {"quoted_spread_bps_samples": raw,
           "quoted_spread_width_bps": ((max(raw) - min(raw)) / 2.0
                                       if max(raw) > min(raw) else None)}
    if unit == "tick":
        row["quoted_spread_tick_samples"] = list(ticks)
        row["tick_size_bps_samples"] = [tick_bps] * len(ticks)
    return row


def _excursion_world(seed, n_rows=300):
    """At the floor most reads; a read widens with probability 0.3 by a
    heavy-tailed number of ticks (Pareto, alpha 1.2), capped at 400."""
    rng = random.Random(seed)
    rows = []
    for _ in range(n_rows):
        floor = rng.choice((1, 1, 1, 2, 5))
        ticks = [floor + (min(400, int(rng.paretovariate(1.2) * 3))
                          if rng.random() < 0.3 else 0) for _ in range(3)]
        rows.append(_row(ticks))
    return rows


def _uniform_world(seed, n_rows=300):
    rng = random.Random(seed)
    rows = []
    for _ in range(n_rows):
        a = rng.randint(1, 20)
        k = rng.randint(2, 60)
        rows.append(_row([rng.randint(a, a + k) for _ in range(3)]))
    return rows


# ------------------------------------------------------------ plant and twin

def test_an_EXCURSION_world_with_interior_medians_is_still_REFUTED():
    """RED plant: the old endpoint proxy says "reopen" here, and it is wrong."""
    rows = _excursion_world(1460)
    c = pic.range_shape_census(rows)
    assert c["interior_medians"] > 0, "the plant must carry interior medians"
    assert c["verdict"] == "REFUTED", c
    assert c["ties_observed"] > c["ties_expected_if_uniform"]


def test_a_UNIFORM_world_reads_NOT_REFUTED_so_the_tripwire_can_still_fire():
    """GREEN twin: the world the correction is derived for must not be refused."""
    for seed in (1460, 20261221, 7):
        c = pic.range_shape_census(_uniform_world(seed))
        assert c["verdict"] == "NOT REFUTED", (seed, c)


# ------------------------------------------------------------ the arithmetic

@pytest.mark.parametrize("n,k", [(3, 1), (3, 2), (3, 7), (4, 3), (5, 9), (2, 4)])
def test_the_tie_probability_is_EXACT_against_enumeration(n, k):
    import itertools
    hits = ties = 0
    for xs in itertools.product(range(k + 1), repeat=n):
        if min(xs) == 0 and max(xs) == k:
            hits += 1
            ties += len(set(xs)) < n
    assert pic.uniform_tie_probability(n=n, k=k) == pytest.approx(ties / hits)


def test_three_reads_tie_with_probability_one_over_k():
    for k in (1, 2, 5, 40):
        assert pic.uniform_tie_probability(n=3, k=k) == pytest.approx(1.0 / k)


def test_the_tail_is_the_EXACT_poisson_binomial_not_a_normal_approximation():
    ps = [0.5, 0.25, 0.1]
    # P(T >= 2) by enumeration
    want = 0.0
    import itertools
    for bits in itertools.product((0, 1), repeat=3):
        if sum(bits) >= 2:
            want += math.prod(p if b else 1 - p for p, b in zip(ps, bits))
    assert pic.poisson_binomial_upper_tail(ps, 2) == pytest.approx(want)
    assert pic.poisson_binomial_upper_tail(ps, 0) == pytest.approx(1.0)
    assert pic.poisson_binomial_upper_tail(ps, 4) == 0.0


# ------------------------------------------------------------ what it refuses

def test_an_unresolved_or_raw_row_is_COUNTED_and_never_enters_the_test():
    rows = [_row([3, 3, 3]), _row([2, 9, 9], unit="raw"), _row([1, 1, 4])]
    c = pic.range_shape_census(rows)
    assert c["rows"] == 3
    assert c["unresolved"] == 1
    assert c["raw_unit_resolved"] == 1
    assert c["resolved_in_state_units"] == 1


def test_no_resolved_state_rows_is_NO_EVIDENCE_never_a_pass():
    c = pic.range_shape_census([_row([3, 3, 3])])
    assert c["verdict"] == "NO EVIDENCE"
    assert c["p_value"] is None


def test_the_alpha_is_declared_on_the_record_with_its_basis():
    c = pic.range_shape_census(_excursion_world(3))
    assert c["alpha"] == pic.RANGE_SHAPE_ALPHA
    assert "chosen a priori" in pic.RANGE_SHAPE_ALPHA_BASIS


def test_the_census_reports_the_OLD_endpoint_statistic_beside_the_premise():
    """Both halves on the record: a reader sees the proxy moved and why it
    does not decide."""
    c = pic.range_shape_census(_excursion_world(11))
    for key in ("interior_medians", "endpoint_medians", "three_or_more_states"):
        assert key in c
    assert c["endpoint_medians"] + c["interior_medians"] == c["resolved_in_state_units"]


def test_the_row_basis_no_longer_states_a_FROZEN_pooled_count_as_present_fact():
    """The 2026-10-03 pooled figures are dated where they are quoted, and the
    basis names the census that re-tests them."""
    basis = pic.fold_samples(
        [{"quoted_spread_bps": v, "half_spread_bps": v / 2.0,
          "all_in_round_trip_bps": 160.0 + v, "profile": {},
          "fee_tier": {"taker_bps": 80.0}} for v in (10.0, 11.0, 14.0)],
        interval_s=1.2)["spread_dispersion_basis"]
    assert "measured 2026-10-03" in basis
    assert "range_shape_census" in basis
    assert "two of every three reads are IDENTICAL" not in basis
