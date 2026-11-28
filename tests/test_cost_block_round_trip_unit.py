"""A published cost block's round trip is the ROUND TRIP — fault `CL-207`.

Cluster `F10-LOOP-COST-INPUT`, its last open row, folded 2026-10-13.

WHAT WAS WRONG
===============
`prospecting/cost_coverage.coverage_for` asked the registry for `side="BUY"`
alone, and `cost_block`'s PRICED branch published that single leg as
`round_trip_bps` and `round_trip`. Reproduced on HEAD before the fix, against
`testing/cost_dial.resolve_cost_dial` at USD 1,000 as of 2026-10-12:

    CHFZAR.FOREX   20.8545  against  41.7090
    BTC-USD        80.0     against  160.0
    XRP-USD        80.0     against  160.0
    ISUS           20.0     against  40.0
    AMD.US          3.78    against  7.7782

Exactly one half on all five. The MEASURED branch beside it published a genuine
round trip, so ONE key carried two units depending on which branch wrote it.

WHAT THESE TESTS PIN, AND WHY EACH ONE EXISTS
==============================================
The agreement with T2's oracle is the load-bearing one, and it is pinned
HONESTLY: both paths end in the same `CostRegistry.price()`, so it proves the
two readers ask the SAME QUESTION — which is precisely what `CL-207` says
failed — and it is not an independent validation of the registry's figures.

The rest exist because the obvious fix is wrong. Doubling the buy leg was
measured on 2026-10-13 to understate the round trip by up to **17.9%** (AMD.US
at USD 100,000), always in the permissive direction, because SEC Section 31 and
FINRA TAF are SELL-only. So a test that only asked "is it bigger than one leg"
would pass the broken fix.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.prospecting.cost_coverage import (
    ABSENT,
    BLOCK_NOTIONAL_USD,
    PRICED,
    REGISTRY,
    SIZE_GRID_USD,
    RowCoverage,
    band_from_block,
    cost_block,
    coverage_for,
    publish_cost_blocks,
)
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial

#: The day every figure in this file is resolved at. `R1 — chosen a priori`:
#: the day `CL-207` was measured by the F10 session, so the numbers in this
#: module's docstrings and these assertions are the same measurement.
AS_OF = dt.date(2026, 10, 12)

#: Share prices for the per-share (IBKR tiered) US equity schedules, which
#: refuse without one. **Not a market quote and not used as one** — a per-share
#: fee is a function of price, so these are stated inputs chosen to put each
#: name in its own order of magnitude. Any price gives the same verdict here:
#: every assertion is a RELATIONSHIP between two readers given the same input.
SHARE_PRICES = {"AMD.US": 160.0, "CHRW.US": 100.0,
                "AIQUY.US": 30.0, "ATEYY.US": 12.0}


def _registered_rows(registry):
    """Every (instrument, venue) the registry holds a schedule for AS OF this
    file's day, as targeting-table rows. The WHOLE registry, never a sample —
    ten pairs today, and a schedule added tomorrow is covered without an edit
    here.

    *Dated 2026-10-16 (F12, addendum 772).* "Added tomorrow" has to be read
    bitemporally: SPY.US, EURUSD.FOREX and XAUUSD.FOREX were registered that
    day EFFECTIVE that day, and at this file's frozen `AS_OF` (2026-10-12) the
    registry correctly answers `CostScheduleAbsent` for them — so a row set
    that ignored effective dates read three ABSENT blocks and nine of these
    tests went RED for no defect. The rows are now the pairs with a schedule
    COVERING `AS_OF`, which is what "the registry holds a schedule for" means
    on a dated registry. No assertion below changed."""
    return [{"instrument": i, "venue": v, "asset_class": "registered"}
            for i, v in sorted({(s.instrument_id, s.venue)
                                for s in registry.schedules
                                if s.effective_from <= AS_OF
                                and (s.effective_to is None
                                     or AS_OF < s.effective_to)})]


def _blocks_at(size, registry):
    return publish_cost_blocks(_registered_rows(registry), as_of=AS_OF,
                               notional_usd=size, share_prices=SHARE_PRICES,
                               registry=registry)


# --------------------------------------------- the agreement with T2's oracle

@pytest.mark.parametrize("size", SIZE_GRID_USD)
def test_a_priced_block_equals_T2s_OWN_dial_at_the_same_notional(size):
    """**The invariant `CL-207` is the absence of.**

    `cost_source == "registry"` is supposed to mean *the order edge can price
    this* — the construction `cell_cost` relies on so that creation and T2
    cannot disagree on priceability (addendum 685). A block whose round trip
    is half T2's breaks that by exactly a factor of two.

    Honest about what it proves: both readers resolve through the same
    registry, so this is an agreement between two READERS and not a second
    measurement of a fee.
    """
    reg = build_default_registry()
    blocks = _blocks_at(size, reg)
    assert blocks, "the registry holds no schedules; this measures nothing"
    checked = 0
    for (inst, _venue), block in blocks.items():
        dial = resolve_cost_dial(instrument=inst, on=AS_OF, notional_usd=size,
                                 registry=reg,
                                 share_price_usd=SHARE_PRICES.get(inst))
        assert isinstance(dial, CostDial), (
            f"{inst} at USD {size:.0f}: the block is {block['status']} but "
            f"T2's dial refused — {getattr(dial, 'reason', '')}. A block that "
            "says PRICED while the order edge cannot price it is the "
            "disagreement cost_source=='registry' is supposed to rule out")
        assert block["status"] == PRICED and block["source"] == REGISTRY
        assert block["round_trip_bps"] == pytest.approx(
            dial.at_notional["total_round_trip_bps"], abs=1e-9), (
            f"{inst} at USD {size:.0f}: block {block['round_trip_bps']} "
            f"against T2's {dial.at_notional['total_round_trip_bps']}")
        checked += 1
    assert checked == len(blocks)


def test_the_round_trip_is_the_two_legs_SUMMED_and_both_are_published():
    """A reader must not have to halve or double anything to get a leg.

    Perold (1988) measures cost per EXECUTION against the decision price — the
    one-way unit — while Novy-Marx & Velikov report the ROUND TRIP for a
    strategy. Both are legitimate; the block now states each one rather than
    letting a consumer derive it from the other.
    """
    reg = build_default_registry()
    for size in SIZE_GRID_USD:
        for (inst, _v), b in _blocks_at(size, reg).items():
            assert b["buy_bps"] is not None and b["sell_bps"] is not None, (
                f"{inst} at USD {size:.0f}: a PRICED block must publish both "
                "legs")
            assert b["buy_bps"] + b["sell_bps"] == pytest.approx(
                b["round_trip_bps"], abs=1e-9), f"{inst} at USD {size:.0f}"


def test_the_round_trip_is_NOT_one_leg_which_is_the_fault_itself():
    """The regression guard, stated as the fault's own measurement."""
    reg = build_default_registry()
    blocks = _blocks_at(1_000.0, reg)
    for (inst, _v), b in blocks.items():
        assert b["round_trip_bps"] != pytest.approx(b["buy_bps"], abs=1e-9), (
            f"{inst}: the round trip equals the BUY leg — this is CL-207")
    # the five figures from the fault row, reproduced the right way up
    expected = {"CHFZAR.FOREX": 41.709, "BTC-USD": 160.0, "XRP-USD": 160.0,
                "ISUS": 40.0, "AMD.US": 7.7781875}
    seen = {i: b["round_trip_bps"] for (i, _v), b in blocks.items()}
    for inst, rt in expected.items():
        assert seen[inst] == pytest.approx(rt, abs=1e-6), (
            f"{inst}: {seen[inst]} against the fault row's {rt}")


