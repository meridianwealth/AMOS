"""§46.9's holdout: the most-recent 25% of SPAN, reserved before anything else.

Out-of-sample separation had ZERO implementations before this module.
`regime_parameters.py:122` records what that cost: *"No out-of-sample period
was held back — the whole trusted prefix was consumed — so nothing here is
evidence of predictive skill, only of in-sample description."*
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from adaptive_apex.contracts.observation import (
    NOT_AN_OBSERVATION,
    NotAnObservationError,
)
from adaptive_apex.research.holdout import (
    HOLDOUT_FRACTION,
    HoldoutUndefinable,
    partition,
)

DAY = 86_400.0
T0 = datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()


class _Row:
    """The two fields the splitter reads. Constructed, never a real producer —
    the real corpus is uniform and would not exercise the refusals."""

    def __init__(self, anchor, resolved=None):
        self.information_anchor = anchor
        if resolved is not None:
            self.resolved_at = resolved
        else:
            # A sentinel anchor cannot be arithmetic'd; mirror it.
            self.resolved_at = (anchor + DAY
                                if isinstance(anchor, float) else anchor)


def _daily(n: int, *, hold: float = DAY) -> list:
    return [_Row(T0 + k * DAY, T0 + k * DAY + hold) for k in range(n)]


# ───────────────────────── the boundary is a DATE, not a row count


def test_the_holdout_is_the_most_recent_quarter_of_span_by_date():
    """**Asserted against the measured boundary moment**, not against how many
    rows fell either side — those are different claims and only one is §46.9's.
    """
    rows = _daily(101)                      # span = 100 days exactly
    part = partition(rows)

    assert part.span_end - part.span_start == pytest.approx(100 * DAY)
    assert part.boundary == pytest.approx(part.span_end - 25 * DAY)

    boundary_date = datetime.fromtimestamp(part.boundary, tz=timezone.utc)
    assert boundary_date.date() == (
        datetime(2020, 1, 1, tzinfo=timezone.utc) + timedelta(days=75)).date()

    assert part.holdout_span_fraction == pytest.approx(0.25)
    assert HOLDOUT_FRACTION == 0.25


def test_the_boundary_follows_the_span_not_the_row_density():
    """A corpus dense early and sparse late must still cut at 25% of SPAN.

    A row-count split would put the boundary in a completely different place,
    which is the substitution this test exists to catch.
    """
    dense = [_Row(T0 + k * 3600.0) for k in range(80)]        # 80 hourly
    sparse = [_Row(T0 + 100 * DAY + k * 10 * DAY) for k in range(3)]
    part = partition(dense + sparse)

    assert part.boundary == pytest.approx(
        part.span_end - 0.25 * (part.span_end - part.span_start))
    # A row-count split at 25% would land inside the dense block instead.
    assert part.boundary > T0 + 50 * DAY
    assert len(part.holdout) < len(part.development)


def test_the_holdout_is_contiguous_and_most_recent():
    part = partition(_daily(101))
    assert all(float(r.information_anchor) < part.boundary
               for r in part.development)
    assert all(float(r.information_anchor) >= part.boundary
               for r in part.holdout if r not in part.straddling)
    assert len(part.development) + len(part.holdout) == 101


# ───────────────────────── the prediction row is REFUSED BY NAME


def test_a_prediction_row_is_refused_via_require_observation_not_typeerror():
    """**The splitter CHOOSES to ask.**

    `NotAnObservation` defines no comparison operators, so a naive
    `anchor < boundary` raises `TypeError` — a refusal, but one that names
    neither the row nor the reason. This asserts the loud refusal happens
    first.
    """
    rows = _daily(10)
    rows.insert(4, _Row(NOT_AN_OBSERVATION, NOT_AN_OBSERVATION))

    with pytest.raises(NotAnObservationError) as exc:
        partition(rows)

    message = str(exc.value)
    assert "information_anchor" in message
    assert "row[4]" in message, "the refusal must name WHICH row"
    assert "prediction" in message


def test_the_naive_comparison_really_would_have_raised_typeerror():
    """The control on the control: without the explicit ask, the failure mode
    is a bare `TypeError` naming nothing. If this ever stops raising,
    `NotAnObservation` has gained comparison operators and the refusal above
    is no longer the thing catching it."""
    with pytest.raises(TypeError, match="not supported between"):
        NOT_AN_OBSERVATION < 5.0        # noqa: B015


def test_a_row_missing_only_its_resolution_is_also_refused():
    rows = _daily(10)
    rows.append(_Row(T0 + 20 * DAY, NOT_AN_OBSERVATION))
    with pytest.raises(NotAnObservationError, match="resolved_at"):
        partition(rows)


# ───────────────────────── straddling rows: deliberate and stated


def test_a_row_straddling_the_boundary_is_assigned_to_the_holdout():
    """Its outcome is partly determined by data the development set must not
    see. Leaving it in development would leak; assigning it to the holdout
    costs a training row. Only one of those is recoverable.
    """
    rows = _daily(101)
    # Anchored just before the boundary, resolving well after it.
    straddler = _Row(T0 + 74 * DAY, T0 + 90 * DAY)
    part = partition(rows + [straddler])

    assert straddler in part.straddling
    assert straddler in part.holdout
    assert straddler not in part.development


def test_the_straddle_treatment_is_named_rather_than_incidental():
    """The partition exposes `straddling` separately, so the choice is visible
    and an embargo can later remove those rows rather than reassign them."""
    rows = _daily(101) + [_Row(T0 + 74 * DAY, T0 + 90 * DAY)]
    part = partition(rows)
    assert len(part.straddling) == 1
    assert set(part.straddling) <= set(part.holdout)

    clean = partition(_daily(101))
    assert clean.straddling == (), (
        "a corpus with no straddler must report none — otherwise the field "
        "says nothing and the test above passes on a constant")


# ───────────────────────── thin holdouts are REPORTED, never resized


def test_a_thin_holdout_is_reported_and_the_boundary_does_not_move():
    """**Adjusting a split because the result is thin is the overfitting
    mechanism the split exists to prevent.** §46.9's 25% is a span rule."""
    # Days 0..74, then a single row at day 100. Boundary = day 75, so the
    # tail holds exactly one row — day 74 falls just short of it.
    rows = _daily(75) + [_Row(T0 + 100 * DAY)]
    part = partition(rows)

    assert len(part.holdout) == 1
    assert part.holdout_span_fraction == pytest.approx(0.25)

    note = part.thin_holdout_note()
    assert "HOLDOUT IS THIN" in note
    assert "trades too rarely" in note
    assert "NOT resized" in note

    # The boundary is identical to the well-populated case over the same span.
    same_span = partition(_daily(101))
    assert part.boundary == pytest.approx(same_span.boundary)


