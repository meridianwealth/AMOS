r"""`G27 CP-IMPACT-GUM` — the coverage factor, and XRP stops wearing BTC's band.

**THE ROW'S DIAGNOSIS IS WITHDRAWN, with the arithmetic that withdraws it.**

The row held that the registered `u = 0.8952` was *"2x GUM's"* — a misreading of
JCGM 100:2008 §4.3.7, whose `a` is the half-width `(a+ − a−)/2`. On `[0, 1.5505]`
that half-width is 0.7752 and §4.3.7 reads `u = 0.4476`.

**But §4.3.7 gives a PAIR, and its `u` goes WITH an estimate at the MIDPOINT.**
The registered point is at the FLOOR — which is where `G28 CP-IMPACT-FORM` puts
it, because impact beyond the touch is *exactly* 0.0 while the order fits at the
touch. The correct second moment about a floor-anchored point is the RMS
deviation, `E[(X−0)²] = m²/3`, giving `u = m/√3 = 0.8952`. **The registered
figure was coherent**, and this file reproduces both conventions by simulation
rather than by citation, because the estate has now misread this clause once.

**AND THE ROW'S REMEDY WOULD NOT HAVE FIXED THE ROW'S COMPLAINT.** It objected
that `point + u` understates the measured maximum. That is true under *both*
conventions: `0.7752 + 0.4476 = 1.2228` also falls short of 1.5505. Adopting
GUM's pair would have moved the understatement from 1.73x to 1.27x and set a
non-zero impact POINT, which `G28` refutes.

**THE REAL DEFECT IS THE MISSING COVERAGE FACTOR.** GUM §6.2.1 and §6.3: a
standard uncertainty is a one-sigma-equivalent dispersion and a coverage
interval requires an EXPANDED uncertainty `U = k·u_c`.
`CostBand.worst_case_bps` returns `point + u_c` with `k` implicitly 1, so on a
width dominated by one rectangular term it covers `1/√3` = **57.7% of the
range** while being named a worst case.

**AND THE MATERIAL DEFECT THE ROW NEVER NAMED: XRP-USD wore BTC-USD's band.**
XRP was registered 2026-09-26 (addendum 425) on Kraken's published fee tier, and
the addendum said the fee was *"the only part that carries over"*. The impact
band carried over too, unexamined. Measured on XRP's own book 2026-10-02, 12
samples: **median 8.1056 bps and max 9.0647 at USD 500,000**, against BTC's
0.5203 the same day. The shared figure was **~10x too narrow for XRP** — and XRP
is one of only two schedules whose width RESOLVES, so it was in live use rather
than latent.

**THE SOURCE THAT ARGUES THE OTHER WAY**, and it is the authoritative one:
**JCGM 101:2008 (GUM Supplement 1)** holds that the GUM's linear/quadrature
framework can fail where the model is non-linear or the input distributions are
markedly asymmetric, and prescribes a Monte Carlo propagation of distributions
instead. A threshold quantity — exactly 0.0 below the touch, rising above it —
is both. So the quadrature treatment is a *convenience* here and not the
rigorous answer; `scripts/mc_impact_band_coverage.py` is what JCGM 101 asks for,
and it is why the coverage claim is simulated rather than asserted.

**B-grade, and who is selling what:** ISO 14253-1 decision rules and
calibration-lab guidance favour worst-case (arithmetic) stacking over RSS for
conformity decisions, because RSS under-covers when a limit must not be
exceeded. That guidance comes from calibration houses and gauge makers, who sell
conformity assessment and carry the liability — so a conservative stack flatters
their position. Allowed to shape: it supports keeping a *declared bound* visible
rather than only a standard uncertainty. Not leaned on for the figure.
"""
from __future__ import annotations

import datetime as dt
import math
import random

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.execution.cost_surface import (
    GUM_K_RECTANGULAR,
    CostSurfaceMisuse,
    surface,
)

AS_OF = dt.date(2026, 10, 2)
BTC_MAX = 3.9059
XRP_MAX = 9.0647


def band(instrument: str):
    reg = build_default_registry()
    return surface(instrument_id=instrument, venue_id="kraken",
                   account_class="retail_spot", side="BUY", size_usd=10_000.0,
                   as_of=AS_OF, registry=reg, fee_state_root=None)


# ------------------------------------------- the withdrawn diagnosis

def test_the_registered_u_is_the_RMS_about_a_FLOOR_point_simulated_not_cited():
    """Both conventions reproduced from the distribution itself. The estate has
    misread §4.3.7 once; a second citation is not evidence."""
    m = 1.5505
    rng = random.Random(11)
    xs = [rng.uniform(0.0, m) for _ in range(200_000)]
    rms_floor = math.sqrt(sum(x * x for x in xs) / len(xs))
    rms_mid = math.sqrt(sum((x - m / 2.0) ** 2 for x in xs) / len(xs))
    assert rms_floor == pytest.approx(m / math.sqrt(3), abs=5e-3)
    assert rms_floor == pytest.approx(0.8952, abs=5e-3)
    assert rms_mid == pytest.approx((m / 2.0) / math.sqrt(3), abs=5e-3)
    assert rms_mid == pytest.approx(0.4476, abs=5e-3)


def test_NEITHER_convention_puts_point_plus_u_at_the_measured_maximum():
    """The row's complaint, shown to be true of its own remedy too — which is
    why the remedy was not adopted."""
    m = 1.5505
    assert 0.0 + 0.8952 < m, "floor-anchored pair understates"
    assert (m / 2.0) + 0.4476 < m, "GUM's own pair ALSO understates"
    assert 0.0 + math.sqrt(3) * 0.8952 == pytest.approx(m, abs=1e-3)


# ------------------------------------------- the coverage factor