def test_the_round_trip_is_NOT_the_buy_leg_DOUBLED_where_the_legs_differ():
    """**The test that fails the obvious fix.**

    `2 x BUY` is wrong wherever a leg is side-dependent, and in this registry
    that is every US equity: SEC Section 31 and FINRA TAF are SELL-only, both
    primary-sourced and dated in `execution/cost_registry.py`. Measured
    2026-10-13, `2 x buy` against `buy + sell`: AMD.US -2.81% at USD 1,000 and
    **-17.95% at USD 100,000**, CHRW.US -2.65% / -10.18%, AIQUY.US -1.11% /
    -1.38%, ATEYY.US -0.54% / -0.55%. Zero on the fx crosses, BTC-USD, XRP-USD
    and ISUS, whose legs genuinely are symmetric — so a test that looked only
    at crypto would have passed the doubling.
    """
    reg = build_default_registry()
    asymmetric = 0
    for size in SIZE_GRID_USD:
        for (inst, _v), b in _blocks_at(size, reg).items():
            if b["buy_bps"] == pytest.approx(b["sell_bps"], abs=1e-9):
                continue
            asymmetric += 1
            assert b["round_trip_bps"] != pytest.approx(
                2.0 * b["buy_bps"], abs=1e-9), (
                f"{inst} at USD {size:.0f}: the round trip is the buy leg "
                "doubled, but this schedule's legs are not symmetric")
            assert b["round_trip_bps"] > 2.0 * b["buy_bps"], (
                f"{inst} at USD {size:.0f}: the sell leg is the DEARER one "
                "here (sell-only regulatory fees), so doubling the buy leg "
                "understates the round trip — the permissive direction")
    assert asymmetric >= 8, (
        f"only {asymmetric} asymmetric-leg cells found; this test cannot "
        "distinguish the doubling from the sum without them")


