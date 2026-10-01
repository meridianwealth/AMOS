r"""`Y05 CP-IMPACT-MEASURED` — one declared door into the registry's impact slot.

**THE GAP.** The row: the slot *"must carry `impact_beyond_touch_bps`, never
`piecewise_impact_bps`"*. Nothing enforced that. The two functions sit side by
side in `impact_estimate` and return the same TYPE, so the constraint lived only
in a row nobody reads at the moment of registering.

**WHY IT MATTERS, AND WHY IT GOT SHARPER TODAY.** The registry prices spread
SEPARATELY, so the impact slot may carry only what is paid BEYOND the touch.

      impact_beyond_touch_bps   sign * (vwap / touch - 1) * 1e4
                                measured FROM THE TOUCH — excludes the spread

      piecewise_impact_bps      inside the touch:  spread_bps / 2.0
                                walking:           impact_vs_mid_bps
                                BOTH contain the spread

Since `G22 CP-HALFSPREAD` shipped this morning, `price()` charges
`spread_bps / 2.0` as `spread_cost` — **the identical expression piecewise
returns inside the touch.** The overlap is now exact rather than approximate,
and `test_the_overlap_is_EXACT_since_G22` measures it.

**WHAT THIS DOES NOT DO.** It does not populate the slot. That would fit a
coefficient to a form `G28 CP-IMPACT-FORM` found refuted, on evidence `X20`
ruled cannot bound the quantity — same-size walk-the-book runs disagree 6.16x
within one day and 26.87x across three. The registration is `G27`/`G28`'s, with
their own evidence. This builds the seam that registration must pass through.
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution.impact_estimate import (
    IMPACT_MEASURES_FOR_REGISTRY,
    IMPACT_MEASURES_REFUSED_BY_REGISTRY,
    ImpactMeasureRefused,
    piecewise_impact_bps,
    registry_impact_bps,
)
from adaptive_apex.execution.cost_registry import build_default_registry


def test_the_beyond_touch_measure_is_accepted():
    assert registry_impact_bps(
        measure="impact_beyond_touch_bps", value=1.5505) == 1.5505


@pytest.mark.parametrize("measure", sorted(IMPACT_MEASURES_REFUSED_BY_REGISTRY))
def test_every_spread_containing_measure_is_REFUSED_with_its_reason(measure):
    """A refusal without a reason is a rule someone will route around."""
    with pytest.raises(ImpactMeasureRefused) as e:
        registry_impact_bps(measure=measure, value=1.0)
    assert IMPACT_MEASURES_REFUSED_BY_REGISTRY[measure][:30] in str(e.value)


def test_an_UNDECLARED_measure_is_refused_rather_than_assumed_safe():
    """**The default must be refusal.** A new measure nobody has classified is
    a guess about what it contains, and the failure mode is silent
    double-charging — so the door is closed until someone states which it is."""
    with pytest.raises(ImpactMeasureRefused, match="not a declared impact measure"):
        registry_impact_bps(measure="some_new_estimator_bps", value=1.0)


def test_a_NEGATIVE_impact_is_refused():
    """Walking further into a book cannot win price improvement, and a negative
    here would quietly subtract from the resolved cost."""
    with pytest.raises(ImpactMeasureRefused, match="cannot be negative"):
        registry_impact_bps(measure="impact_beyond_touch_bps", value=-0.5)


def test_the_overlap_is_EXACT_since_G22_and_this_is_the_whole_reason(
        ):
    """**The double-charge, measured rather than argued.**

    `piecewise_impact_bps` inside the touch returns `spread_bps / 2.0`.
    `CostSchedule.price()` since `G22` charges `spread_bps / 2.0` as
    `spread_cost`. On a 20 bps schedule both are 10.0 — one quantity, charged
    twice, if piecewise ever fed the slot.
    """
    levels = [(100.0, 10.0), (100.1, 10.0)]
    pw = piecewise_impact_bps(notional=500.0, levels=levels, mid=100.0,
                              spread_bps=20.0)
    assert pw["regime"] == "inside the touch"
    assert pw["impact_bps"] == 20.0 / 2.0 == 10.0

    sched = next(s for s in build_default_registry().schedules
                 if s.spread_bps > 0)
    parts = sched.price("BUY", 1000.0,
                        share_price_usd=10.0 if sched.needs_share_price else None)
    assert parts["spread_cost"].bps == sched.spread_bps / 2.0, (
        "G22 charges the half-spread; if this changes, the overlap this row "
        "guards against changes with it and the reason must be re-read")


def test_the_slot_is_still_EMPTY_everywhere_and_that_is_deliberate():
    """`Y05` builds the door, not the registration. If a coefficient appears
    without `G27`/`G28` landing, a figure has been fitted to a refuted form on
    evidence ruled insufficient — which is the thing `X20` kept provisional."""
    nonzero = {s.schedule_id + "@" + s.version: s.impact_coefficient
               for s in build_default_registry().schedules
               if s.impact_coefficient}
    assert not nonzero, (
        f"{nonzero} carries a fitted impact coefficient. Y05 deliberately did "
        "not populate the slot: see G28 on the refuted sqrt form and X20 on "
        "the 26.87x same-size dispersion")


def test_the_two_measure_lists_are_DISJOINT_and_both_non_empty():
    """A measure in both lists would make the door's answer depend on lookup
    order."""
    assert IMPACT_MEASURES_FOR_REGISTRY
    assert IMPACT_MEASURES_REFUSED_BY_REGISTRY
    assert not (set(IMPACT_MEASURES_FOR_REGISTRY)
                & set(IMPACT_MEASURES_REFUSED_BY_REGISTRY))
