r"""`X21 CP-FX-MXNZAR-GRADE` and `X22 CP-FX-CHFZAR-GRADE` — both PROVISIONAL
markings resolved, dated, with their reasons.

Each row's Definition of Done is the same shape: *"the PROVISIONAL marking on
... is discharged or deliberately kept, dated either way."* **Either is a valid
resolution; leaving it undated is not.** So these pins assert the DISPOSITION
and its REASON, never that a particular answer was the only one available.

`X21` MXNZAR — DISCHARGED, BY THE ONLY ROUTE LEFT OPEN
======================================================
The row named two discharge routes: *"re-registering with the feed stated, or by
measuring at IBKR (`Y06`)"*. **The IBKR route is permanently closed** — addendum
441 found no symbol for MXN.ZAR in either ordering, and `G26`'s signed
disposition of 2026-10-01 made the cross RESEARCH-ONLY, so no live IBKR fill
will ever exist to measure against.

That leaves one route, and it is an engineering act: **state the feed.** The
objection was precise — *"ratifying would bless an IBKR figure derived from
another venue's feed"* — and the undeclared thing was the feed itself.
`data/cache/MXNZAR_FOREX_15m.provenance.json` reads `"vendor":
"eodhd-intraday"` while the schedule declares `venue="ibkr"`. Declaring that is
what discharges the marking.

**And the direction is the safe one.** On CHFZAR — the one cross where both
feeds exist — EODHD reads 3.122 bps against 1.309 measured at IBKR IDEALPRO, so
EODHD runs about **2.39x wider**. An EODHD-derived 6.00 therefore most likely
OVERSTATES what IBKR would quote, which makes cost look worse and admits fewer
cells. **The row's honest limit is carried verbatim and no correction is
applied: 2.39x is ONE cross and is not claimed as MXNZAR's correction factor.**

`X22` CHFZAR — DISCHARGED IN AUTHORITY, INTERIM KEPT IN EVIDENCE GRADE
=======================================================================
Exactly the split addenda 267 and 324 were registered on, which the row cites as
its own footing: *"RATIFIED ... Still interim / unmeasured by evidence grade; no
longer provisional in authority."*

**The authority discharges** because there is no estimator dispute left to hold
open: v1's 20.37 sat INSIDE its own estimator's measured noise floor — addendum
326 put that family at around 20 bps on volatile names — so v1 was an ARTEFACT
and not a spread, while 1.309 comes from the venue's own realtime quotes, three
windows, 152 samples, each graded REALTIME by field 6509. And the row states it
is **not a cost act**: the figure does not move.

**The evidence grade stays INTERIM** because no Asian-hours window exists, so
1.309 is nearer a lower bound on the day than its average. Discharging the
authority marking must not be read as upgrading the evidence — that conflation
is what `tests/test_cost_registry_xrp.py` already exists to catch, and these
pins assert the two stay separable.
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry


def gaps_for(instrument: str, version: str) -> str:
    s = next(x for x in build_default_registry().schedules
             if x.instrument_id == instrument and x.version == version)
    return " ".join(s.stated_gaps)


MX = lambda: gaps_for("MXNZAR.FOREX", "2")      # noqa: E731
CZ = lambda: gaps_for("CHFZAR.FOREX", "2")      # noqa: E731


# ------------------------------------------- X21: the feed is stated

def test_the_MXNZAR_marking_is_DISCHARGED_and_DATED():
    g = MX()
    assert "PROVISIONAL DISCHARGED 2026-10-03" in g
    assert "X21 CP-FX-MXNZAR-GRADE" in g


def test_the_MXNZAR_gap_NAMES_the_feed_and_the_declared_venue():
    """The undeclared thing WAS the feed. A gap that still said only *"the
    estate's own 15-minute series"* would leave the objection standing."""
    g = MX()
    assert "eodhd" in g.lower()
    assert "venue ibkr" in g or "venue=ibkr" in g
    assert "MXNZAR_FOREX_15m.csv" in g


