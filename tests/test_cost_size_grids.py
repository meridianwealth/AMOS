"""`CL-217` — the venue-measurement size grid and the coverage grid are joined
by a CHECKED relation, not by a comment (fold of 2026-10-13; research note
`research/R-CL216-CL217-cost-notional-and-grids.md`).

The fault: `execution/per_instrument_cost.py` said its grid *"Matches
`prospecting/cost_coverage.SIZE_GRID_USD`"* while sharing 2 of its 5 sizes
with it, and each tuple was pinned by a test that never read the other.
"""
from __future__ import annotations

import inspect

from adaptive_apex.execution import per_instrument_cost as pic
from adaptive_apex.prospecting import cost_coverage as cc
from adaptive_apex.research import cell_cost


def test_every_coverage_size_has_a_measurement_size_beside_it():
    missing = set(cc.SIZE_GRID_USD) - set(pic.SIZE_GRID_USD)
    assert not missing, (
        f"coverage sizes with no measurement size: {sorted(missing)} — a "
        "coverage figure there has nothing measured to be read against")


def test_both_decision_notionals_are_measured():
    """The two sizes a cost is DECIDED at: the block's (USD 1,000) and
    creation's (USD 5,000, R-F10-1)."""
    assert cc.BLOCK_NOTIONAL_USD in pic.SIZE_GRID_USD
    assert cell_cost.CREATION_NOTIONAL_USD in pic.SIZE_GRID_USD


def test_the_block_notional_is_a_coverage_size():
    """A block is published at a size the coverage pass priced, else every
    registry block reads 'not resolved at this notional'."""
    assert cc.BLOCK_NOTIONAL_USD in cc.SIZE_GRID_USD


def test_the_measurement_grid_keeps_its_original_sizes():
    """Rows already in the store were measured at these; dropping one would
    make the next row incomparable with them."""
    assert {33.0, 1_000.0, 5_000.0, 25_000.0, 100_000.0} <= set(pic.SIZE_GRID_USD)


def test_the_grid_is_sorted_unique_and_positive():
    g = pic.SIZE_GRID_USD
    assert list(g) == sorted(set(g)) and all(s > 0 for s in g)


def test_the_measurement_walks_every_size_in_the_grid():
    rec = pic.measure_instrument(
        instrument="FOO-USD", venue_pair="FOOUSD",
        bids=[(99.0, 10_000.0)], asks=[(101.0, 10_000.0)],
        tier=pic.FeeTier(venue="kraken", taker_bps=80.0, maker_bps=40.0,
                         volume_30d=0.0, volume_currency="USD",
                         tier_floor_volume=0.0, next_fee_bps=None,
                         next_volume=None, source="test"),
        run_on="2026-10-13")
    assert [p["notional_usd"] for p in rec["profile"]] == list(pic.SIZE_GRID_USD)


def test_the_false_matching_claim_is_struck_and_the_relation_is_stated():
    src = inspect.getsource(pic)
    assert "~~Matches `prospecting/cost_coverage.SIZE_GRID_USD`~~" in src
    assert "CONTAINS the coverage grid" in src