def test_the_fraction_and_the_bps_are_the_same_number():
    """Two published fields, one quantity. `scripts/mc_hunt_by_shape.py`
    sniffs the unit off the magnitude (`* 1e4 if round_trip < 1`), so a drift
    between these two would be read as a unit rather than as an error."""
    reg = build_default_registry()
    for size in SIZE_GRID_USD:
        for (inst, _v), b in _blocks_at(size, reg).items():
            assert b["round_trip"] == pytest.approx(
                b["round_trip_bps"] / 1e4, rel=0, abs=1e-15), inst


# ----------------------------------------- never a halved number, never a zero

def test_a_coverage_row_carrying_ONLY_a_buy_leg_publishes_NO_round_trip():
    """Half a round trip is not a fallback for a round trip.

    Chen & Velikov (2023) name the direction: the spread is *"a lower bound
    trading cost"*, so publishing a leg where a round trip is expected errs
    PERMISSIVELY — it admits cells. The block says so and carries no number.
    """
    leg_only = RowCoverage(
        "FOO-USD", "kraken", "crypto", PRICED,
        points_bps={BLOCK_NOTIONAL_USD: 80.0},
        floors_bps={BLOCK_NOTIONAL_USD: 80.0},
        band_resolved=False, schedule="FOO/kraken v1")
    b = cost_block(leg_only)
    assert b["round_trip_bps"] is None and b["round_trip"] is None
    assert b["round_trip"] != 0.0 and b["round_trip_bps"] != 0.0
    assert "sell leg was not resolved" in b["reason"]
    assert "Half a round trip is not published as one" in b["reason"]
    assert b["basis"], "R1: a block's basis is never blank"


def test_a_notional_off_the_grid_is_a_declared_absence_and_not_a_zero():
    """The pre-existing branch, re-pinned because its reason moved."""
    reg = build_default_registry()
    rows = _registered_rows(reg)
    odd = 777.0
    assert odd not in SIZE_GRID_USD
    for (inst, _v), b in publish_cost_blocks(
            rows, as_of=AS_OF, notional_usd=odd, share_prices=SHARE_PRICES,
            registry=reg).items():
        assert b["round_trip_bps"] is None, inst
        assert "has no ROUND TRIP at 777 USD" in b["reason"], inst
        assert "not one the coverage pass priced" in b["reason"], inst


def test_an_ABSENT_row_carries_no_leg_and_no_round_trip():
    """A row the registry refuses gains no numbers from this fold."""
    b = cost_block(RowCoverage("NOPE", "kraken", "crypto", ABSENT,
                               reason="no schedule"))
    for key in ("round_trip_bps", "round_trip", "buy_bps", "sell_bps"):
        assert b[key] is None, key


# ------------------------------------------------------- the band, unchanged

