r"""`G08 CP-SURFACE` — one entry point, a band, and an UNRESOLVED width is not zero.

The row's pin: *"one entry point returning a BAND, not a point; a per-share
schedule still REFUSES without the share price."* Addendum 363 step 7 adds: *"the
band's width is the instrument profile's own measured error, and a point-estimate
caller is refused."*

**EVERY REGISTERED SCHEDULE IS UNRESOLVED TODAY**, so the live registry exercises
one branch of this module and never the other. `scripts/mc_cost_surface.py` draws
random subsets of the four banded components as unmeasured and sweeps both. These
tests hold the named cases and the one number real data supplies: AMD's measured
21.43 bps band.
"""
from __future__ import annotations

import datetime as dt
import math

import pytest

from adaptive_apex.execution import cost_surface as cs
from adaptive_apex.execution.cost_registry import (
    CostRegistry, CostRegistryMisuse, CostSchedule, CostScheduleAbsent,
    build_default_registry,
)

AS_OF = dt.date(2026, 9, 26)
ABSENT_ROOT = "no_such_health_root_for_the_surface_tests"


def band_for(instrument, venue, account_class="retail_spot", *, side="BUY",
             size_usd=100_000.0, share_price_usd=None, registry=None):
    return cs.surface(instrument_id=instrument, venue_id=venue,
                      account_class=account_class, side=side, size_usd=size_usd,
                      as_of=AS_OF, share_price_usd=share_price_usd,
                      registry=registry, fee_state_root=ABSENT_ROOT)


# ───────────────────────────────── the pin: a point-estimate caller is refused

def test_a_band_is_not_a_number():
    b = band_for("BTC-USD", "kraken")
    for coerce in (float, int):
        with pytest.raises(cs.CostSurfaceMisuse) as exc:
            coerce(b)
        assert "not a number" in str(exc.value)


def test_worst_case_refuses_while_the_width_is_unresolved_and_names_the_gaps():
    """**The pin's substance.** Not that a point is unavailable, but that a
    point may not be used as though the uncertainty were zero."""
    b = band_for("BTC-USD", "kraken")
    assert not b.resolved
    with pytest.raises(cs.CostSurfaceMisuse) as exc:
        b.worst_case_bps
    for component in ("spread_cost", "slippage", "market_impact"):
        assert component in str(exc.value)
    assert "would read as certainty" in str(exc.value)


def test_contains_refuses_rather_than_answering_no_on_a_zero_width_band():
    """R6's third verdict asks *is this inside its own cost band*. On a
    zero-width band a naive implementation answers "no" and the cell fails
    instead of parking."""
    b = band_for("BTC-USD", "kraken")
    with pytest.raises(cs.CostSurfaceMisuse):
        b.contains(b.point_bps)


def test_the_point_is_still_available_and_is_exactly_the_registrys_total():
    """The surface invents no number. Refusing `point_bps` would only push a
    caller to `estimate.total_bps` and change nothing."""
    b = band_for("BTC-USD", "kraken")
    assert b.point_bps == b.estimate.total_bps == 80.0


# ───────────────────────────────── the measured finding

def test_all_twelve_registered_schedules_are_unresolved_today():
    """**THE FINDING, pinned so it is visible and so it EXPIRES.**

    Every registered schedule declares at least one banded component's
    uncertainty unmeasured, so the estate cannot compute a worst-case cost for
    anything it trades. `G15 CP-BAND` is the row that supplies the widths — when
    it lands this count drops and this test should be updated with the reason,
    not deleted.
    """
    reg = build_default_registry()
    unresolved = []
    for s in reg.schedules:
        assert set(s.unmeasured_uncertainty) <= set(cs.BANDED_COMPONENTS), (
            s.schedule_id, s.unmeasured_uncertainty)
        if set(s.unmeasured_uncertainty) & set(cs.BANDED_COMPONENTS):
            unresolved.append(s.schedule_id)
    assert len(reg.schedules) == 12
    assert len(unresolved) == 12, sorted(set(unresolved))


def test_amds_measured_band_is_wider_than_its_own_point_estimate():
    """The one real number here: Roll-15m over 6,534 pairs gives AMD a 21.43 bps
    band against a point of well under that. A zero band would have read as
    certainty about a figure three times wronger than its estimate."""
    b = band_for("AMD.US", "ibkr", side="SELL_TO_CLOSE", share_price_usd=160.0)
    assert b.component_widths["spread_cost"] == 21.43
    assert b.point_bps < 21.43, "the band is wider than the estimate"
    # unresolved because slippage and impact are unmeasured, but the FLOOR uses
    # the measured spread band
    assert not b.resolved
    assert b.worst_case_floor_bps == pytest.approx(b.point_bps + 21.43, abs=1e-9)


def test_kraken_has_no_measured_width_at_all_so_its_floor_is_its_point():
    b = band_for("BTC-USD", "kraken")
    assert b.component_widths == {"commission": 0.0, "spread_cost": None,
                                  "slippage": None, "market_impact": None}
    assert b.worst_case_floor_bps == b.point_bps


# ───────────────────────────────── the floor's asymmetry

