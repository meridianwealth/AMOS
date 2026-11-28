r"""`G08 CP-SURFACE` — one entry point, a band, and an UNRESOLVED width is not zero.

The row's pin: *"one entry point returning a BAND, not a point; a per-share
schedule still REFUSES without the share price."* Addendum 363 step 7 adds: *"the
band's width is the instrument profile's own measured error, and a point-estimate
caller is refused."*

**TEN OF TWELVE REGISTERED SCHEDULES ARE UNRESOLVED** — corrected 2026-09-26,
when `G15 CP-BAND` registered the measured band for the two OPEN kraken schedules
(addendum 440). It read "every registered schedule" until then, and the live
registry exercised one branch of this module and never the other.
`scripts/mc_cost_surface.py` draws random subsets of the four banded components
as unmeasured and sweeps both regardless, because two resolved rows out of twelve
is still not a sweep. These tests hold the named cases and the two numbers real
data supplies: AMD's measured 21.43 bps spread band, and BTC-USD's 80.8986 worst
case.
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
    point may not be used as though the uncertainty were zero.

    **RE-POINTED 2026-09-26 when `G15 CP-BAND` landed** (addendum 440). This read
    BTC-USD, which now RESOLVES — its band is measured. ISUS carries a 20bps
    spread PLACEHOLDER and is genuinely unmeasured, so the criterion is unchanged
    and still live; only the instrument moved.
    """
    b = band_for("ISUS", "ibkr")
    assert not b.resolved
    with pytest.raises(cs.CostSurfaceMisuse) as exc:
        b.worst_case_bps
    for component in ("spread_cost", "slippage", "market_impact"):
        assert component in str(exc.value)
    assert "would read as certainty" in str(exc.value)


def test_contains_refuses_rather_than_answering_no_on_a_zero_width_band():
    """R6's third verdict asks *is this inside its own cost band*. On a
    zero-width band a naive implementation answers "no" and the cell fails
    instead of parking.

    Re-pointed to ISUS when `G15` gave BTC-USD a measured band.
    """
    b = band_for("ISUS", "ibkr")
    with pytest.raises(cs.CostSurfaceMisuse):
        b.contains(b.point_bps)


def test_the_point_is_still_available_and_is_exactly_the_registrys_total():
    """The surface invents no number. Refusing `point_bps` would only push a
    caller to `estimate.total_bps` and change nothing."""
    b = band_for("BTC-USD", "kraken")
    assert b.point_bps == b.estimate.total_bps == 80.0


# ───────────────────────────────── the measured finding

