"""Realised cost against the resolved schedule — E1-2.

Covers `runtime/cost_divergence.py`, built 2026-08-06 (M14 Step 1).

**The test that matters is `flat_fee_dominant`.** A 748 bps divergence is a
true measurement and a dangerous headline: §32 diagnoses it as *"a fixed-fee
artifact of a £77 trade, not ISUS's cost"*, and the same £3 fee is 5.0 bps/side
at £6,000 — the figure the schedule registers. A monitor reporting the number
without the notional would be handing somebody a reason to rewrite a schedule
that is correct at realistic size.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.cost_divergence import (
    DEFAULT_ALARM_BPS,
    EVENT_COST_DIVERGENCE,
    FLAT_FEE_DOMINANT_BELOW_USD,
    KNOWN_GAPS,
    CostDivergenceMonitor,
    CostObservation,
)

# §32's measured figures, quoted rather than chosen.
S32_REALISED_BPS = 798.0
S32_NOTIONAL = 76.81
ISUS_RESOLVED_BPS = 50.0


def _fill(realised=S32_REALISED_BPS, notional=S32_NOTIONAL):
    return CostObservation(instrument_id="ISUS", venue="ibkr",
                           realised_cost_bps=realised, notional_usd=notional,
                           source="STRATEGY_HISTORY.md §32")


def _monitor(*fills):
    monitor = CostDivergenceMonitor()
    for fill in fills or (_fill(),):
        monitor.observe(fill)
    return monitor


def test_no_fills_is_not_evaluated_and_not_clean():
    verdict = CostDivergenceMonitor().check("ISUS", ISUS_RESOLVED_BPS)
    assert verdict.evaluated is False
    assert verdict.diverged is False
    assert verdict.event is None


def test_apexs_one_real_fill_diverges_and_by_how_much():
    """§32: 798 bps realised against a resolved ~50. Apex should be raising
    this today and was not."""
    verdict = _monitor().check("ISUS", ISUS_RESOLVED_BPS)
    assert verdict.evaluated and verdict.diverged
    assert verdict.divergence_bps == pytest.approx(748.0)
    assert verdict.event == EVENT_COST_DIVERGENCE


def test_the_divergence_is_flagged_as_a_size_artifact_not_a_schedule_defect():
    """**The load-bearing one.** §32 is explicit that the measurement does NOT
    replace the schedule; the flag is what stops the headline being read as
    grounds to."""
    verdict = _monitor().check("ISUS", ISUS_RESOLVED_BPS)
    assert verdict.flat_fee_dominant is True
    assert verdict.smallest_notional_usd == pytest.approx(S32_NOTIONAL)
    assert "CAUTION" in verdict.summary()
    assert "size artifact" in verdict.summary()


def test_a_realistically_sized_fill_is_not_flagged():
    """£6,000 is where §32 records IBKR's £3 minimum equalling the 5.0 bps the
    schedule registers — the notional the schedule was calibrated for."""
    verdict = _monitor(
        _fill(realised=60.0, notional=FLAT_FEE_DOMINANT_BELOW_USD + 1)
    ).check("ISUS", ISUS_RESOLVED_BPS)
    assert verdict.flat_fee_dominant is False
    assert verdict.diverged is True, "10bp against a 3bp alarm"
    assert "CAUTION" not in verdict.summary()


def test_the_flag_is_set_by_the_SMALLEST_fill_not_the_average():
    """One tiny fill among large ones still contaminates the mean, so the
    caution must survive being averaged away."""
    verdict = _monitor(_fill(realised=55.0, notional=50_000.0),
                       _fill()).check("ISUS", ISUS_RESOLVED_BPS)
    assert verdict.observations == 2
    assert verdict.flat_fee_dominant is True


def test_divergence_is_two_sided_because_fees_falling_unnoticed_is_also_drift():
    """Unlike the spread monitor. A model that has stopped tracking reality is
    the failure; only the direction of the surprise differs."""
    verdict = _monitor(_fill(realised=20.0, notional=50_000.0)
                       ).check("ISUS", ISUS_RESOLVED_BPS)
    assert verdict.divergence_bps == pytest.approx(-30.0)
    assert verdict.diverged is True


def test_a_difference_inside_the_alarm_is_not_a_divergence():
    verdict = _monitor(_fill(realised=52.0, notional=50_000.0)
                       ).check("ISUS", ISUS_RESOLVED_BPS)
    assert verdict.evaluated is True and verdict.diverged is False


def test_no_resolved_figure_means_no_comparison_rather_than_a_zero_baseline():
    assert _monitor().check("ISUS", None).evaluated is False


def test_instruments_are_tracked_independently():
    monitor = _monitor()
    assert monitor.check("BTC-USD", 160.0).evaluated is False
    assert monitor.observations("ISUS") and not monitor.observations("BTC-USD")


def test_one_fill_is_the_honest_minimum_and_is_declared_as_such():
    """Requiring more would make the module unusable on the only data that
    exists. `KNOWN_GAPS` carries the cost of that choice."""
    assert CostDivergenceMonitor().min_observations == 1
    with pytest.raises(ValueError):
        CostDivergenceMonitor(min_observations=0)
    assert any("not a distribution" in gap for gap in KNOWN_GAPS)


def test_the_alarm_matches_the_registered_detection_bound():
    from adaptive_apex.scenarios import family_e

    assert DEFAULT_ALARM_BPS == family_e.SPREAD_DIVERGENCE_ALARM_BPS == 3.0


def test_the_module_declares_what_it_does_not_do():
    assert len(KNOWN_GAPS) >= 3
    assert any("Nothing adjusts the schedule" in gap for gap in KNOWN_GAPS)
