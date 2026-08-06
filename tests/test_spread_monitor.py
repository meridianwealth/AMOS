"""Observed spread against modelled spread — E2-1.

Covers `runtime/spread_monitor.py`, built 2026-08-06 (M14 Step 1).

**The units test is the one that matters.** A market event's `spread_bps` is
the full bid-ask width; a schedule's `spread_cost` is what crossing one side
costs, which is half of it. Comparing them raw is out by a factor of two in the
direction that manufactures divergence — the monitor would have looked like it
worked, and every instrument would have appeared to be widening.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.spread_monitor import (
    DEFAULT_ALARM_BPS,
    EVENT_SPREAD_DIVERGENCE,
    KNOWN_GAPS,
    MIN_OBSERVATIONS,
    SpreadMonitor,
    implied_quoted_spread_bps,
)

INST = "ISUS"


def _observe(monitor, values):
    for v in values:
        monitor.observe(INST, v)
    return monitor


# ------------------------------------------------------------------- units

def test_a_per_side_spread_cost_implies_twice_that_quoted_width():
    """The identity the whole comparison rests on: a marketable order pays
    half the width on entry and half on exit."""
    assert implied_quoted_spread_bps(20.0) == 40.0
    assert implied_quoted_spread_bps(0.0) == 0.0


def test_a_missing_component_implies_no_reference_rather_than_zero():
    """Zero is a real modelled spread — Kraken's schedules carry it — so a
    missing component must not collapse into one, or an absent reference would
    read as 'the schedule says spreads are zero'."""
    assert implied_quoted_spread_bps(None) is None
    monitor = _observe(SpreadMonitor(), [10.0, 10.0, 10.0])
    assert monitor.check(INST, None).evaluated is False


def test_the_isus_schedule_and_the_measured_fill_line_up():
    """Grounding the numbers in something measured rather than chosen.

    `STRATEGY_HISTORY.md` §32 measured ~8.5 bps/side on the one real ISUS
    fill — ~17 bps quoted — against a schedule modelling 20 bps/side, i.e. 40
    quoted. So the real observation sits well BELOW the model, which is why a
    normal spread must not alarm.
    """
    modelled = implied_quoted_spread_bps(20.0)
    monitor = _observe(SpreadMonitor(), [17.0, 17.0, 17.0])
    verdict = monitor.check(INST, modelled)
    assert verdict.evaluated is True and verdict.diverged is False


# ------------------------------------------------------------- the verdict

def test_too_few_observations_is_not_evaluated_and_not_clean():
    """A clean verdict from one observation is a claim nothing checked. The
    same distinction `WindowVerdict` draws."""
    monitor = _observe(SpreadMonitor(), [90.0] * (MIN_OBSERVATIONS - 1))
    verdict = monitor.check(INST, 10.0)
    assert verdict.evaluated is False
    assert verdict.diverged is False
    assert verdict.event is None
    assert "NOT EVALUATED" in verdict.summary()


def test_sustained_widening_diverges_and_names_the_event():
    monitor = _observe(SpreadMonitor(window=10), [45.0] * 10)
    verdict = monitor.check(INST, 40.0)
    assert verdict.evaluated and verdict.diverged
    assert verdict.divergence_bps == pytest.approx(5.0)
    assert verdict.event == EVENT_SPREAD_DIVERGENCE
    assert "beyond" in verdict.summary()


def test_divergence_is_one_sided_tighter_than_modelled_is_not_an_alarm():
    """Spreads tighter than modelled make the cost estimate conservative,
    which is a pricing inefficiency and not a hazard. E2-1's bound is about
    widening."""
    monitor = _observe(SpreadMonitor(), [5.0] * 5)
    verdict = monitor.check(INST, 40.0)
    assert verdict.evaluated is True
    assert verdict.diverged is False
    assert verdict.divergence_bps == pytest.approx(-35.0)


def test_the_alarm_is_a_threshold_not_a_trigger_on_any_difference():
    monitor = _observe(SpreadMonitor(), [41.0] * 5)
    assert monitor.check(INST, 40.0).diverged is False, "1bp is inside 3bp"
    monitor = _observe(SpreadMonitor(), [43.0] * 5)
    assert monitor.check(INST, 40.0).diverged is True


def test_a_spike_inside_a_full_window_does_not_alarm():
    """"Widen AND STAY WIDE". A monitor that fired on one wide quote inside a
    twenty-tick window would fire on every noisy morning."""
    monitor = _observe(SpreadMonitor(window=20), [16.0] * 19 + [400.0])
    verdict = monitor.check(INST, 40.0)
    assert verdict.evaluated is True and verdict.diverged is False


def test_the_window_evicts_so_a_regime_change_eventually_registers():
    """The same monitor that ignored the spike must catch a sustained shift
    once the old regime has scrolled out — otherwise it never clears either."""
    monitor = _observe(SpreadMonitor(window=10), [16.0] * 10)
    assert monitor.check(INST, 40.0).diverged is False
    _observe(monitor, [60.0] * 10)
    assert monitor.observations(INST) == (60.0,) * 10
    assert monitor.check(INST, 40.0).diverged is True


# ------------------------------------------------------------------ inputs

@pytest.mark.parametrize(
    "bad", [None, "", "wide", float("nan"), float("inf"), float("-inf"), -1.0])
def test_unusable_readings_are_ignored_rather_than_refused(bad):
    """`data_integrity` owns the verdict on a malformed field. Two modules
    reporting it would produce two findings for one fault."""
    monitor = SpreadMonitor()
    monitor.observe(INST, bad)
    assert monitor.observations(INST) == ()


def test_a_single_nan_cannot_silence_the_monitor():
    """**Found by the sweep above, and fixed rather than documented.**

    NaN is a float and survives the type guards. Left in, it poisons the mean,
    and a NaN mean compares False against the alarm — so the verdict would read
    "evaluated, no divergence" while measuring nothing. Going quiet is the
    dangerous direction for a detector: an alarm that never fires looks exactly
    like a market that never widened.
    """
    monitor = SpreadMonitor(window=10)
    _observe(monitor, [45.0] * 5)
    monitor.observe(INST, float("nan"))
    _observe(monitor, [45.0] * 4)

    verdict = monitor.check(INST, 40.0)
    assert verdict.evaluated is True
    assert verdict.diverged is True, "one bad reading must not mute the alarm"
    assert verdict.mean_observed_bps == pytest.approx(45.0)


def test_a_window_too_small_to_reach_a_verdict_is_refused():
    """It could never be evaluated, and an unevaluated verdict reads as 'no
    divergence' to anything that only checks `diverged`."""
    with pytest.raises(ValueError):
        SpreadMonitor(window=2, min_observations=3)


def test_instruments_are_tracked_independently():
    monitor = SpreadMonitor()
    _observe(monitor, [50.0] * 5)
    for _ in range(5):
        monitor.observe("BTC-USD", 6.0)
    assert monitor.check(INST, 10.0).diverged is True
    assert monitor.check("BTC-USD", 10.0).diverged is False


def test_the_defaults_match_the_registered_detection_bound():
    from adaptive_apex.scenarios import family_e

    assert DEFAULT_ALARM_BPS == family_e.SPREAD_DIVERGENCE_ALARM_BPS == 3.0


def test_the_module_declares_what_it_does_not_do():
    assert len(KNOWN_GAPS) >= 3
    assert any("recompute is NOT built" in gap for gap in KNOWN_GAPS), (
        "E2-1 asks for two things and this module does one of them")