def test_twelve_of_fourteen_are_still_unresolved_and_which_two_are_not():
    """**UPDATED 2026-09-26 WITH THE REASON, as this test's own instruction
    required** (addendum 440, `G15 CP-BAND`).

    It read "all twelve are unresolved". `G15` registered the measured band for
    the two OPEN kraken schedules, so the estate can now compute a worst-case
    cost for BTC-USD and XRP-USD — its two ratified `traded_universe` members —
    and for nothing else. **BTC-USD v1 is deliberately still unresolved**: it
    closed 2026-07-31, before the measurement, and today's knowledge is not
    applied backwards.

    **UPDATED AGAIN 2026-09-26 (addendum 441, `G16 CP-FX-MXNZAR`):** thirteen
    schedules now, and still only TWO resolve. MXNZAR v2 carries a measured
    Roll-15m SPREAD band, but its slippage and impact are still unmeasured — a
    measured COMPONENT is not a measured BAND, and conflating them is exactly
    the error this module exists to prevent.

    **UPDATED AGAIN 2026-09-30 (addendum 454, `G17 CP-FX-CHFZAR`):** fourteen
    schedules, twelve unresolved, and still only the same TWO resolve. CHFZAR
    v2 carries a spread band MEASURED from the venue's own realtime quotes —
    the first component width in this registry derived from quotes rather than
    from bars — and it is **still unresolved**, for exactly MXNZAR v2's reason:
    no fx depth feed exists, so its slippage and impact are unmeasured. That
    two successive rows both measured a spread and both stayed unresolved is
    the distinction holding, not a failure to improve.


    **UPDATED AGAIN 2026-10-01 (addendum 490, `G18 CP-FX-CHFSGD`):** fifteen
    schedules, thirteen unresolved, and still only the same TWO resolve. CHFSGD
    v2 carries a SYNTHETIC spread - USD.CHF 0.2396 + USD.SGD 0.3126, measured
    from the venue's own realtime quotes - and is **still unresolved**, for the
    third time running and for exactly MXNZAR v2's and CHFZAR v2's reason: no fx
    depth feed exists, so slippage and impact are unmeasured. **Three successive
    rows have now measured a spread and all three stayed unresolved**, which is
    the component-versus-band distinction holding rather than a failure to
    improve.

    **UPDATED AGAIN 2026-10-16 (F81 / CL-281):** eighteen schedules, sixteen
    unresolved, and still only the same TWO resolve. AMD.US v2 and CHRW.US v2
    carry a spread POINT read from the account's own (delayed, regular-hours)
    IBKR quotes with a live one-tick floor, and a band that is one day's
    p90 - min - and both are **still unresolved**, for the US rows' own
    reason since 2026-09-22: slippage and impact are 0.0 and never measured.
    A measured spread point under a measured-width rule is the distinction
    holding for the fourth time.

    When the count changes again, update it with the reason in the same way.
    """
    reg = build_default_registry()
    resolved, unresolved = [], []
    for s in reg.schedules:
        assert set(s.unmeasured_uncertainty) <= set(cs.BANDED_COMPONENTS), (
            s.schedule_id, s.unmeasured_uncertainty)
        key = f"{s.instrument_id}@{s.version}"
        (unresolved if set(s.unmeasured_uncertainty) & set(cs.BANDED_COMPONENTS)
         else resolved).append(key)
    # 15 as of 2026-10-01: CHFSGD v2, the synthetic (G18, addendum 490).
    # Sixteen as of 2026-10-05: ISUS v3, the MEASURED schedule (`G37
    # CP-FEE-FLOOR`, addendum 573) - IBKR's own what-if arithmetic on
    # account U-REDACTED put commission at max(1.00, 5.285 bps x notional),
    # against v2's rate PLUS the minimum, which overstated it 1.50x-2.15x.
    # It is the first row on the third fee form `notional_bps_min_v1`.
    # v2 CLOSES 2026-10-05 where v3 opens and is retained, so a September
    # decision still resolves the 2.34 it was charged.
    # Twenty-one as of 2026-10-16: SPY.US, EURUSD.FOREX, XAUUSD.FOREX v1
    # (F12, addendum 767) - interim, UNMEASURED, every band unresolved.
    # Twenty-four as of 2026-10-19: CHFSGD, CHFZAR, MXNZAR v3 (F82 / CL-300 (2026-10-19, ledger addendum of this date)).
    # Twenty-nine as of 2026-11-04: the five first versions of R-CL504-1 (F128 / CL-504).
    # Sixty-one as of 2026-11-16: the 32 first versions of R-CL694-1 (F128 / CL-694).
    assert len(reg.schedules) == 61
    assert sorted(resolved) == ["BTC-USD@2", "XRP-USD@1"], sorted(resolved)
    # 13 -> 14 on 2026-10-05: ISUS v3 (G37, addendum 573). Same reason as
    # v1 and v2 - the 20bps spread placeholder is unverified, so the row is
    # unresolved for a band even though its commission is MEASURED.
    # 14 -> 16 on 2026-10-16: AMD.US v2 and CHRW.US v2 (F81, CL-281), slippage
    # and impact still unmeasured on the US rows.
    # 16 -> 19 on 2026-10-16: SPY.US, EURUSD.FOREX, XAUUSD.FOREX v1 (F12) -
    # two bounds for points, one Roll-15m point with slippage and impact
    # unmeasured; none has a measured band.
    # 19 -> 22 on 2026-10-19: the three crosses' v3 (F82 / CL-300 (2026-10-19, ledger addendum of this date)),
    # which carry v2's unmeasured slippage and impact unchanged.
    # 22 -> 27 on 2026-11-04: MCK.US, PSO.US, ABBN.SW, DPLM.LSE, 009150.KO v1
    # (F128 / CL-504): each spread point a bound, no band measured for any.
    # 27 -> 59 on 2026-11-16: the 32 hold-route rows of R-CL694-1 (F128 /
    # CL-694), each spread point a bound, slippage and impact unmeasured.
    assert len(unresolved) == 59, sorted(unresolved)
    for closed in ("BTC-USD@1", "MXNZAR.FOREX@1", "CHFZAR.FOREX@1"):
        assert closed in unresolved, (
            f"{closed} is a CLOSED period and keeps its unmeasured mark")
    # **AND MXNZAR v2 IS STILL UNRESOLVED, which is the whole distinction.**
    # `G16` measured its SPREAD; its slippage and impact remain unmeasured
    # because there is no fx depth feed. A measured COMPONENT is not a measured
    # BAND, and the first draft of this update conflated the two.
    assert "MXNZAR.FOREX@2" in unresolved


