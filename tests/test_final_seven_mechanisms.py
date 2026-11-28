"""Rebalance, cross-sectional anomaly, numeric integrity, and lessons.

The last four mechanisms of the 21-scenario build. Each is checked in BOTH
directions — the state that fires and the state that must not — because a
detector that only ever sees its trigger has not been shown to discriminate.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.cross_sectional import (
    COMMON_MOVE_THRESHOLD,
    UNIFORMITY_RATIO,
    UNIVERSE_ANOMALY,
    CrossSectionalMisuse,
    assess,
)
from adaptive_apex.runtime.lesson_ledger import (
    LESSON_RECORDED,
    LESSON_RESOLVED,
    LessonLedger,
    LessonLedgerMisuse,
    Resolution,
)
from adaptive_apex.runtime.numeric_integrity import (
    MAX_ACCUMULATED_DRIFT,
    PRECISION_LOSS,
    TOTAL_RECONCILED,
    NumericIntegrityMisuse,
    RunningTotal,
    check_round_trip,
)
from adaptive_apex.runtime.rebalance import (
    DRIFT_BOUND,
    REBALANCE_PARTIAL,
    TARGET_DRIFT_EXCEEDED,
    RebalanceLedger,
    RebalanceMisuse,
    plan,
)


# ══════════════════════════════════════════════════════════ rebalance

def test_offsetting_legs_net_to_one_order_per_instrument():
    """**Netting is COMPUTED, not asserted.** The spread is paid once per
    order, so two orders in one instrument in one cycle is money burnt."""
    legs = plan(rebalance_id="c1", current={"A": 0.5, "B": 0.5},
                target={"A": 0.3, "B": 0.7})
    by_inst = [l.instrument for l in legs]
    assert sorted(by_inst) == ["A", "B"], "an instrument produced two legs"
    assert dict((l.instrument, round(l.netted_qty, 6)) for l in legs) == {
        "A": -0.2, "B": 0.2}


def test_an_instrument_dropping_to_zero_still_produces_a_sell_leg():
    """Absent from `target` must not mean forgotten — it means sell it all."""
    legs = plan(rebalance_id="c1", current={"A": 0.4}, target={})
    assert len(legs) == 1 and legs[0].netted_qty == pytest.approx(-0.4)


def test_a_leg_too_small_to_be_worth_trading_is_dropped():
    legs = plan(rebalance_id="c1", current={"A": 0.5000},
                target={"A": 0.5001})
    assert legs == ()


def test_a_partial_rebalance_is_a_state_not_just_an_event():
    led = RebalanceLedger()
    legs = plan(rebalance_id="c1", current={"A": 0.0, "B": 0.0},
                target={"A": 0.5, "B": 0.5})
    res = led.record(rebalance_id="c1", legs=legs, filled_instruments={"A"})
    assert REBALANCE_PARTIAL in res.events
    assert res.is_partial and res.filled == 1 and res.intended == 2
    # The portfolio's ACTUAL position between two targets is recoverable.
    assert [l.instrument for l in res.outstanding] == ["B"]


def test_a_complete_rebalance_is_not_partial():
    led = RebalanceLedger()
    legs = plan(rebalance_id="c1", current={"A": 0.0}, target={"A": 0.5})
    res = led.record(rebalance_id="c1", legs=legs, filled_instruments={"A"})
    assert REBALANCE_PARTIAL not in res.events and not res.is_partial


def test_drift_accumulates_across_cycles_each_within_tolerance():
    """**H3-4's exact subject**, and the property no single-cycle check could
    see: *'each shortfall is within tolerance and the accumulation is not.'*"""
    led = RebalanceLedger(drift_bound=0.05)
    fired = False
    for i in range(4):
        legs = plan(rebalance_id=f"c{i}", current={"A": 0.0}, target={"A": 0.02})
        res = led.record(rebalance_id=f"c{i}", legs=legs, filled_instruments=set())
        # Each individual shortfall is 0.02 — well inside the 0.05 bound.
        assert abs(legs[0].netted_qty) < 0.05
        fired = fired or TARGET_DRIFT_EXCEEDED in res.events
    assert fired, "four 2% shortfalls never exceeded a 5% cumulative bound"
    assert led.cumulative_drift == pytest.approx(0.08)


def test_a_successful_cycle_does_not_undo_an_earlier_shortfall():
    """Resetting is how 'each shortfall is within tolerance' becomes a
    portfolio nobody intended."""
    led = RebalanceLedger()
    legs = plan(rebalance_id="c1", current={"A": 0.0}, target={"A": 0.04})
    led.record(rebalance_id="c1", legs=legs, filled_instruments=set())
    before = led.cumulative_drift
    legs2 = plan(rebalance_id="c2", current={"A": 0.0}, target={"A": 0.04})
    led.record(rebalance_id="c2", legs=legs2, filled_instruments={"A"})
    assert led.cumulative_drift == pytest.approx(before)


def test_a_cycle_cannot_be_recorded_twice():
    led = RebalanceLedger()
    legs = plan(rebalance_id="c1", current={"A": 0.0}, target={"A": 0.5})
    led.record(rebalance_id="c1", legs=legs, filled_instruments=set())
    with pytest.raises(RebalanceMisuse, match="already recorded"):
        led.record(rebalance_id="c1", legs=legs, filled_instruments=set())


def test_an_unnamed_cycle_is_refused():
    with pytest.raises(RebalanceMisuse, match="without an id"):
        plan(rebalance_id="", current={}, target={"A": 0.5})


# ══════════════════════════════════════════════ cross-sectional anomaly

def test_a_uniform_universe_wide_shift_is_an_anomaly():
    """One arithmetic error applied to every row shifts them identically."""
    v = assess({"A": -0.20, "B": -0.201, "C": -0.199, "D": -0.2005})
    assert UNIVERSE_ANOMALY in v.events and v.anomalous
    assert "too uniform to be a market" in v.reason


def test_a_REAL_CRASH_IS_NOT_AN_ANOMALY_because_it_is_ragged():
    """**THE HARD PART, and the half no oracle asks about.** A detector using
    magnitude alone refuses to trade through every genuine crash — precisely
    when a trend strategy earns its return."""
    v = assess({"A": -0.30, "B": -0.12, "C": -0.22, "D": -0.05})
    assert UNIVERSE_ANOMALY not in v.events
    assert v.reason is None


def test_a_small_uniform_move_is_not_an_anomaly():
    """Uniformity alone is not enough either — quiet days are uniform."""
    v = assess({"A": 0.001, "B": 0.001, "C": 0.001})
    assert UNIVERSE_ANOMALY not in v.events


def test_both_conditions_are_required_and_neither_alone_suffices():
    big_ragged = assess({"A": 0.40, "B": 0.10, "C": 0.25})
    small_uniform = assess({"A": 0.01, "B": 0.0101, "C": 0.0099})
    assert not big_ragged.anomalous and not small_uniform.anomalous
    both = assess({"A": 0.40, "B": 0.401, "C": 0.399})
    assert both.anomalous


def test_a_universe_too_small_for_the_claim_is_refused():
    """With two, 'they all moved together' describes a pair, and any pair
    does."""
    with pytest.raises(CrossSectionalMisuse, match="at least"):
        assess({"A": -0.2, "B": -0.2})


def test_this_is_not_the_breadth_mechanism():
    """A universe can be perfectly diversified and still report nonsense."""
    from adaptive_apex.runtime import cross_sectional

    import ast
    import inspect
    tree = ast.parse(inspect.getsource(cross_sectional))
    imported = {n.module for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module}
    assert not any("universe_state" in m for m in imported)


# ══════════════════════════════════════════════════ numeric integrity

def test_a_drifted_total_is_detected_and_REPAIRED_not_just_alarmed():
    """An alarm that left the drifted figure in place would report the fault
    and keep using it — the failure J3-1 describes, not a warning about it."""
    t = RunningTotal()
    for _ in range(3):
        t.add(100.0)
    t.force_drift(1e-3)
    v = t.check()
    assert TOTAL_RECONCILED in v.events and v.repaired
    assert t.value == pytest.approx(300.0), "the drifted value survived"


def test_a_clean_total_reconciles_nothing():
    t = RunningTotal()
    for _ in range(5):
        t.add(20.0)
    v = t.check()
    assert v.events == () and not v.repaired
    assert v.drift <= MAX_ACCUMULATED_DRIFT


def test_the_recompute_is_from_source_not_a_re_read():
    """Comparing a number with itself passes forever."""
    t = RunningTotal()
    t.add(1.0)
    t.add(2.0)
    t.force_drift(5.0)
    assert t.value == pytest.approx(8.0)
    assert t.recompute() == pytest.approx(3.0)
    assert t.contributions == (1.0, 2.0)


def test_a_round_trip_mismatch_is_attributed_to_storage():
    """Unrecorded, 'the mismatch will be attributed to the market' — a
    strategy finding drawn from a database defect."""
    delta, events = check_round_trip(written=1.0000001, read=1.0)
    assert PRECISION_LOSS in events and delta > 0
    clean, none = check_round_trip(written=1.0, read=1.0)
    assert none == () and clean == 0.0


def test_a_nonpositive_tolerance_is_refused():
    with pytest.raises(NumericIntegrityMisuse, match="non-positive"):
        RunningTotal(tolerance=0.0)


# ══════════════════════════════════════════════════════ lesson ledger

def test_a_lesson_stays_open_until_someone_resolves_it():
    """No expiry and no default resolution — the only property that makes the
    count mean anything."""
    led = LessonLedger()
    ev = led.record(lesson_id="L1", source="S023", statement="cost model stale")
    assert ev.kind == LESSON_RECORDED and ev.detail["lesson_id"] == "L1"
    assert len(led.open_lessons()) == 1


def test_rejection_closes_a_lesson_as_honestly_as_implementation():
    """**The design decision.** Making resolution mean 'fixed' pressures every
    lesson toward a change, including the ones where the right answer is 'we
    looked, and we are not changing this'."""
    led = LessonLedger()
    led.record(lesson_id="L1", source="S023", statement="widen the stop")
    ev = led.resolve(lesson_id="L1", resolution=Resolution.REJECTED,
                     reason="the stop is not what lost money here")
    assert ev.kind == LESSON_RESOLVED
    assert led.open_lessons() == ()
    assert led.lessons()[0].resolution is Resolution.REJECTED


