r"""CP-SURV-1: plant a delisting, because waiting cannot test this.

Register row F04. The pin: **"a planted delisting is recorded as a
departure on the day it occurs, the prior day's snapshot still carries the
node as listed, and a carried-forward node cannot read as listed after its
venue stops listing it."**

WHY PLANTING IS THE ONLY WAY
==============================
Measured 2026-09-26 over the 26 dated snapshots: **129 to 1,205 nodes,
1,076 arrivals, ZERO departures, and all 19,280 node-observations carry
status "listed"**. The field a survivorship correction reads is a
CONSTANT. The two readings — nothing was delisted in 25 days, or a
departure cannot be represented — are indistinguishable from the data.
*"Untestable by waiting; testable by planting."*
"""

from __future__ import annotations

import glob
import json

import pytest

from adaptive_apex.data_vendors.listing_reconciliation import (
    VendorListing, binance_listing,
)
from adaptive_apex.prospecting.departures import (
    ARRIVED, DELISTED, DEPARTED, LISTED, PRESENT, apply_listing,
    departures, diff, survivorship_line,
)


def _snap(taken_on, *nodes):
    return {"taken_on": taken_on, "node_count": len(nodes),
            "nodes": [{"instrument": i, "status": s, "venue": "ibkr"}
                      for i, s in nodes]}


def _listing(*symbols):
    return VendorListing("binance", set(symbols), set(symbols))


# --------------------------------------------------------------------------
# THE ESTATE AS IT STANDS — the measurement the row rests on
# --------------------------------------------------------------------------

def test_the_live_ledger_holds_only_the_status_vocabulary():
    """**Retired defect pin, replaced 2026-12-10 (F314 / CL-1367).**

    This function was `test_the_live_ledger_has_never_recorded_a_departure`,
    which asserted the status field held only 'listed' and said of itself
    "if this ever fails, the departure path has executed". F314 wires that
    path into `run_prospecting` (`departures.write_snapshot`), so it now
    executes by design. What still holds on the real files: every status is
    from the vocabulary, and a snapshot written through the wiring carries
    its `departures` list and the `listing_basis` it derived from.
    """
    files = sorted(glob.glob("data/prospecting/universe_u-*.json"))
    if len(files) < 2:
        pytest.skip("no snapshot history in this environment")
    for path in files:
        snap = json.loads(open(path, encoding="utf-8").read())
        assert {str(n.get("status")) for n in snap["nodes"]} <= {LISTED, DELISTED}, path
        if "listing_basis" in snap:
            assert isinstance(snap.get("departures"), list), path


# --------------------------------------------------------------------------
# THE PIN, CLAUSE BY CLAUSE
# --------------------------------------------------------------------------

def test_a_planted_delisting_is_recorded_as_a_departure_on_its_day():
    before = _snap("2026-09-25", ("AAA", LISTED), ("BBB", LISTED))
    after = _snap("2026-09-26", ("AAA", LISTED), ("BBB", DELISTED))
    gone = departures(before, after)
    assert [t.instrument for t in gone] == ["BBB"]
    assert gone[0].on == "2026-09-26"
    assert gone[0].status == DELISTED


def test_the_prior_days_snapshot_still_carries_it_as_listed():
    """**History is not rewritten when a name leaves.** A breadth build as
    of 2026-09-25 must still see what was listed then."""
    before = _snap("2026-09-25", ("BBB", LISTED))
    after = _snap("2026-09-26", ("BBB", DELISTED))
    departures(before, after)
    assert before["nodes"][0]["status"] == LISTED


def test_a_carried_forward_node_cannot_read_as_listed_once_delisted():
    """**The load-bearing clause.** Carrying a status forward is what makes
    a departure unrepresentable — not the absence of a `delisted` value.

    The status is DERIVED from the venue's listing, so a node the venue
    has dropped cannot keep its old value.
    """
    snapshot = _snap("2026-09-26", ("AAA", LISTED), ("BBB", LISTED))
    fresh = apply_listing(snapshot, _listing("AAA"))
    by_name = {n["instrument"]: n for n in fresh["nodes"]}
    assert by_name["AAA"]["status"] == LISTED
    assert by_name["BBB"]["status"] == DELISTED