def test_a_PRICED_block_still_answers_NO_to_R6_and_G08_is_untouched():
    """The round trip is now right and the WIDTH is still not plumbed. This
    fold must not turn a correct point estimate into a band — `G08`'s refusal
    is the same refusal it was."""
    reg = build_default_registry()
    for (inst, _v), b in _blocks_at(BLOCK_NOTIONAL_USD, reg).items():
        assert b["can_answer_r6"] is False, inst
        assert b["width_bps"] is None, inst
        assert band_from_block(b) is None, (
            f"{inst}: a registry-priced block must support no band, or a "
            "point estimate is being read as one")


def test_the_round_trip_floor_is_the_two_floors_SUMMED_not_one_doubled():
    """`worst_case_floor_bps` is *a LOWER BOUND on the worst case*, and a sum
    of lower bounds is a lower bound on the sum. Doubling the buy leg's floor
    would be wrong in the same direction as doubling its point: measured
    2026-10-13, the SELL floor is the higher of the two on every US equity
    schedule."""
    from adaptive_apex.execution.cost_surface import surface
    reg = build_default_registry()
    seen_asymmetric = 0
    for c in coverage_for(_registered_rows(reg), as_of=AS_OF,
                          share_prices=SHARE_PRICES, registry=reg):
        assert c.status == PRICED, c.instrument
        for size in SIZE_GRID_USD:
            sell = surface(instrument_id=c.instrument, venue_id=c.venue,
                           account_class="retail_spot", side="SELL_TO_CLOSE",
                           size_usd=size, as_of=AS_OF, known_by=None,
                           share_price_usd=SHARE_PRICES.get(c.instrument),
                           registry=reg, fee_state_root=None)
            assert c.round_trip_floors_bps[size] == pytest.approx(
                c.floors_bps[size] + sell.worst_case_floor_bps, abs=1e-9), (
                f"{c.instrument} at USD {size:.0f}: the round-trip floor must "
                "be the two legs' floors summed")
            # the floor of a round trip is at least its point
            assert c.round_trip_floors_bps[size] >= c.round_trip_bps_by_size[size]
            if sell.worst_case_floor_bps != pytest.approx(
                    c.floors_bps[size], abs=1e-9):
                seen_asymmetric += 1
                assert c.round_trip_floors_bps[size] != pytest.approx(
                    2.0 * c.floors_bps[size], abs=1e-9), (
                    f"{c.instrument} at USD {size:.0f}: the round-trip floor "
                    "is the buy floor doubled, but the legs' floors differ")
    assert seen_asymmetric >= 8, (
        f"only {seen_asymmetric} cells have asymmetric leg floors; this test "
        "cannot distinguish the sum from the double without them")


def test_a_round_trip_band_is_RESOLVED_only_when_BOTH_legs_are():
    """A sum whose second term has an unresolved width has an unresolved
    width. On every registered schedule the two legs agree on `resolved`
    today (measured 2026-10-13), so this tightening moves no live verdict —
    it closes the day one of them does not."""
    reg = build_default_registry()
    from adaptive_apex.execution.cost_surface import surface
    for c in coverage_for(_registered_rows(reg), as_of=AS_OF,
                          share_prices=SHARE_PRICES, registry=reg):
        legs = [surface(instrument_id=c.instrument, venue_id=c.venue,
                        account_class="retail_spot", side=side,
                        size_usd=SIZE_GRID_USD[-1], as_of=AS_OF,
                        known_by=None,
                        share_price_usd=SHARE_PRICES.get(c.instrument),
                        registry=reg, fee_state_root=None)
                for side in ("BUY", "SELL_TO_CLOSE")]
        assert c.band_resolved is (legs[0].resolved and legs[1].resolved), (
            f"{c.instrument}: band_resolved={c.band_resolved} against legs "
            f"{[leg.resolved for leg in legs]}")
        union = list(legs[0].unmeasured)
        for name in legs[1].unmeasured:
            if name not in union:
                union.append(name)
        assert list(c.unmeasured) == union, (
            f"{c.instrument}: the unmeasured set must be the union over both "
            "legs — a component unmeasured on the sell side is unmeasured in "
            "the round trip")