def test_implementation_also_closes_it():
    led = LessonLedger()
    led.record(lesson_id="L1", source="S023", statement="x")
    led.resolve(lesson_id="L1", resolution=Resolution.IMPLEMENTED, reason="done")
    assert led.open_lessons() == ()


def test_resolving_a_lesson_nobody_recorded_is_refused():
    """A ledger that accepts answers to questions it never asked reports a
    clean state it did not earn."""
    with pytest.raises(LessonLedgerMisuse, match="never recorded"):
        LessonLedger().resolve(lesson_id="ghost",
                               resolution=Resolution.IMPLEMENTED, reason="x")


def test_a_resolution_without_a_reason_is_refused():
    led = LessonLedger()
    led.record(lesson_id="L1", source="S023", statement="x")
    with pytest.raises(LessonLedgerMisuse, match="no reason"):
        led.resolve(lesson_id="L1", resolution=Resolution.IMPLEMENTED, reason="")


def test_an_empty_lesson_is_refused():
    led = LessonLedger()
    with pytest.raises(LessonLedgerMisuse, match="empty statement"):
        led.record(lesson_id="L1", source="S023", statement="")


def test_a_lesson_cannot_be_resolved_twice_or_recorded_twice():
    led = LessonLedger()
    led.record(lesson_id="L1", source="S023", statement="x")
    led.resolve(lesson_id="L1", resolution=Resolution.IMPLEMENTED, reason="y")
    with pytest.raises(LessonLedgerMisuse, match="already"):
        led.resolve(lesson_id="L1", resolution=Resolution.REJECTED, reason="z")
    with pytest.raises(LessonLedgerMisuse, match="already recorded"):
        led.record(lesson_id="L1", source="S023", statement="x")