def test_the_MXNZAR_gap_records_that_the_IBKR_ROUTE_IS_CLOSED():
    """Both discharge routes must be accounted for, or a reader cannot tell a
    chosen route from a forgotten one."""
    g = MX()
    assert "PERMANENTLY CLOSED" in g
    assert "either ordering" in g
    assert "RESEARCH-ONLY" in g


def test_the_MXNZAR_gap_states_the_DIRECTION_of_the_feed_gap():
    """2.39x WIDER means the figure overstates, which is the safe direction. A
    disposition that discharged without saying which way the error runs would
    be the same defect in a new place."""
    g = MX()
    assert "2.39x" in g
    assert "WIDER" in g
    assert "OVERSTATES" in g


def test_the_MXNZAR_gap_carries_the_rows_HONEST_LIMIT_verbatim():
    """No correction is applied, and the reason is that one cross cannot
    calibrate another."""
    g = MX()
    assert "ONE cross" in g
    assert "NOT claimed as MXNZAR" in g
    assert "No correction is applied" in g


def test_the_MXNZAR_figure_did_NOT_move():
    """Stating a feed is a provenance act, not a cost act."""
    s = next(x for x in build_default_registry().schedules
             if x.instrument_id == "MXNZAR.FOREX" and x.version == "2")
    assert s.spread_bps == pytest.approx(6.00)
    assert s.spread_spread_bps == pytest.approx(0.5662)


# ------------------------------------------- X22: authority vs evidence

def test_the_CHFZAR_marking_is_DISCHARGED_IN_AUTHORITY_and_DATED():
    g = CZ()
    assert "PROVISIONAL DISCHARGED 2026-10-03" in g
    assert "X22 CP-FX-CHFZAR-GRADE" in g
    assert "IN AUTHORITY" in g


def test_the_CHFZAR_evidence_grade_stays_INTERIM_and_says_why():
    """**The split, and it is the whole point.** Discharging authority must not
    read as upgrading evidence."""
    g = CZ()
    assert "INTERIM KEPT IN EVIDENCE GRADE" in g
    assert "NO ASIAN-HOURS WINDOW EXISTS" in g
    assert "LOWER BOUND" in g


def test_the_CHFZAR_gap_cites_the_PRECEDENT_it_rests_on():
    """The row named its own footing; the disposition must cite it rather than
    invent a new convention."""
    g = CZ()
    assert "267" in g and "324" in g
    assert "no longer provisional in authority" in g


def test_the_CHFZAR_gap_explains_why_there_is_no_dispute_LEFT_to_hold():
    g = CZ()
    assert "ARTEFACT" in g
    assert "noise floor" in g
    assert "152 samples" in g


def test_the_CHFZAR_figure_did_NOT_move_so_this_is_not_a_cost_act():
    s = next(x for x in build_default_registry().schedules
             if x.instrument_id == "CHFZAR.FOREX" and x.version == "2")
    assert s.spread_bps == pytest.approx(1.309)
    assert s.spread_spread_bps == pytest.approx(0.181)


# ------------------------------------------- the two are not conflated

def test_AUTHORITY_and_EVIDENCE_remain_SEPARABLE_on_both_schedules():
    """A discharge of one must never silently carry the other. Asserted on both
    crosses, because the error would look identical on either."""
    for gaps in (MX(), CZ()):
        assert "DISCHARGED" in gaps
        # the evidence word survives the authority discharge
        assert "interim" in gaps.lower()


def test_neither_disposition_claims_a_LIVE_fill_exists():
    """Both crosses are research-only or unmeasured at the venue; a disposition
    that implied a fill would be the overclaim these rows guard."""
    for gaps in (MX(), CZ()):
        assert "no live IBKR" in gaps or "RESEARCH-ONLY" in gaps or \
            "not a live route" in gaps
