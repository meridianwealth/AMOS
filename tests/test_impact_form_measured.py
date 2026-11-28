r"""`G28 CP-IMPACT-FORM` — the refuted power law leaves `price()`.

**THE GAP, NAMED BEFORE BUILDING (R3).** `CostSchedule.price()` computed
`impact = impact_coefficient * sqrt(size_usd / 1000.0)`. Two things were wrong
with that and only one was in the row.

**(a) THE FORM.** The square-root law is an asymptotic result for METAORDERS at
participations `Q/V` of roughly 1e-4 to 1e-1 (Tóth et al. 2011, *Phys. Rev. X*
1, 021006). The estate's own record marks every `sqrt_law` row
`within_validated_domain: false` at participation **~1e-13**, basis
*"established for Q/V >= 1e-3, an EXTRAPOLATION"*. Below the crossover impact
is linear, not square-root (Bucci et al. 2019, *Phys. Rev. Lett.* 122, 108302),
and below the quantity resting at the touch it is the spread alone (Bouchaud et
al. 2018, *Trades, Quotes and Prices*, CUP).

**(b) THE UNITS, which the row did not name.**
`impact_estimate.registry_impact_bps` is the one door into this slot and it
feeds `impact_beyond_touch_bps` — **a bps figure MEASURED AT A NOTIONAL.** The
old form multiplied it by `sqrt(size/1000)`, which is `1.0` at exactly USD
1,000 and `22.36x` at USD 500,000. **The two agreed at one size, which is why
nothing caught it** — the same shape as the ISUS flat commission modelled as
bps, *"only correct at one notional"*.

**WHAT THE SYSTEM DID IN ITS ABSENCE.** `impact_coefficient` is 0.0 on every
registered schedule, so impact resolved to 0.0 at every size. Right by
accident: the refuted form was LATENT, and the first legitimate registration
would have made it wrong at every size except USD 1,000.

**WHAT THE MEASUREMENTS SAY**, three separate days of walking Kraken's public
book — 2026-09-22 (8 samples), 2026-10-01 (3), 2026-10-02 (12 samples across
three instruments, which discharged the row's two-further-days blocker):
impact beyond the touch is **exactly the spread floor while the order fits at
the touch, then rises**. BTC's top of book was USD 15,213 on 2026-10-02 and
impact read 0.006 bps flat to USD 5,000; ETH's was USD 6,486; XRP's lower
still, and its impact turned up by USD 5,000.

**WHAT THE MECHANISM DOES THAT THE ROW DOES NOT REQUIRE** (R3's test): it
refuses a bare coefficient outright, refuses sizes above the measured ladder
rather than extrapolating, and keeps today's resolved costs byte-identical.

**THE MONTE CARLO** (`scripts/mc_impact_form.py`) scores the proposal against
BOTH literature forms on synthetic books with exact ground truth, fitted to the
same ladder points and scored BETWEEN them. Four seeds: proposal MAE
**2.10–2.33 bps**, square-root law **9.05–10.77**, logarithmic form (Zarinelli
et al. 2015 — the source that argues the other way) **11.68–13.76**. The
proposal was best in every seed.
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.execution.cost_registry import (
    CostRegistryMisuse,
    ImpactFormRefused,
    ImpactOutsideMeasuredRange,
    build_default_registry,
    impact_beyond_touch_bps,
)

#: BTC-USD on Kraken, measured 2026-10-02: top of book USD 15,213 and the
#: walked ladder above it. The figures are the medians from 12 samples.
BTC_THRESHOLD = 15_213.0
BTC_PROFILE = ((25_000.0, 0.011), (100_000.0, 0.154), (500_000.0, 0.207))


# ------------------------------------------------- nothing priced today moves

def test_EVERY_registered_schedule_still_prices_impact_at_EXACTLY_zero():
    """**The load-bearing compatibility claim.** The coefficient is 0.0 on all
    of them, so the refuted form was latent rather than wrong. This repair must
    make the latent error unreachable WITHOUT moving a single resolved cost."""
    for s in build_default_registry().schedules:
        for size in (33.0, 1_000.0, 10_000.0, 500_000.0):
            parts = s.price("BUY", size,
                            share_price_usd=50.0 if s.needs_share_price else None)
            assert parts["market_impact"].bps == 0.0, (s.schedule_id, size)


def test_no_registered_schedule_carries_a_profile_yet_and_that_is_the_point():
    """`G28`'s pinned-by allows either a measured form OR a ruled 0.0. The form
    is built and nothing is fitted to it, which is the conservative half: a
    profile is a COST ACT and belongs to a dated registration, not to this."""
    for s in build_default_registry().schedules:
        assert s.impact_profile == (), s.schedule_id
        assert s.impact_coefficient == 0.0, s.schedule_id


# ------------------------------------------------- the form itself

def test_an_order_INSIDE_the_touch_pays_EXACTLY_zero_beyond_it():
    """Not approximately zero — exactly. No second level is consumed, and
    `price()` already charges the half-spread as `spread_cost` (`G22`), so any
    positive number here charges one quantity twice."""
    for q in (1.0, 33.0, 7_000.0, BTC_THRESHOLD):
        assert impact_beyond_touch_bps(
            q, threshold_usd=BTC_THRESHOLD, profile=BTC_PROFILE) == 0.0


def test_the_sqrt_form_would_have_charged_a_NON_ZERO_cost_inside_the_touch():
    """The defect, shown rather than asserted. A power law has no threshold:
    at USD 33 it charges 0.18x the coefficient for an order that walks no book
    at all, and its marginal impact at zero size is INFINITE."""
    coeff = 1.0
    assert coeff * math.sqrt(33.0 / 1000.0) == pytest.approx(0.1817, abs=1e-4)
    assert impact_beyond_touch_bps(
        33.0, threshold_usd=BTC_THRESHOLD, profile=BTC_PROFILE) == 0.0


def test_the_unit_trap_the_two_forms_agree_at_ONE_size_only():
    """**Why nothing caught it.** `sqrt(size/1000)` is 1.0 at USD 1,000, so a
    measured bps figure passed through the old form was correct there and
    nowhere else."""
    assert math.sqrt(1_000.0 / 1_000.0) == 1.0
    assert math.sqrt(500_000.0 / 1_000.0) == pytest.approx(22.3607, abs=1e-4)
    assert math.sqrt(33.0 / 1_000.0) == pytest.approx(0.1817, abs=1e-4)


def test_a_size_between_measured_points_INTERPOLATES_from_the_threshold():
    """Anchored at `(threshold, 0.0)`, so the first rung rises from the touch
    rather than from the origin — the order that just exceeds the touch pays
    nearly nothing, which is what the book does."""
    just_over = BTC_THRESHOLD + 1.0
    got = impact_beyond_touch_bps(just_over, threshold_usd=BTC_THRESHOLD,
                                  profile=BTC_PROFILE)
    assert 0.0 < got < 0.001, got
    mid = (BTC_THRESHOLD + 25_000.0) / 2.0
    assert impact_beyond_touch_bps(
        mid, threshold_usd=BTC_THRESHOLD,
        profile=BTC_PROFILE) == pytest.approx(0.011 / 2.0, rel=1e-9)


def test_a_measured_point_returns_its_MEASURED_value_exactly():
    for n, b in BTC_PROFILE:
        assert impact_beyond_touch_bps(
            n, threshold_usd=BTC_THRESHOLD,
            profile=BTC_PROFILE) == pytest.approx(b, rel=1e-12)


def test_the_form_is_MONOTONE_in_size():
    qs = [BTC_THRESHOLD + 1.0, 20_000.0, 25_000.0, 60_000.0, 100_000.0,
          300_000.0, 500_000.0]
    vals = [impact_beyond_touch_bps(q, threshold_usd=BTC_THRESHOLD,
                                    profile=BTC_PROFILE) for q in qs]
    assert vals == sorted(vals), vals


# ------------------------------------------------- the three refusals

def test_a_size_ABOVE_the_measured_ladder_REFUSES_and_never_extrapolates():
    """The registry's own three rules — no default, no nearest match, no silent
    zero — applied to impact. Extending the ladder is how a measured figure
    becomes a guess."""
    with pytest.raises(ImpactOutsideMeasuredRange, match="not extrapolated"):
        impact_beyond_touch_bps(500_001.0, threshold_usd=BTC_THRESHOLD,
                                profile=BTC_PROFILE)


def test_an_EMPTY_profile_is_an_ABSENCE_and_refuses_rather_than_pricing_zero():
    with pytest.raises(ImpactFormRefused, match="ABSENT, not"):
        impact_beyond_touch_bps(10_000.0, threshold_usd=0.0, profile=())


def test_a_BARE_COEFFICIENT_with_no_profile_RAISES_on_the_schedule():
    """**The latent error, made unreachable.** A coefficient is a bps figure at
    an unstated notional; without a profile there is nothing to read it
    against, and the retired form silently rescaled it by size."""
    base = next(s for s in build_default_registry().schedules
                if s.instrument_id == "BTC-USD" and s.version == "2")
    import copy
    s = copy.copy(base)
    s.impact_coefficient = 0.25
    with pytest.raises(ImpactFormRefused, match="no impact_profile"):
        s.price("BUY", 10_000.0)
    # and the message must name the factor, so the reader sees the error's size
    try:
        s.price("BUY", 10_000.0)
    except ImpactFormRefused as exc:
        assert "22.36x" in str(exc)


def test_a_profile_that_DESCENDS_or_goes_NEGATIVE_is_refused():
    with pytest.raises(ImpactFormRefused, match="ascend"):
        impact_beyond_touch_bps(2.0, threshold_usd=1.0,
                                profile=((10.0, 1.0), (5.0, 2.0)))
    with pytest.raises(ImpactFormRefused, match="cannot be negative"):
        impact_beyond_touch_bps(20.0, threshold_usd=1.0,
                                profile=((10.0, -1.0), (30.0, 2.0)))


def test_a_profile_point_INSIDE_the_touch_is_refused_as_incoherent():
    """A measurement at a notional that fits at the touch cannot be a
    measurement of impact BEYOND the touch — it is zero by construction, and
    accepting it would anchor the ladder below its own threshold."""
    with pytest.raises(ImpactFormRefused, match="at or below the touch"):
        impact_beyond_touch_bps(2_000.0, threshold_usd=15_000.0,
                                profile=((1_000.0, 0.5), (50_000.0, 1.0)))


def test_a_non_positive_size_is_refused():
    with pytest.raises(CostRegistryMisuse, match="size must be positive"):
        impact_beyond_touch_bps(0.0, threshold_usd=1.0, profile=((2.0, 1.0),))


# ------------------------------------------------- the sqrt form is gone

def test_the_sqrt_FORM_is_no_longer_in_the_pricing_path():
    """Structural, because a behavioural test cannot see a retired formula
    while every coefficient is zero: `0.0 * sqrt(x)` and `0.0` are identical.
    **That identity is exactly why the estate's existing band test passed
    unchanged through this repair** — it multiplied by a zero coefficient and
    therefore pinned nothing about the form."""
    import inspect

    from adaptive_apex.execution import cost_registry as cr
    src = inspect.getsource(cr.CostSchedule.price)
    assert "math.sqrt(size_usd / 1000.0)" not in src, (
        "price() computes impact from the retired square-root law again")
    assert "self.impact_point_bps(size_usd)" in src


def test_the_registry_door_still_REFUSES_the_sqrt_law_measure():
    """`Y05`'s door is untouched by this build and must stay shut: the form
    changing does not make the sqrt_law measure admissible as an input."""
    from adaptive_apex.execution.impact_estimate import (
        ImpactMeasureRefused, registry_impact_bps,
    )
    with pytest.raises(ImpactMeasureRefused, match="power law"):
        registry_impact_bps(measure="sqrt_law", value=1.0)
    assert registry_impact_bps(measure="impact_beyond_touch_bps",
                               value=0.207) == 0.207


def test_this_is_NOT_a_duplicate_of_the_live_measurement_functions():
    """**The pre-adoption duplication check, written down.**
    `impact_estimate.piecewise_impact_bps` and `walk_the_book` need a LIVE
    BOOK and return a measurement. This prices a DATED, REGISTERED measurement
    at decision time, where no book exists and reading one would break
    determinism. Different inputs, different jobs; the overlap is the shape
    they agree on, which is the point."""
    import inspect

    from adaptive_apex.execution import cost_registry as cr
    from adaptive_apex.execution import impact_estimate as ie

    assert "levels" in inspect.signature(ie.piecewise_impact_bps).parameters
    assert "levels" in inspect.signature(ie.walk_the_book).parameters
    params = inspect.signature(cr.impact_beyond_touch_bps).parameters
    assert "levels" not in params and "profile" in params
    # and the pricing core must not import the measurement module, which
    # carries network code
    src = inspect.getsource(cr)
    assert "impact_estimate" not in src.split('"""')[0] + "".join(
        l for l in src.splitlines() if l.startswith(("import ", "from ")))