def test_the_coverage_factor_is_root_three_and_says_why_not_two():
    """`k = 2` is GUM §6.3.3's ~95% figure and assumes an approximately normal
    combined distribution, which follows from several comparable contributions.
    This width is dominated by ONE rectangular term, so normality is not
    available and `k = 2` would be a borrowed number."""
    assert GUM_K_RECTANGULAR == pytest.approx(math.sqrt(3.0))
    import adaptive_apex.execution.cost_surface as cs
    import inspect
    src = inspect.getsource(cs)
    assert "k = 2 is NOT the right default here" in src


def test_worst_case_is_point_plus_ONE_u_and_the_bound_applies_k():
    b = band("BTC-USD")
    assert b.worst_case_bps == pytest.approx(b.point_bps + b.width.bps)
    assert b.coverage_bound_bps() == pytest.approx(
        b.point_bps + math.sqrt(3) * b.width.bps)
    assert b.coverage_bound_bps() > b.worst_case_bps


def test_the_coverage_bound_recovers_the_MEASURED_MAXIMUM():
    """The point of choosing `k = √3`: for a bounded non-negative quantity the
    expanded uncertainty IS the measured max, not an approximation of it."""
    b = band("BTC-USD")
    assert b.coverage_bound_bps() - b.point_bps == pytest.approx(
        BTC_MAX, abs=5e-3)
    x = band("XRP-USD")
    assert x.coverage_bound_bps() - x.point_bps == pytest.approx(
        XRP_MAX, abs=5e-3)


def test_one_u_covers_only_fifty_eight_percent_of_the_range():
    """The understatement, as a number. Being named a worst case while covering
    57.7% is the defect `G27` was really about."""
    assert 1.0 / math.sqrt(3) == pytest.approx(0.5774, abs=1e-4)


def test_a_non_positive_coverage_factor_is_refused():
    b = band("BTC-USD")
    for k in (0.0, -1.0):
        with pytest.raises(CostSurfaceMisuse, match="must be positive"):
            b.coverage_bound_bps(k)


def test_the_bound_RAISES_while_the_width_is_unresolved():
    """A bound over an unmeasured width reads as certainty, which is what `k`
    exists to stop rather than to paper over."""
    b = surface(instrument_id="ISUS", venue_id="ibkr",
                account_class="retail_spot", side="BUY", size_usd=10_000.0,
                as_of=AS_OF, registry=build_default_registry(),
                fee_state_root=None)
    assert not b.width.resolved
    with pytest.raises(CostSurfaceMisuse, match="UNRESOLVED"):
        b.coverage_bound_bps()


def test_worst_case_bps_did_NOT_change_value_only_its_documented_meaning():
    """Behaviour-preserving by design: no gate moves because a name was
    corrected. The figure is still `point + u_c`."""
    b = band("BTC-USD")
    assert b.worst_case_bps == pytest.approx(b.point_bps + b.width.bps,
                                             abs=1e-12)
    import inspect
    import adaptive_apex.execution.cost_surface as cs
    doc = inspect.getdoc(cs.CostBand.worst_case_bps) or ""
    assert "NOT a bound" in doc
    assert "57.7%" in doc


# ------------------------------------------- XRP stops wearing BTC's band

def test_the_two_kraken_schedules_carry_DIFFERENT_impact_bands():
    """**The material finding.** A shared band cannot notice that one
    instrument is ten times more impactful than the other."""
    btc = next(s for s in build_default_registry().schedules
               if s.instrument_id == "BTC-USD" and s.version == "2")
    xrp = next(s for s in build_default_registry().schedules
               if s.instrument_id == "XRP-USD" and s.version == "1")
    assert btc.impact_spread_bps != xrp.impact_spread_bps
    assert xrp.impact_spread_bps > btc.impact_spread_bps * 2.0
    for s in (btc, xrp):
        assert s.impact_spread_bps != 0.8952, (
            f"{s.schedule_id} still carries the single shared band")


def test_each_band_is_its_own_instruments_measured_max_over_root_three():
    btc = next(s for s in build_default_registry().schedules
               if s.instrument_id == "BTC-USD" and s.version == "2")
    xrp = next(s for s in build_default_registry().schedules
               if s.instrument_id == "XRP-USD" and s.version == "1")
    assert btc.impact_spread_bps == pytest.approx(BTC_MAX / math.sqrt(3),
                                                  abs=1e-3)
    assert xrp.impact_spread_bps == pytest.approx(XRP_MAX / math.sqrt(3),
                                                  abs=1e-3)


def test_the_XRP_band_WIDENED_which_is_the_safe_direction():
    """A wider band makes cost LESS certain and so admits fewer cells. Had the
    repair narrowed a band, it would have flattered the book and needed a
    ruling rather than a measurement."""
    xrp = next(s for s in build_default_registry().schedules
               if s.instrument_id == "XRP-USD" and s.version == "1")
    assert xrp.impact_spread_bps > 0.8952


def test_the_evidence_grade_differs_between_the_two_and_is_STATED():
    """BTC has three measured days, XRP one. The asymmetry must be readable in
    the SCHEDULE'S OWN stated gaps, or a future session will treat them as
    equally grounded.

    Asserted against `stated_gaps` rather than against the module source: the
    gaps are what `cost_surface` reports to a caller, so that is where a grade
    has to be legible.
    """
    for inst, ver in (("BTC-USD", "2"), ("XRP-USD", "1")):
        s = next(x for x in build_default_registry().schedules
                 if x.instrument_id == inst and x.version == ver)
        gaps = " ".join(s.stated_gaps)
        assert "worst of three measured days" in gaps, inst
        assert "from ONE day" in gaps, inst
        assert "IMPACT BAND" in gaps and "PROVISIONAL" in gaps, inst
        assert "weaker grade" in gaps, inst