def test_deriving_a_status_does_not_mutate_the_input_snapshot():
    """A snapshot is a dated record. Deriving today's status is producing
    today's record, not editing yesterday's."""
    snapshot = _snap("2026-09-26", ("BBB", LISTED))
    apply_listing(snapshot, _listing())
    assert snapshot["nodes"][0]["status"] == LISTED


# --------------------------------------------------------------------------
# WHAT MUST NOT HAPPEN
# --------------------------------------------------------------------------

def test_an_unread_listing_departs_nothing():
    """**A failed request must never delist the universe.**

    `listing_reconciliation` already refuses to read an unavailable
    listing as an empty one; the refusal carries here.
    """
    snapshot = _snap("2026-09-26", ("AAA", LISTED), ("BBB", LISTED))
    fresh = apply_listing(
        snapshot, VendorListing.unavailable("binance", "timed out"))
    assert all(n["status"] == LISTED for n in fresh["nodes"])
    assert "unchanged" in fresh["listing_note"]


def test_a_node_vanishing_entirely_is_still_a_departure_and_is_worse():
    """Disappearance loses the date the name left. Recorded as a
    departure so it is not silently absent, and named as the worse kind."""
    before = _snap("2026-09-25", ("AAA", LISTED), ("BBB", LISTED))
    after = _snap("2026-09-26", ("AAA", LISTED))
    gone = departures(before, after)
    assert [t.instrument for t in gone] == ["BBB"]
    assert "worse than a recorded delisting" in gone[0].reason


def test_a_relisting_is_recorded_rather_than_silently_flipped_back():
    """A name that leaves and returns is two facts, not a correction."""
    snapshot = _snap("2026-09-26", ("BBB", DELISTED))
    fresh = apply_listing(snapshot, _listing("BBB"))
    node = fresh["nodes"][0]
    assert node["status"] == LISTED and node["relisted"] is True


def test_a_departure_is_not_reported_twice():
    """Once departed, staying departed is not a new event — otherwise the
    count grows every night and means nothing."""
    before = _snap("2026-09-25", ("BBB", DELISTED))
    after = _snap("2026-09-26", ("BBB", DELISTED))
    assert departures(before, after) == []


# --------------------------------------------------------------------------
# ARRIVALS STILL WORK
# --------------------------------------------------------------------------

def test_arrivals_are_unchanged():
    """1,076 of them are on record. A departure path that broke arrivals
    would trade one blindness for another."""
    out = diff(None, _snap("2026-09-01", ("AAA", LISTED)))
    assert [t.kind for t in out] == [ARRIVED]
    out = diff(_snap("2026-09-01", ("AAA", LISTED)),
               _snap("2026-09-02", ("AAA", LISTED)))
    assert [t.kind for t in out] == [PRESENT]


def test_the_line_states_the_history_rule():
    line = survivorship_line(
        diff(_snap("2026-09-25", ("AAA", LISTED), ("BBB", LISTED)),
             _snap("2026-09-26", ("AAA", LISTED), ("BBB", DELISTED))))
    assert "1 departed" in line
    assert "prior snapshot still reads listed" in line


def test_the_venue_truth_comes_from_the_one_reconciler():
    """One answer to "does this venue list this", not two.

    `HC-DQ-2` built it; this reads it rather than re-deriving listing
    membership from a second place.
    """
    import ast
    import inspect
    from adaptive_apex.prospecting import departures as mod
    tree = ast.parse(inspect.getsource(mod))
    imported = {n.module for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module}
    assert any("listing_reconciliation" in m for m in imported)