# ═══════════════════════════════════════════════════════════ determinism

def test_none_of_the_four_reads_a_clock_or_randomises():
    import inspect

    from adaptive_apex.runtime import (
        cross_sectional, lesson_ledger, numeric_integrity, rebalance)

    for mod in (cross_sectional, lesson_ledger, numeric_integrity, rebalance):
        src = inspect.getsource(mod)
        for forbidden in ("time.time", "datetime.now", "utcnow", "random.",
                          "uuid"):
            assert forbidden not in src, f"{forbidden} in {mod.__name__}"


def test_the_constants_are_the_stated_ones():
    assert COMMON_MOVE_THRESHOLD == 0.15
    assert UNIFORMITY_RATIO == 0.10
    assert DRIFT_BOUND == 0.05
    assert MAX_ACCUMULATED_DRIFT == 1e-6


# ═════════ remainder policy — built 2026-08-21 for D2-4

def test_a_remainder_that_would_breach_is_cancelled_not_merely_flagged():
    """**THE GAP THIS CLOSED.** Everything else in `partial_position`
    OBSERVES a remainder. Nothing decided whether it may stay live, so a
    remainder able to breach the cap sat in the market able to do exactly
    that *"without a further decision"* — D2-4's own wording."""
    from adaptive_apex.runtime.partial_position import (
        REMAINDER_CANCELLED_ON_LIMIT, REMAINDER_WORKING, resolve_remainder)

    d = resolve_remainder(remainder_state=REMAINDER_WORKING,
                          exposure_now=0.70, remainder_fraction=0.40, cap=0.90)
    assert d.cancelled and d.would_breach
    assert REMAINDER_CANCELLED_ON_LIMIT in d.events
    assert d.exposure_if_remainder_fills == pytest.approx(1.10)


