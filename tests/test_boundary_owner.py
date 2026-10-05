"""L03 CR-BOUNDARY-OWNER (fault rows CL-95, CL-96): one owner for the
development/holdout boundary, in the shape the loops hold.

Two-way, per R-24. The load-bearing test is the FIRST one: the new owner's
arithmetic is bit-identical to the eighteen hand-rolled sites, which is what
makes replacing them a no-op that moves no verdict. Everything else is the
refusals and the span report.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.research.holdout import (
    HOLDOUT_FRACTION, THIN_HOLDOUT_ROWS, HoldoutUndefinable, boundary_for_dated,
    reserve_dated)
from adaptive_apex.research.holdout_reservation import ReservationRefused


def _dated(n, *, start="2020-01-01", step=1):
    d0 = dt.date.fromisoformat(start)
    return [((d0 + dt.timedelta(days=i * step)).isoformat(), 0.001) for i in range(n)]


# ------------------------------------------------- the no-op, which is the point

@pytest.mark.parametrize("n", [100, 400, 401, 402, 403, 1000, 3435, 8962, 9289])
def test_the_owner_is_bit_identical_to_the_eighteen_hand_rolled_sites(n):
    """`int(len(x) * 0.75)` is what every loop computes; this must equal it
    EXACTLY, at every length, or the consolidation moves a boundary."""
    rows = _dated(n)
    assert boundary_for_dated(rows).index == int(len(rows) * 0.75)


def test_the_fraction_is_the_one_the_module_already_owned():
    """Not a second 0.25 in the estate — §46.9's, reused."""
    rows = _dated(400)
    assert boundary_for_dated(rows).fraction == HOLDOUT_FRACTION
    assert boundary_for_dated(rows, fraction=HOLDOUT_FRACTION).index == 300


def test_both_sides_are_non_empty_and_the_slices_are_the_loops_own():
    rows = _dated(400)
    b = boundary_for_dated(rows)
    assert b.development == b.index == 300 and b.holdout == 100
    assert rows[:b.index][-1][0] < rows[b.index][0]
    assert b.boundary_label == rows[300][0]


# ------------------------------------------------------------------ refusals

def test_an_empty_sequence_is_a_question_with_no_answer():
    with pytest.raises(HoldoutUndefinable, match="no answer"):
        boundary_for_dated([])


def test_a_sequence_that_cannot_leave_a_development_span_is_refused():
    """One row puts the boundary at 0, which is no development span. TWO rows
    split 1/1 and THREE split 2/1 — absurdly thin, and this module's rule is
    that a thin holdout is REPORTED and never resized, so they are served with
    the note rather than refused. The first draft of this test asserted all
    three refused; the code was right and the expectation was wrong."""
    with pytest.raises(HoldoutUndefinable, match="needs both sides"):
        boundary_for_dated(_dated(1))
    for n, dev in ((2, 1), (3, 2)):
        b = boundary_for_dated(_dated(n))
        assert (b.development, b.holdout) == (dev, n - dev)
        assert "THIN" in b.thin_note


def test_an_improper_fraction_is_refused():
    with pytest.raises(HoldoutUndefinable, match="not a proper fraction"):
        boundary_for_dated(_dated(400), fraction=1.0)


def test_an_unsorted_sequence_is_refused_because_most_recent_has_no_meaning():
    """A split by POSITION on unsorted dates reserves a window that is not the
    most recent, which is the one thing §46.9 names."""
    rows = _dated(400)[::-1]
    with pytest.raises(HoldoutUndefinable, match="not in date order"):
        boundary_for_dated(rows)


def test_a_mixed_key_space_is_refused_rather_than_silently_unmeasured():
    rows = [("2020-01-01", 1.0)] * 50 + [("not-a-date", 1.0)] * 50
    with pytest.raises(HoldoutUndefinable, match="mixed key space"):
        boundary_for_dated(rows)


def test_a_caller_with_no_dates_at_all_gets_an_index_and_no_span_claim():
    """An index-only caller is served; the span question is NOT answered, and
    `None` is not a pass."""
    b = boundary_for_dated([0.01] * 400)
    assert b.index == 300
    assert b.span_fraction is None and b.meets_span_rule is None
    assert b.span_note == ""


# ------------------------------------------------------- the span report

def test_a_regular_series_is_never_reported_as_a_breach():
    """The off-by-one trap: the holdout holds `n - i` ROWS but `n - 1 - i`
    INTERVALS, so the first reading alone reads 0.248 on a gapless series. A
    check built on it would file a breach against correct behaviour."""
    for n in (200, 400, 401, 1000):
        b = boundary_for_dated(_dated(n))
        assert b.meets_span_rule is True, (n, b.span_fraction, b.span_fraction_inclusive)
        assert b.span_note == ""
    b = boundary_for_dated(_dated(400))
    assert b.span_fraction < HOLDOUT_FRACTION <= b.span_fraction_inclusive


def test_a_gapped_series_short_on_BOTH_readings_is_reported():
    """Short on either reading alone is not claimed; short on both is."""
    # a long sparse head then a dense tail: the holdout's calendar share falls
    rows = _dated(300, step=7) + _dated(300, start="2026-01-01", step=1)
    b = boundary_for_dated(rows)
    assert b.span_fraction < HOLDOUT_FRACTION and b.span_fraction_inclusive < HOLDOUT_FRACTION
    assert b.meets_span_rule is False
    assert "BOTH READINGS" in b.span_note and "PRESERVED" in b.span_note


def test_a_thin_holdout_is_reported_and_never_resized():
    rows = _dated(THIN_HOLDOUT_ROWS * 4 - 8)
    b = boundary_for_dated(rows)
    assert b.holdout < THIN_HOLDOUT_ROWS
    assert "THIN" in b.thin_note and "NOT resized" in b.thin_note
    assert b.index == int(len(rows) * 0.75)       # the boundary did not move


# --------------------------------------------- the reservation, in one call

def test_reserve_dated_writes_the_record_the_pilot_reads(tmp_path):
    path = tmp_path / "holdout_reservations.jsonl"
    rows = _dated(400)
    b, r = reserve_dated(path, rows, instrument="X", bar_size="1d",
                         reserved_on="2026-10-05")
    assert r.boundary_index == b.index == 300
    assert r.boundary_date == rows[300][0] and r.series_end == rows[-1][0]
    assert r.total_bars == 400
    # idempotent on the same boundary
    _b2, r2 = reserve_dated(path, rows, instrument="X", bar_size="1d",
                            reserved_on="2026-10-06")
    assert r2.reserved_on == r.reserved_on


def test_reserve_dated_refuses_a_moved_boundary(tmp_path):
    path = tmp_path / "holdout_reservations.jsonl"
    rows = _dated(400)
    reserve_dated(path, rows, instrument="X", bar_size="1d", reserved_on="2026-10-05")
    # same series end, different length -> a resized split
    with pytest.raises(ReservationRefused, match="after the fact"):
        reserve_dated(path, rows[:-40] + [rows[-1]], instrument="X", bar_size="1d",
                      reserved_on="2026-10-06")


def test_reserve_dated_refuses_a_sequence_with_no_dates(tmp_path):
    with pytest.raises(HoldoutUndefinable, match="ISO dates"):
        reserve_dated(tmp_path / "r.jsonl", [(i, 0.1) for i in range(400)],
                      instrument="X", bar_size="1d", reserved_on="2026-10-05")