def test_amds_measured_band_is_wider_than_its_own_point_estimate():
    """The one real number here: Roll-15m over 6,534 pairs gives AMD a 21.43 bps
    band against a point of well under that. A zero band would have read as
    certainty about a figure three times wronger than its estimate.

    **`G22 CP-HALFSPREAD` (2026-10-01): the registered band is still 21.43 —
    that is the FULL spread's uncertainty — and the band ON ONE SIDE is half
    of it, 10.715. The registered figure did not move; what one side pays
    did."""
    b = band_for("AMD.US", "ibkr", side="SELL_TO_CLOSE", share_price_usd=160.0)
    assert b.component_widths["spread_cost"] == 21.43 / 2
    assert b.point_bps < 21.43 / 2, "the band is wider than the estimate"
    # unresolved because slippage and impact are unmeasured, but the FLOOR uses
    # the measured spread band
    assert not b.resolved
    assert b.worst_case_floor_bps == pytest.approx(b.point_bps + 21.43 / 2, abs=1e-9)


def test_kraken_NOW_has_a_measured_width_and_its_floor_equals_its_worst_case():
    """**UPDATED 2026-09-26 (addendum 440).** This read "no measured width at
    all", which was true until `G15` registered the band. With every banded
    component declared, the FLOOR and the WORST CASE coincide — there is no
    unmeasured remainder for the floor to exclude, which is the floor's whole
    reason for existing.

    **UPDATED AGAIN 2026-10-02 (`G27 CP-IMPACT-GUM`, addendum 512):** the
    impact band was re-derived from BTC-USD's OWN worst measured day,
    ~~0.8952~~ **2.2551** = 3.9059 / sqrt(3). The property under test —
    floor equals worst case when nothing is unmeasured — is unchanged; only the
    figure moved, and it moved because it is a cost act.
    """
    b = band_for("BTC-USD", "kraken")
    # `G22 CP-HALFSPREAD`: half of the registered 0.0782 full-spread sd.
    assert b.component_widths["spread_cost"] == 0.0782 / 2
    assert b.component_widths["market_impact"] == pytest.approx(2.2551)
    assert b.component_widths["slippage"] == 0.0
    assert b.resolved
    assert b.worst_case_floor_bps == pytest.approx(b.worst_case_bps, abs=1e-12)


def test_a_CLOSED_kraken_period_still_has_no_measured_width():
    """The bitemporal half of the same fact, and the reason the band went on the
    open schedules only."""
    b = cs.surface(instrument_id="BTC-USD", venue_id="kraken",
                   account_class="retail_spot", side="BUY", size_usd=100_000.0,
                   as_of=dt.date(2026, 6, 15), fee_state_root=ABSENT_ROOT)
    assert b.estimate.schedule_version == "1"
    assert not b.resolved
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
    # `impact_spread_bps=0.0` since `G15`: this case means "exactly these two
    # widths", and the BTC-USD v2 row it is built from now carries a third.
    reg, s = _one_schedule_registry(
        unmeasured_uncertainty=(), spread_spread_bps=3.0, slippage_spread_bps=4.0,
        impact_spread_bps=0.0)
    b = band_for("TEST-USD", s.venue, s.account_class, registry=reg)
    assert b.resolved
    # `G22 CP-HALFSPREAD` (2026-10-01). **SUB-LINEAR, and that is correct.**
    # The spread width halves 3.0 -> 1.5; the 4.0 slippage width does not
    # move, and a band combines in QUADRATURE, so the total goes 5.0 ->
    # 4.272, not 2.5. Written as the expression so the sub-linearity is
    # visible here rather than buried in a literal.
    want = math.sqrt(1.5 ** 2 + 4.0 ** 2)                       # 4.2720...
    assert b.width.bps == pytest.approx(want)
    assert b.worst_case_bps == pytest.approx(b.point_bps + want)
    assert b.best_case_bps == pytest.approx(max(0.0, b.point_bps - want))
    assert b.contains(b.point_bps)
    assert not b.contains(b.worst_case_bps + 1.0)


def test_the_floor_is_a_lower_bound_and_never_exceeds_the_worst_case():
    reg, s = _one_schedule_registry(
        unmeasured_uncertainty=(), spread_spread_bps=3.0, slippage_spread_bps=4.0,
        impact_spread_bps=0.0)
    b = band_for("TEST-USD", s.venue, s.account_class, registry=reg)
    assert b.point_bps <= b.worst_case_floor_bps <= b.worst_case_bps


def test_the_floor_counts_only_the_measured_widths_when_unresolved():
    reg, s = _one_schedule_registry(
        unmeasured_uncertainty=("slippage",), spread_spread_bps=3.0,
        slippage_spread_bps=99.0, impact_spread_bps=0.0)
    b = band_for("TEST-USD", s.venue, s.account_class, registry=reg)
    assert not b.resolved
    # `G22 CP-HALFSPREAD`: the 3.0 spread width halves to 1.5. **The thing
    # this check exists for is untouched** — the 99.0 unmeasured slippage
    # width is still excluded, which is why the floor is 1.5 above the point
    # and not 100.5.
    assert b.worst_case_floor_bps == pytest.approx(b.point_bps + 1.5), (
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
    """Re-pointed to ISUS when `G15` gave BTC-USD a measured band."""
    b = band_for("ISUS", "ibkr")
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