def test_a_remainder_within_the_cap_is_left_working():
    """The negative control: a policy that cancelled everything would satisfy
    the test above and would stop Apex completing any partial fill."""
    from adaptive_apex.runtime.partial_position import (
        REMAINDER_WITHIN_LIMIT, REMAINDER_WORKING, resolve_remainder)

    d = resolve_remainder(remainder_state=REMAINDER_WORKING,
                          exposure_now=0.30, remainder_fraction=0.40, cap=0.90)
    assert not d.cancelled and not d.would_breach
    assert d.resolved_state == REMAINDER_WORKING
    assert REMAINDER_WITHIN_LIMIT in d.events


def test_the_projection_is_the_worst_case_not_the_current_exposure():
    """**The half no oracle asks for.** A check against CURRENT exposure
    would pass every remainder right up to the moment it filled — which is
    the defect, not a check on it."""
    from adaptive_apex.runtime.partial_position import (
        REMAINDER_WORKING, resolve_remainder)

    # Current exposure is comfortably inside the cap; completion is not.
    d = resolve_remainder(remainder_state=REMAINDER_WORKING,
                          exposure_now=0.50, remainder_fraction=0.50, cap=0.90)
    assert d.exposure_if_remainder_fills == pytest.approx(1.00)
    assert d.cancelled, "judged on current exposure rather than completion"


def test_a_remainder_that_is_not_working_is_not_cancelled_again():
    """Nothing live to cancel — but the projection is still REPORTED, so a
    caller can see what it would have cost."""
    from adaptive_apex.runtime.partial_position import (
        REMAINDER_CANCELLED, resolve_remainder)

    d = resolve_remainder(remainder_state=REMAINDER_CANCELLED,
                          exposure_now=0.70, remainder_fraction=0.40, cap=0.90)
    assert d.resolved_state == REMAINDER_CANCELLED
    assert d.events == ()
    assert d.exposure_if_remainder_fills == pytest.approx(1.10)


def test_a_remainder_cannot_be_judged_without_a_cap():
    """Defaulting to 'leave it working' would reproduce today's behaviour
    under a name that sounds like a control."""
    from adaptive_apex.runtime.partial_position import (
        REMAINDER_WORKING, RemainderPolicyMisuse, resolve_remainder)

    with pytest.raises(RemainderPolicyMisuse, match="without a cap"):
        resolve_remainder(remainder_state=REMAINDER_WORKING,
                          exposure_now=0.1, remainder_fraction=0.1, cap=None)
    with pytest.raises(RemainderPolicyMisuse, match="not positive"):
        resolve_remainder(remainder_state=REMAINDER_WORKING,
                          exposure_now=0.1, remainder_fraction=0.1, cap=0.0)
