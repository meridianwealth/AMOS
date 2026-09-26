r"""CP-QUOTE-COV: measured, or NAMED as not — never defaulted and never zero.

Register row F01. The pin: **"every book instrument with a public quote
endpoint carries a dated measured spread in the measurements ledger; an
instrument whose venue has no public endpoint is NAMED as such, never
defaulted and never zero."**

WHAT THE MEASUREMENT CHANGED ABOUT THE ROW
============================================
The row asks for coverage — *"ONE instrument of twelve"*. Measured against
the registry, the book it prices is **nine pairs: one on kraken with a
public endpoint, eight on ibkr with none.** So the first clause is already
satisfied, one of one, and addendum 412 reached the same conclusion from
the other side when it struck a cross-tier claim on exactly this ground.

**The remaining deliverable is the second clause**, and it is the one that
matters: those eight price from bar estimates carrying a ~20 bps measured
noise floor, presented beside a 0.012 bps measurement with no mark.
"""

from __future__ import annotations

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.execution.quote_coverage import (
    AUTHENTICATED_QUOTE_VENUES, AWAITING_LOGIN, COVERAGE_STATES, MEASURED,
    NO_PUBLIC_ENDPOINT, PUBLIC_QUOTE_VENUES, UNMEASURED, assess,
    coverage_line, samplable, unmeasured_names,
)

BOOK = [("BTC-USD", "kraken"), ("ISUS", "ibkr"), ("AMD.US", "ibkr")]
MEASURED_ROW = [{"instrument": "BTC-USD", "venue": "kraken",
                 "on": "2026-09-24", "spread_bps": 0.012}]


# --------------------------------------------------------------------------
# CLAUSE 2 — NAMED, never defaulted, never zero
# --------------------------------------------------------------------------

def test_an_instrument_with_no_measurement_is_never_given_a_number():
    """**Never defaulted and never zero.** A zero spread is a claim; an
    absent measurement is not."""
    rows = assess(BOOK, MEASURED_ROW)
    for r in rows:
        if not r.is_measured:
            assert r.spread_bps is None
            assert r.measured_on is None


def test_awaiting_login_is_distinct_from_no_endpoint():
    """One waits on a login that is ON THE REGISTER; the other waits on
    nothing, because nothing exists to wait for. Collapsing them would put
    eight instruments in a backlog that can never clear."""
    rows = {r.instrument: r for r in assess(BOOK, MEASURED_ROW)}
    assert rows["ISUS"].state == AWAITING_LOGIN
    assert "CP-LOGIN" in rows["ISUS"].reason
    assert AWAITING_LOGIN != NO_PUBLIC_ENDPOINT


def test_a_venue_with_no_endpoint_at_all_is_named_as_such():
    rows = {r.instrument: r for r in
            assess([("X", "some-venue")], [])}
    assert rows["X"].state == NO_PUBLIC_ENDPOINT
    assert "nothing to wait for" in rows["X"].reason


def test_a_public_venue_with_no_measurement_is_unmeasured_not_excused():
    """The loop CAN reach it and has not. That is a different fact from
    not being able to reach it, and it is the one that is actionable."""
    rows = {r.instrument: r for r in assess([("XRP-USD", "kraken")], [])}
    assert rows["XRP-USD"].state == UNMEASURED
    assert "can reach it and has not" in rows["XRP-USD"].reason


def test_the_unmeasured_are_listed_by_name():
    """A count alone lets the set stay abstract. The pin says NAMED."""
    names = unmeasured_names(assess(BOOK, MEASURED_ROW))
    assert names == ["AMD.US@ibkr (AWAITING_LOGIN)",
                     "ISUS@ibkr (AWAITING_LOGIN)"]


def test_every_state_is_reachable():
    rows = assess(BOOK + [("XRP-USD", "kraken"), ("X", "nowhere")],
                  MEASURED_ROW)
    assert {r.state for r in rows} == set(COVERAGE_STATES)


