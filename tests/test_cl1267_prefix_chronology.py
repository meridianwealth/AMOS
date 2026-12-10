"""F43 / CL-1267 - R-TB-4's completeness rule must check the prefix's chronology.

The gap: `bar_completeness.completeness` reads only the close of the bar at
the LAST index and, if that bar has closed, trusts all n bars. A series whose
rows are out of order (its last row an older, closed bar) is then declared
wholly trusted, admitting an interior bar that was still open at the
observation (dossier case FP37, audit challenge R09, group 3). A repeated
stamp that never steps backward cannot do that, and is named, not refused
(the third test says why).

The plant is that series: no bar may be trusted (a VISIBLE exclusion; raising
would have left the sidecar UNDECLARED, which excludes nothing). The twin is
the same bars in order: the newest is open, one bar is withheld, and the
fix must not move it.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import bar_completeness as bc  # noqa: E402
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar,
)

CAL = build_default_session_calendar()
OBSERVED = "2026-10-05T12:00:00+00:00"
#: 2026-10-05's UTC-grid daily bar closes at 2026-10-06T00:00Z, after OBSERVED.
ORDERED = [("2026-10-02", 1.0), ("2026-10-03", 2.0), ("2026-10-04", 3.0),
           ("2026-10-05", 4.0)]
#: The same bars with the open one moved inside: the LAST row is a closed bar.
UNORDERED = [("2026-10-02", 1.0), ("2026-10-03", 2.0), ("2026-10-05", 4.0),
             ("2026-10-04", 3.0)]
DUPLICATED = [("2026-10-02", 1.0), ("2026-10-03", 2.0), ("2026-10-03", 2.5),
              ("2026-10-04", 3.0)]


def _ask(bars, **kw):
    return bc.completeness(bars, observed_at=OBSERVED, symbol="BTC-USD.CC",
                           interval="1d", calendar=CAL, **kw)


def test_plant_an_unordered_prefix_trusts_nothing():
    """RED on HEAD: HEAD trusts all four bars, including 2026-10-05, which
    was open at the observation."""
    r = _ask(UNORDERED)
    assert r.trusted_bars == 0
    assert r.basis == "UNDETERMINED"
    assert "do not advance at index 3" in r.reason


def test_twin_the_same_bars_in_order_withhold_exactly_the_open_one():
    """GREEN on HEAD and after: an ordered series is read as before."""
    r = _ask(ORDERED)
    assert r.trusted_bars == 3
    assert r.bars_excluded == 1
    assert r.basis == "UTC_GRID"
    assert "repeated" not in r.reason


def test_a_repeated_stamp_keeps_the_count_and_is_named():
    """A repeated stamp that never steps backward cannot hide an open bar
    behind a closed one (a close rises with its stamp), so the count by last
    index stands, and the reason names the repeat. Measured 2026-12-10: 66
    live intraday series carry 483 interior repeats; refusing them would
    make their sidecars UNDECLARED and loosen R-TB-4 on all 66."""
    r = _ask(DUPLICATED)
    assert r.trusted_bars == 4
    assert "1 repeated stamp(s)" in r.reason


def test_vendor_close_times_out_of_order_trust_nothing():
    """The vendor's own close times decide when present, so their order is
    checked as well: a stated close that goes backward is the same defect
    reached by the strongest basis. RED on HEAD."""
    base = 1759622400  # 2026-10-05T00:00:00Z
    closes = [base - 2 * 86400, base, base - 86400, base + 86400]
    bars = [("2026-10-02", 1.0), ("2026-10-03", 2.0), ("2026-10-04", 3.0),
            ("2026-10-05", 4.0)]
    r = _ask(bars, vendor_close_times=closes)
    assert r.trusted_bars == 0
    assert "vendor close times do not advance at index 2" in r.reason


def test_the_write_site_declares_zero_trusted_for_an_unordered_series():
    """`market_data._completeness_sidecar` writes the declaration: a count of
    0 with its reason, never UNDECLARED, so the reader excludes the series
    visibly instead of consuming it whole. RED on HEAD."""
    from adaptive_apex.data_vendors import market_data as md
    side = md._completeness_sidecar(UNORDERED, symbol="BTC-USD.CC",
                                    interval="1d", observed_at=OBSERVED,
                                    source="test")
    assert side["trusted_bars"] == 0
    assert side["completeness_basis"] == "UNDETERMINED"
    assert "do not advance" in side["completeness_reason"]