def test_the_thin_note_is_empty_when_the_holdout_is_not_thin():
    """Otherwise the note is a constant and proves nothing."""
    assert partition(_daily(201)).thin_holdout_note() == ""


# ───────────────────────── undefinable is distinct from thin


def test_an_empty_corpus_is_undefinable_not_thin():
    with pytest.raises(HoldoutUndefinable, match="no span"):
        partition([])


def test_a_zero_span_corpus_is_undefinable():
    with pytest.raises(HoldoutUndefinable, match="span of zero"):
        partition([_Row(T0), _Row(T0), _Row(T0)])


def test_an_improper_fraction_is_refused():
    for bad in (0.0, 1.0, -0.25, 1.5):
        with pytest.raises(HoldoutUndefinable, match="proper fraction"):
            partition(_daily(10), fraction=bad)


# ───────────────────────── act one's boundaries


def test_act_one_builds_no_walk_forward_and_chooses_no_embargo():
    """A single contiguous partition has ONE boundary and no inter-fold gap,
    which is why it lands while the embargo length is unruled. If a fold count
    or embargo appears here, act two's rulings have been foreclosed."""
    import inspect

    from adaptive_apex.research import holdout as module

    # The API surface, not the prose. The docstring DISCUSSES an embargo — it
    # must, to say what act one leaves unruled — so scanning text for the word
    # would fail on the very sentence that scopes the act correctly.
    params = inspect.signature(module.partition).parameters
    assert set(params) == {"rows", "fraction"}, (
        "the splitter grew a parameter — act two's rulings are being "
        "pre-empted")

    public = {n for n in dir(module) if not n.startswith("_")}
    for forbidden in ("embargo", "EMBARGO", "n_folds", "FOLDS",
                      "walk_forward", "fold"):
        assert not any(forbidden in name for name in public), forbidden

    # And exactly one boundary exists, which is why no inter-fold gap is owed.
    part = module.partition(_daily(101))
    assert isinstance(part.boundary, float)
    assert not hasattr(part, "boundaries")


def test_the_control_fires_on_each_constructed_failure():
    """**THE CONTROL.** Every real producer emits well-formed rows, so the
    assertions above would run over a uniform collection. Each failing case is
    constructed and required to raise; the well-formed case must not."""
    partition(_daily(101))                            # must not raise

    with pytest.raises(HoldoutUndefinable):
        partition([])
    with pytest.raises(HoldoutUndefinable):
        partition([_Row(T0), _Row(T0)])
    with pytest.raises(NotAnObservationError):
        partition(_daily(5)
                  + [_Row(NOT_AN_OBSERVATION, NOT_AN_OBSERVATION)])
    with pytest.raises(HoldoutUndefinable):
        partition(_daily(5), fraction=2.0)