# --------------------------------------------------------------------------
# CLAUSE 1 — the measurement, and dating it
# --------------------------------------------------------------------------

def test_a_dated_measurement_is_read():
    rows = {r.instrument: r for r in assess(BOOK, MEASURED_ROW)}
    btc = rows["BTC-USD"]
    assert btc.state == MEASURED
    assert btc.spread_bps == 0.012 and btc.measured_on == "2026-09-24"


def test_the_newest_dated_measurement_wins():
    ledger = [{"instrument": "BTC-USD", "venue": "kraken",
               "on": "2026-09-22", "spread_bps": 0.010},
              {"instrument": "BTC-USD", "venue": "kraken",
               "on": "2026-09-24", "spread_bps": 0.012}]
    assert assess(BOOK, ledger)[0].measured_on == "2026-09-24"


def test_an_undated_measurement_is_ignored_rather_than_read_as_today():
    """A measurement with no date cannot be said to be current, and
    treating it as today's is how a stale number outlives its window."""
    rows = assess([("BTC-USD", "kraken")],
                  [{"instrument": "BTC-USD", "venue": "kraken",
                    "spread_bps": 0.012}])
    assert rows[0].state == UNMEASURED


def test_a_row_with_no_spread_is_not_a_measurement():
    """The loop *"record[s] a one-sided or empty quote rather than reading
    it as zero"* — the same refusal, one layer down."""
    rows = assess([("BTC-USD", "kraken")],
                  [{"instrument": "BTC-USD", "venue": "kraken",
                    "on": "2026-09-24", "spread_bps": None}])
    assert rows[0].state == UNMEASURED


# --------------------------------------------------------------------------
# COVERAGE IS DERIVED, NOT LISTED
# --------------------------------------------------------------------------

def test_the_sampled_set_is_filtered_by_public_endpoint():
    assert samplable(BOOK) == [("BTC-USD", "kraken")]
    assert samplable([("ISUS", "ibkr")]) == []


def test_a_second_kraken_instrument_is_picked_up_without_an_edit():
    """**The reason this is derived.** `scripts/venue_fee_measure.py`
    hard-codes `DEFAULT_INSTRUMENTS = ("BTC-USD",)`, which is correct today
    and silently wrong the moment `CP-XRP` registers XRP-USD on kraken."""
    assert samplable(BOOK + [("XRP-USD", "kraken")]) == [
        ("BTC-USD", "kraken"), ("XRP-USD", "kraken")]


def test_the_real_registry_splits_one_public_and_the_rest_authenticated():
    """**The measurement the row's framing rests on, asserted against the
    live registry rather than quoted.**"""
    pairs = sorted({(s.instrument_id, s.venue)
                    for s in build_default_registry()._schedules})
    public = samplable(pairs)
    assert len(public) >= 1
    assert all(v in PUBLIC_QUOTE_VENUES for _, v in public)
    rest = [(i, v) for i, v in pairs if (i, v) not in public]
    assert rest, "the split this row turns on has disappeared"
    assert all(v in AUTHENTICATED_QUOTE_VENUES for _, v in rest), (
        "a book venue is neither publicly samplable nor authenticated — "
        "it needs a declared state before it can be named")


# --------------------------------------------------------------------------
# THE LINE
# --------------------------------------------------------------------------

def test_the_line_does_not_read_as_eight_things_undone():
    """A bare "1 of 9 measured" reads as eight omissions. Eight are
    waiting on a login that is on the register — different fact, different
    owner."""
    line = coverage_line(assess(BOOK, MEASURED_ROW))
    assert "MEASURED 1" in line and "AWAITING_LOGIN 2" in line
    assert "NAMED, never defaulted and never zero" in line
    assert "20 bps noise floor" in line


def test_an_empty_book_says_so():
    assert "nothing to measure" in coverage_line([])