def _one_schedule_registry(**over):
    base = next(s for s in build_default_registry().schedules
                if s.instrument_id == "BTC-USD" and s.version == "2")
    s = CostSchedule(**dict(base.__dict__))
    s.schedule_id = "TEST_SURFACE"
    s.instrument_id = "TEST-USD"
    for k, v in over.items():
        setattr(s, k, v)
    reg = CostRegistry()
    reg.register(s)
    return reg, s


def test_a_fully_declared_schedule_resolves_and_the_arithmetic_is_quadrature():
    reg, s = _one_schedule_registry(
        unmeasured_uncertainty=(), spread_spread_bps=3.0, slippage_spread_bps=4.0)
    b = band_for("TEST-USD", s.venue, s.account_class, registry=reg)
    assert b.resolved
    assert b.width.bps == pytest.approx(math.sqrt(3.0 ** 2 + 4.0 ** 2))   # 5.0
    assert b.worst_case_bps == pytest.approx(b.point_bps + 5.0)
    assert b.best_case_bps == pytest.approx(max(0.0, b.point_bps - 5.0))
    assert b.contains(b.point_bps)
    assert not b.contains(b.worst_case_bps + 1.0)


def test_the_floor_is_a_lower_bound_and_never_exceeds_the_worst_case():
    reg, s = _one_schedule_registry(
        unmeasured_uncertainty=(), spread_spread_bps=3.0, slippage_spread_bps=4.0)
    b = band_for("TEST-USD", s.venue, s.account_class, registry=reg)
    assert b.point_bps <= b.worst_case_floor_bps <= b.worst_case_bps


def test_the_floor_counts_only_the_measured_widths_when_unresolved():
    reg, s = _one_schedule_registry(
        unmeasured_uncertainty=("slippage",), spread_spread_bps=3.0,
        slippage_spread_bps=99.0)
    b = band_for("TEST-USD", s.venue, s.account_class, registry=reg)
    assert not b.resolved
    assert b.worst_case_floor_bps == pytest.approx(b.point_bps + 3.0), (
        "the 99.0 slippage width is declared unmeasured and must not be counted")


def test_a_partial_band_is_never_called_resolved():
    """Understating the width is how a zero gets back in."""
    reg, s = _one_schedule_registry(unmeasured_uncertainty=("market_impact",),
                                   spread_spread_bps=10.0)
    b = band_for("TEST-USD", s.venue, s.account_class, registry=reg)
    assert not b.resolved and b.unmeasured == ("market_impact",)


# ───────────────────────────────── the registry's refusals pass through

def test_an_unregistered_instrument_raises_the_registrys_own_error():
    """A surface that softened this would be a second cost source with weaker
    rules."""
    with pytest.raises(CostScheduleAbsent):
        band_for("NOT-REGISTERED", "kraken")


def test_a_per_share_schedule_still_refuses_without_the_share_price():
    """The row's own second pin."""
    with pytest.raises(CostRegistryMisuse) as exc:
        band_for("AMD.US", "ibkr", side="BUY", share_price_usd=None)
    assert "share price" in str(exc.value)


# ───────────────────────────────── the rung, reported and never applied

def test_the_rung_is_reported_and_never_substituted_for_the_registry():
    """CLAUDE.md: *"The registry changes only by a dated commit, never by the
    loop."* With no measurements root the note says so rather than going quiet."""
    b = band_for("BTC-USD", "kraken")
    assert "measured rung: none" in b.rung_note
    assert b.fee_rung is None
    assert b.point_bps == b.estimate.total_bps, "the rung changed no number"


def test_the_live_rung_agrees_with_the_registered_commission():
    """The estate's own measurement, via `G07`. Skipped by absence."""
    from adaptive_apex.execution import account_fee_state as afs
    if not afs.rungs("kraken", "BTC-USD"):
        pytest.skip("no measured rung on this machine")
    b = cs.surface(instrument_id="BTC-USD", venue_id="kraken",
                   account_class="retail_spot", side="BUY", size_usd=1_000.0,
                   as_of=AS_OF)
    assert "EQUAL" in b.rung_note
    assert "never applied" in b.rung_note


# ───────────────────────────────── T7's principle is not contradicted

def test_the_point_zeros_are_untouched_which_is_what_t7_pins():
    """`test_t7_unmeasured_components_are_declared_as_stated_gaps` asserts the
    POINT is zero and the gap is in `exclusions`. This build changes the WIDTH
    only, and that test must keep passing — asserted here from this side too."""
    b = band_for("BTC-USD", "kraken")
    assert b.estimate.spread_cost.bps == 0.0
    assert b.estimate.slippage.bps == 0.0
    assert b.estimate.market_impact.bps == 0.0
    assert any("not separately measured" in e for e in b.estimate.exclusions)


def test_the_summary_says_unresolved_and_at_least_rather_than_a_bare_figure():
    b = band_for("BTC-USD", "kraken")
    text = b.summary()
    assert "UNRESOLVED" in text and "AT LEAST" in text
    assert "EXCLUDED:" in text


# ───────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-zero-width-as-measured"], True),
    (["--plant-floor-as-worst"], True),
    (["--plant-partial-band"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_cost_surface.py",
         "--worlds", "300", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
