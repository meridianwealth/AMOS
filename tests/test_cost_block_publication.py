r"""`G09 CP-FABRIC-COST` step 1: the fabric PUBLISHES the cost block.

**THE GAP, NAMED BEFORE BUILDING (R3).** `scripts/loop_background.py` judged
every cell against `CLASS_COST` — one flat round-trip fraction per asset class,
`2 x 80 bps` for crypto. The fabric held the real figure and never handed it
over, and `research/cost_abstain.py` — R6's third verdict, fully built — had **no
caller anywhere outside its own test**.

**WHAT THE SYSTEM DID IN ITS ABSENCE.** Every crypto cell was judged at 160 bps
regardless of instrument. Measured over the 105 instruments the estate has now
sampled from Kraken's own public book: the all-in round trip runs **min 160.24,
median 193.66, max 13,373.70 bps, and 105 of 105 are DEARER than the constant**.
So the judge passed cells that could not pay their own spread, and it had no
third verdict at all — a cell whose edge sits inside the cost uncertainty was
decided rather than parked.

**WHY THIS WAS BUILDABLE TODAY AND NOT BEFORE.**
`prospecting/cost_coverage.py` set its own condition: *"`G09` becomes buildable
the day coverage is non-zero, and the estate can see that day arrive rather than
discover it."* On 2026-09-26 the registry priced **10 of 120** targeted rows,
intersection **zero**, and implementing addendum 363 step 8's pin literally — *"a
row without a cost block is not passed to creation"* — would have handed creation
NOTHING. Measured 2026-10-02: **105 of 120 (87.5%)** carry a venue-measured row.

**WHAT THIS ADDS THAT THE DONE-WHEN DOES NOT REQUIRE** (R3's test): the
done-when asks only that a cell inside its band returns NOT SURE. This also
keeps the ratified registry STRICTLY SENIOR to an observation, reports
`can_answer_r6` separately from the cost so a point cannot pose as a band, and
states a basis on every block including the absent ones.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.prospecting.cost_coverage import (
    ABSENT,
    BLOCK_NOTIONAL_USD,
    MEASURED,
    PRICED,
    REGISTRY,
    VENUE_MEASUREMENT,
    RowCoverage,
    block_report_line,
    cost_block,
    publish_cost_blocks,
)

AS_OF = dt.date(2026, 10, 2)


def _measured(instrument="FOO-USD", venue="kraken", *, round_trip=193.66,
              width=None, on="2026-10-01", tier="taker 80 / maker 40"):
    return RowCoverage(
        instrument=instrument, venue=venue, asset_class="crypto",
        status=MEASURED, measured_round_trip_bps=round_trip,
        measured_width_bps=width, measured_on=on, measured_tier=tier)


def _priced(instrument="BTC-USD", venue="kraken", *, bps=160.0,
            band_resolved=False, schedule="BTC-USD/kraken v2"):
    """A registry-priced coverage row. `bps` is the ROUND TRIP, as its default
    of 160.0 always said it was — that is Kraken's BTC-USD round trip, two
    symmetric 80 bps legs.

    **FIXTURE ONLY, changed 2026-10-13 by the `CL-207` fold; not one assertion
    in this file moved.** Before the fold `cost_block` read the round trip out
    of `points_bps`, which holds the BUY LEG, so this fixture could set one
    dict and have 160.0 come back out. It now has to construct a WELL-FORMED
    row — two legs and the round trip they sum to — because a row carrying only
    a leg no longer publishes a round trip at all, by `R-CL207-1`. Legs are
    symmetric here because BTC-USD's genuinely are (measured: 80.0 each at
    every grid size); a schedule with asymmetric legs is exercised in
    `tests/test_cost_block_round_trip_unit.py`.
    """
    leg = bps / 2.0
    return RowCoverage(
        instrument=instrument, venue=venue, asset_class="crypto",
        status=PRICED, points_bps={BLOCK_NOTIONAL_USD: leg},
        floors_bps={BLOCK_NOTIONAL_USD: leg}, band_resolved=band_resolved,
        schedule=schedule,
        sell_points_bps={BLOCK_NOTIONAL_USD: leg},
        round_trip_bps_by_size={BLOCK_NOTIONAL_USD: bps},
        round_trip_floors_bps={BLOCK_NOTIONAL_USD: bps})


# ------------------------------------------------- never a zero, never blank

def test_an_ABSENT_row_carries_a_REASON_and_never_a_zero_cost():
    """**The rule the whole registry is built on, restated where creation reads
    it.** A missing cost that arrives as 0.0 is the most expensive possible
    error: it makes every cell look free."""
    c = RowCoverage(instrument="ASML.AS", venue="ibkr", asset_class="equity",
                    status=ABSENT, reason="no schedule for ASML.AS/ibkr")
    b = cost_block(c)
    assert b["round_trip"] is None
    assert b["round_trip_bps"] is None
    assert b["reason"]
    assert b["source"] is None


def test_EVERY_block_states_a_basis_including_the_absent_ones():
    """R1: *provenance at the moment of proposing*, never blank. A cost whose
    basis arrives later is one nobody can check when it is used to decide."""
    for c in (_measured(), _priced(),
              RowCoverage(instrument="X", venue="v", asset_class="equity",
                          status=ABSENT, reason="r")):
        assert cost_block(c)["basis"], c.status


def test_the_round_trip_FRACTION_and_bps_agree_and_the_unit_is_declared():
    """Creation has always worked in a round-trip FRACTION. A block that handed
    it bps would be off by 10,000x and would silently pass everything."""
    b = cost_block(_measured(round_trip=193.66))
    assert b["round_trip_bps"] == pytest.approx(193.66)
    assert b["round_trip"] == pytest.approx(193.66 / 1e4)
    assert b["notional_usd"] == BLOCK_NOTIONAL_USD


# ------------------------------------------------- the registry stays senior

def test_a_REGISTRY_block_names_the_schedule_and_calls_itself_a_governance_act():
    b = cost_block(_priced(bps=160.0))
    assert b["source"] == REGISTRY
    assert "BTC-USD/kraken v2" in b["basis"]
    assert "governance act" in b["basis"]


def test_a_MEASURED_block_declares_itself_JUNIOR_and_dates_the_observation():
    """**Not decoration.** A registry schedule is a dated, ratified act resolved
    bitemporally; a measured row is one day's look at a public book. A reader
    who cannot tell them apart will treat an observation as a ruling."""
    b = cost_block(_measured(on="2026-10-01", tier="taker 80 / maker 40"))
    assert b["source"] == VENUE_MEASUREMENT
    assert "JUNIOR" in b["basis"]
    assert "2026-10-01" in b["basis"]
    assert "taker 80" in b["basis"]
    assert b["measured_on"] == "2026-10-01"


def test_a_PRICED_row_and_a_MEASURED_row_never_carry_the_same_source():
    """Seniority is pinned on CONSTRUCTED rows deliberately: the registry
    prices NONE of the 120 currently targeted instruments, so real data cannot
    exercise this and a test that only read the store would pass vacuously."""
    assert cost_block(_priced())["source"] == REGISTRY
    assert cost_block(_measured())["source"] == VENUE_MEASUREMENT


# ------------------------------------- a point may not pose as a band (G08)

def test_a_MEASURED_row_WITHOUT_a_width_cannot_answer_R6_and_says_why():
    """Addendum 485's finding, still live for 67 of 105 rows: three samples 1.2s
    apart read the SAME book, so no dispersion was OBSERVED. That is an absence,
    and a width of 0.0 on an absence reads as certainty."""
    b = cost_block(_measured(width=None))
    assert b["round_trip"] is not None, "the COST is known"
    assert b["can_answer_r6"] is False, "the BAND is not"
    assert b["width_bps"] is None
    assert "WIDTH" in b["reason"] and "never moved" in b["reason"]


def test_a_MEASURED_row_WITH_a_width_can_answer_R6():
    b = cost_block(_measured(width=12.5))
    assert b["can_answer_r6"] is True
    assert b["width_bps"] == pytest.approx(12.5)


def test_no_block_may_claim_R6_while_carrying_no_width():
    """The structural form of the G08 refusal, over EVERY status.

    **This assertion was written scoped to MEASURED rows and that hid a real
    bug in the block.** `RowCoverage.can_answer_r6` answers for a PRICED row
    from `band_resolved`, so a registry-priced row with a resolved band
    produced a block claiming R6 while carrying `width_bps=None` — and a band
    built from that block would have been UNRESOLVED, a straight contradiction.
    Narrowing a check to the cases that pass is how a defect survives its own
    test; the scope is removed and the invariant holds for all four.
    """
    for c in (_measured(width=None), _measured(width=4.0),
              _priced(band_resolved=False), _priced(band_resolved=True),
              RowCoverage(instrument="X", venue="v", asset_class="c",
                          status=ABSENT, reason="r")):
        b = cost_block(c)
        if b["can_answer_r6"]:
            assert b["width_bps"] is not None, (
                f"{c.status} claims it can answer R6 with no width — a point "
                "posing as a band")


def test_a_registry_priced_row_with_a_RESOLVED_band_still_declines_R6_and_says_why():
    """**Declaring an absence beats inventing a width.** The registry band's
    width is not among the fields a coverage row carries: `floors_bps` holds
    `worst_case_floor_bps`, a LOWER bound on the worst case, so `floor - point`
    is a MINIMUM half-width. Using it would make the band too narrow, making
    NOT SURE rarer than the evidence warrants — biasing the gate toward
    deciding, which is the wrong direction for a safety margin.

    No currently targeted row is registry-priced, so this path is unexercised
    by real data; it is pinned on a constructed row because the day a
    registered instrument IS targeted is the day it matters.
    """
    b = cost_block(_priced(band_resolved=True))
    assert b["round_trip"] is not None, "the cost is known"
    assert b["can_answer_r6"] is False
    assert "width is not plumbed through" in b["reason"]
    assert "G08" in b["reason"]


# ------------------------------------------------- publication drops nothing

def test_publication_returns_ONE_block_PER_TARGETED_ROW_and_drops_none():
    """**Addendum 363 step 8's pin, as literally written, was an OUTAGE.** It
    said *"a row without a cost block is not passed to creation"*, and the
    registry priced 10 of 120 — so creation would have got zero rows. A row with
    no cost therefore gets a block that SAYS so, and creation decides.
    """
    rows = [{"instrument": "A-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "B-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "ASML.AS", "venue": "ibkr", "asset_class": "equity"}]
    blocks = publish_cost_blocks(rows, as_of=AS_OF, measured_rows=[
        {"instrument": "A-USD", "venue": "kraken", "run_on": "2026-10-01",
         "all_in_round_trip_bps": 200.0, "fee_tier": "taker 80"}])
    assert len(blocks) == 3, "a targeted row was dropped"
    assert blocks[("A-USD", "kraken")]["round_trip"] is not None
    for key in (("B-USD", "kraken"), ("ASML.AS", "ibkr")):
        assert blocks[key]["round_trip"] is None
        assert blocks[key]["reason"], key


def test_a_measurement_dated_AFTER_the_as_of_cannot_inform_it():
    """Bitemporal like the registry. A cost measured tomorrow is not evidence
    about a decision made today, and backfilling one would be hindsight."""
    rows = [{"instrument": "A-USD", "venue": "kraken", "asset_class": "crypto"}]
    later = [{"instrument": "A-USD", "venue": "kraken", "run_on": "2026-10-05",
              "all_in_round_trip_bps": 200.0}]
    b = publish_cost_blocks(rows, as_of=AS_OF, measured_rows=later)
    assert b[("A-USD", "kraken")]["round_trip"] is None


def test_the_report_line_says_what_creation_READS_and_names_the_fallback():
    rows = [{"instrument": "A-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "Z.AS", "venue": "ibkr", "asset_class": "equity"}]
    blocks = publish_cost_blocks(rows, as_of=AS_OF, measured_rows=[
        {"instrument": "A-USD", "venue": "kraken", "run_on": "2026-10-01",
         "all_in_round_trip_bps": 200.0, "quoted_spread_width_bps": 9.0,
         "spread_dispersion_basis": "observed"}])
    line = block_report_line(blocks)
    assert "1 of 2 carry a cost" in line
    assert "per-class interim" in line
    assert "R6" in line


def test_an_EMPTY_publication_says_so_rather_than_printing_a_bare_zero():
    assert "none published" in block_report_line({})


def test_ONE_malformed_fee_tier_does_not_lose_the_OTHER_rows():
    """**Found by a fixture, and the blast radius was the finding.** A
    `fee_tier` arriving as a string instead of the dict the store writes raised
    `AttributeError` inside the coverage pass and took ALL rows with it. The
    store is machine-written so the wrong type should never appear — but losing
    119 good rows to one bad one is the wrong failure either way.

    The row stays MEASURED with its tier UNSTATED, which is this module's own
    convention for a component it cannot read: an absence declared, never a zero
    and never an exception.
    """
    rows = [{"instrument": "A-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "B-USD", "venue": "kraken", "asset_class": "crypto"}]
    blocks = publish_cost_blocks(rows, as_of=AS_OF, measured_rows=[
        {"instrument": "A-USD", "venue": "kraken", "run_on": "2026-10-01",
         "all_in_round_trip_bps": 200.0,
         "fee_tier": "taker 80"},            # <- the wrong type
        {"instrument": "B-USD", "venue": "kraken", "run_on": "2026-10-01",
         "all_in_round_trip_bps": 300.0,
         "fee_tier": {"taker_bps": 80.0}},   # <- the real schema
    ])
    assert len(blocks) == 2
    bad, good = blocks[("A-USD", "kraken")], blocks[("B-USD", "kraken")]
    assert bad["round_trip_bps"] == pytest.approx(200.0), (
        "the malformed tier cost the row its COST, not just its tier")
    assert bad["tier"] == "", "an unreadable tier must read UNSTATED"
    assert good["tier"], "the well-formed row still reports its tier"
