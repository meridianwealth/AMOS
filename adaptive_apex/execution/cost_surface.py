r"""What does it cost to trade THIS instrument at THIS size, and how wrong could that be.

`G08 CP-SURFACE` (register row; ledger addendum 363 step 7: *"the one entry
point, returning a band. Pin: the band's width is the instrument profile's own
measured error, and a point-estimate caller is refused."*)

THE GAP, NAMED BEFORE BUILDING (R3), AND THE ROW'S FRAMING IS WRONG IN A USEFUL WAY
===================================================================================
The row says *"the registry answers nine, as a POINT"*. **Measured 2026-09-26,
neither half is right, and what is actually wrong is sharper.**

  * It answers **twelve**, not nine (XRP-USD and the ISUS tiered version landed
    after 363 was written).
  * **It does not answer as a point.** `Amount` has carried `spread_bps` since
    M4, `total_spread_bps` combines the components in quadrature, and the four
    US-equity schedules populate it for real: AMD reads **6.86 bps point against
    a 21.43 bps band** — three times its own estimate, from Roll-15m over 6,534
    pairs.

**THE REAL DEFECT: the eight other schedules report a band of exactly 0.000,
and every one of them is marked "interim, UNMEASURED".** A zero band on an
unmeasured figure reads as certainty. It is the same error
`test_t7_unmeasured_components_are_declared_as_stated_gaps` already forbids for
the POINT — *"zero in the schedule because they were not measured ... required
to be reported rather than read as a measurement of zero"* — surviving in the
WIDTH, where no test looked.

**AND NOTHING CONSUMES THE BAND TODAY.** Routed rather than assumed (R4 step 4,
*who consumes it*): `total_spread_bps` has no reader outside the registry
itself, and `cost_model.py` reads `entry.spread_cost.bps`, the spread COMPONENT,
not the band. So this build changes no verdict, and the row that makes the band
decide anything is `G09 CP-FABRIC-COST`, where R6's NOT SURE verdict parks a
cell inside its own cost band.

WHAT THIS ADDS THAT THE PIN DOES NOT REQUIRE
==============================================
**A width is RESOLVED or it is UNRESOLVED, and there is no third state that
looks like zero.** `CostSchedule.unmeasured_uncertainty` declares, per schedule,
which components' widths are not measurements — the structural half of what
`stated_gaps` says in prose, declared rather than parsed because `REG-35e`
break-tested a keyword gate over this estate's own sentences to 0 of 6.

So `CostBand.width` is `None` when any contributing component's width is
undeclared, and the surface **names which ones**. A caller wanting a worst case
must therefore handle "we do not know how wrong this is", which is exactly the
input R6's third verdict needs.

HOW THE POINT-ESTIMATE CALLER IS REFUSED
==========================================
Three refusals, and the middle one is the load-bearing one:

  1. `float(band)` and `int(band)` RAISE. A band is not a number, and the
     cheapest way to misuse one is to coerce it.
  2. **`band.worst_case_bps` RAISES while the width is unresolved**, naming the
     components. A gate that wants one number to compare against a threshold
     cannot get it without either a measured width or an explicit decision to
     proceed without one. **That is the pin's substance**: not that a point is
     unavailable, but that a point cannot be used as though the uncertainty were
     zero.
  3. `point_bps` remains available and is not the refusal's target — it is the
     best estimate and a legitimate part of the band. Refusing it would only
     push callers to `estimate.total_bps` and change nothing.

WHAT IT READS, AND FROM WHERE
===============================
The registry for the dated schedule, and `account_fee_state` (`G07`) for what
the account was actually MEASURED to be charged as of the same date. Where both
exist the surface reports whether they agree — the same comparison the nightly
`COST DRIFT` line makes, available at the point of a decision rather than only
in a report. **The rung never overrides the registry:** CLAUDE.md's rule is that
the registry changes by a dated commit and never by a measurement loop.

`G25 CP-TIER-LADDER`, 2026-09-28 — THIS SURFACE IS NOW THE CONSUMER
====================================================================
The paragraph above is still true of the RUNG, and it was also the gap. Reporting
a divergence and declining to act on it left the estate pricing at a rate nothing
kept current: `G07` measured the rung, `G08` printed it beside the registered
figure with the words *"reported, never applied"*, and **no code anywhere consumed
either.** Hussain found that by reading the XRP registration on 2026-09-28; the
dated note under ledger addendum 441 is the finding.

**What changed, and WHERE — the second placement, because the first was wrong.**
The commission leg is now the TIER-RESOLVED rung, chosen at the lookup date by the
rule in `execution/fee_ladder.py`. **That happens in `CostRegistry.resolve`, not
here.** The first build rebased `point_bps` inside this surface and `mc_cost_surface`
I5 — *"`point_bps` is EXACTLY the registry's `total_bps`; the surface invents no
number"* — went RED on the first full run. **The check was right and the placement
was wrong:** a surface that rebases a point is a second cost source, which is
R-002's own shape, and the registry already carries both dates. So this surface
still invents nothing; it reports the resolution the registry made.

What did NOT change is the rule the paragraph above states, because **the ladder is
the dated commit.** Committing a ladder pre-authorises the rates on it; a
measurement picks among them; a measured rate off the ladder raises. So the loop
still authors no rate — it supplies a position.

**It lands numerically silent, and that is deliberate rather than lucky.** The
venue's own `maxfee` equals its current `fee`, so the resolved rung IS the
registered 80 bps for BTC-USD and XRP-USD today, and the tier exposure is 0.0.
Every figure this surface produced yesterday it produces today. The mechanism
starts mattering the day the tier moves, which is the only day it could have
mattered anyway.

**A `LadderContradiction` PROPAGATES rather than becoming a note.** R4 clause (a):
the contradiction is the finding. A contradiction means the estate does not know
what it is being charged, and pricing on a disputed number is worse than refusing
— the same reason this surface already raises whatever the registry raises instead
of softening it.

**The asymmetry in how the two sides are used is deliberate.** The room ABOVE the
point — how much dearer the tier could be — is the commission Amount's own WIDTH,
so this surface's quadrature carries it into `worst_case_bps` with nothing here
special-casing a tier, because a gate must never under-state cost. The room BELOW
is reported on the resolution and is deliberately NOT widened into
`best_case_bps`: opening the best case by the ladder's 75-bps span would make
`contains()` accept almost any figure and would quietly gut R6's *NOT SURE*
verdict, which is a real check.
"""
from __future__ import annotations

import math

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, Optional, Tuple

from .cost_registry import (
    Amount, CostRegistry, RegistryCostEstimate, build_default_registry,
)

#: The components whose width this surface bands. `transaction_tax`,
#: `fx_conversion` and `custody_platform` are contractual rates rather than
#: estimates — a tax rate has no measurement error — so they carry no width and
#: are not banded.

#: `G27 CP-IMPACT-GUM` (2026-10-02). **The coverage factor the surface never
#: had**, and its absence is the defect `G27` was really about.
#:
#: **GUM JCGM 100:2008 SS6.2.1 and SS6.3**: a standard uncertainty `u` is a
#: ONE-SIGMA-EQUIVALENT dispersion, not a bound. A coverage interval requires an
#: EXPANDED uncertainty `U = k * u_c`. `CostBand.worst_case_bps` returns
#: `point + u_c` with `k` implicitly 1, so for a single rectangular input it
#: covers `1/sqrt(3)` = **57.7% of the range while being called a worst case.**
#:
#: `k = sqrt(3)` recovers the FULL half-width of a rectangular distribution
#: exactly, which is why it is named here: for the impact band, whose input is
#: a bounded non-negative quantity, `point + sqrt(3) * u` is the measured
#: maximum and not an approximation of it.
#:
#: **k = 2 is NOT the right default here.** GUM SS6.3.3's `k = 2` for ~95%
#: assumes the combined distribution is approximately normal, which follows
#: from the central limit theorem over SEVERAL comparable contributions. This
#: surface's resolved width is dominated by ONE rectangular term, so normality
#: is not available and `k = 2` would be a borrowed number.
GUM_K_RECTANGULAR = math.sqrt(3.0)

BANDED_COMPONENTS: Tuple[str, ...] = (
    "commission", "spread_cost", "slippage", "market_impact",
)


class CostSurfaceMisuse(Exception):
    """The caller asked the surface for something it must not provide.

    Chiefly: a single number to gate on while the width is unresolved.
    """


@dataclass(frozen=True)
class Width:
    """A half-width in bps, or an explicit absence with its reason.

    `bps is None` means UNRESOLVED — not zero, and not small. The distinction is
    the whole point of this module.
    """

    bps: Optional[float]
    basis: str
    unmeasured: Tuple[str, ...] = ()
    #: The quadrature of the widths that ARE measured — a LOWER BOUND on the
    #: true width, never the width. See `CostBand.worst_case_floor_bps` for the
    #: asymmetry that makes it usable.
    floor_bps: float = 0.0

    @property
    def resolved(self) -> bool:
        return self.bps is not None


@dataclass(frozen=True)
class CostBand:
    """The cost of one trade, with how wrong it could be. Never a bare number."""

    point_bps: float
    width: Width
    estimate: RegistryCostEstimate
    component_widths: Dict[str, Optional[float]] = field(default_factory=dict)
    fee_rung: object = None                 # `account_fee_state.FeeRung` or None
    rung_note: str = ""
    #: `G25`: mirrors `estimate.tier`. The surface REPORTS the resolution and
    #: applies none of it — the registry applied it, which is why I5 still holds.
    tier: object = None

    # ---------------------------------------------------------------- refusals
    def __float__(self):
        raise CostSurfaceMisuse(
            "a cost band is not a number. Use `point_bps` for the estimate, or "
            "`worst_case_bps` to gate on it — which refuses while the width is "
            "unresolved, deliberately.")

    def __int__(self):
        raise CostSurfaceMisuse("a cost band is not a number; see __float__")

    @property
    def worst_case_bps(self) -> float:
        """`point + u_c` — **a 1-sigma-equivalent, NOT a bound.** See
        `coverage_bound_bps` for a coverage interval.

        **The pin's substance.** A gate comparing cost to a threshold must
        either have a measured width or say out loud that it is proceeding
        without one (`point_bps`, with the unresolved list in hand).

        **NAMING CORRECTED 2026-10-02 (`G27 CP-IMPACT-GUM`), behaviour
        unchanged.** This returns `point + u_c` with the coverage factor
        implicitly 1. GUM JCGM 100:2008 SS6.2.1 requires `U = k * u_c` for a
        coverage interval, so on a width dominated by one rectangular term this
        covers `1/sqrt(3)` = **57.7% of the range** — it is the standard
        uncertainty added to the point, which is a useful quantity and is not
        the worst case its name suggests. The figure is UNCHANGED so no gate
        moves; what changed is that the understatement is now written down, and
        `coverage_bound_bps()` exists for callers that need the bound.
        """
        if not self.width.resolved:
            raise CostSurfaceMisuse(
                f"the cost band for {self.estimate.instrument_id} is UNRESOLVED: "
                f"no measured uncertainty for {list(self.width.unmeasured)}. "
                "A worst case computed from a zero width would read as "
                "certainty. Either measure those components, or gate on "
                "`point_bps` and record that the band was unknown.")
        return self.point_bps + float(self.width.bps)


    def coverage_bound_bps(self, k: float = GUM_K_RECTANGULAR) -> float:
        """`point + k * u_c` — an EXPANDED uncertainty, GUM JCGM 100:2008 SS6.2.1.

        `G27 CP-IMPACT-GUM` (2026-10-02). **`worst_case_bps` is `point + u_c`,
        which is not a bound**: a standard uncertainty is a one-sigma-equivalent
        dispersion, and for a rectangular input `point + 1u` covers 57.7% of the
        range. Reading it as a worst case understates by `sqrt(3)`.

        The default `k = sqrt(3)` recovers a rectangular input's full half-width
        exactly, so for the impact band this returns the MEASURED MAXIMUM rather
        than an approximation of it. A caller wanting a different coverage must
        name its own `k`, because a coverage factor is a claim about the
        combined distribution's shape and not a free parameter.

        Raises while the width is unresolved, exactly as `worst_case_bps` does:
        a bound computed from an unmeasured width would read as certainty.
        """
        if float(k) <= 0.0:
            raise CostSurfaceMisuse(
                f"the coverage factor must be positive (got {k}): a "
                f"non-positive k would narrow the interval below the point")
        if not self.width.resolved:
            raise CostSurfaceMisuse(
                f"the cost band for {self.estimate.instrument_id} is "
                f"UNRESOLVED: no measured uncertainty for "
                f"{list(self.width.unmeasured)}. An expanded uncertainty over a "
                f"zero width reads as certainty, which is what k exists to stop.")
        return self.point_bps + float(k) * float(self.width.bps)


    @property
    def bound_basis(self) -> str:
        """WHAT `bound_bps` is, in words. `G31 CP-COVERAGE-CONSUMERS`.

        Required because two band types reach `research/cost_abstain.py`
        through one duck-typed interface and **they meant different things by
        `worst_case_bps`**: this one returns `point + u_c`, a 1-sigma
        dispersion covering 57.7% of a rectangular range, while
        `cost_abstain.MeasuredBand` returns `point +` HALF THE OBSERVED RANGE,
        which its own basis string calls *"a crude scale estimate ... not a
        sigma claim"*. A caller deciding PASS/FAIL against `band.worst_case_bps`
        was therefore applying two different strictnesses and could not tell.
        """
        return (f"GUM JCGM 100:2008 SS6.2.1 expanded uncertainty, "
                f"k = sqrt(3) = {GUM_K_RECTANGULAR:.4f} over the quadrature "
                f"u_c; recovers a rectangular input's full half-width")

    @property
    def bound_bps(self) -> float:
        """The figure a gate may compare a threshold against. `G31`.

        **NOT `worst_case_bps`.** That returns `point + u_c` and covers 57.7%
        of a rectangular range (`G27`, simulated at 57.08%/57.43%), so a cell
        whose edge sat between `point + u_c` and `point + sqrt(3) u_c` was
        being PASSED on a 57% interval. This is the coverage bound, and every
        band that reaches a decision must offer one.
        """
        return self.coverage_bound_bps()

    @property
    def worst_case_floor_bps(self) -> float:
        """`point + the widths we DO have`. **A LOWER BOUND on the worst case.**

        THE ASYMMETRY THAT MAKES THIS SAFE, AND IT IS THE ONLY REASON IT EXISTS:
        a floor can justify a **REJECT** and can never justify an **ACCEPT**. If
        even the measured part of the width already puts cost above the edge,
        the answer is no and no further measurement can change it. If it does
        not, nothing follows — the unmeasured part could be any size.

        **Measured 2026-09-26: all twelve registered schedules are UNRESOLVED**,
        so without this a caller would have nothing but `point_bps` for every
        instrument the estate holds. It is named `floor` rather than `worst` so
        that a reader cannot mistake one for the other.
        """
        return self.point_bps + float(self.width.floor_bps)

    # ----------------------------------------------- `G25`: the tier's two sides
    @property
    def tier_exposure_bps(self) -> float:
        """How much dearer the tier could be than the point. **Folded into the
        worst case**, because a gate must never under-state cost.

        Provably 0.0 while the resolved rung is the venue's own `maxfee`, which is
        today's case for BTC-USD and XRP-USD — so no worst case moves today.
        """
        return 0.0 if self.tier is None else float(self.tier.exposure_bps)

    @property
    def tier_opportunity_bps(self) -> float:
        """How much cheaper the tier could be — the FALSE-NEGATIVE exposure.

        Reported, and deliberately NOT folded into `best_case_bps`: see the module
        docstring on why widening `contains()` by the ladder's span would gut R6's
        *NOT SURE* verdict. This is the number that was unbounded before `G25`.
        """
        return 0.0 if self.tier is None else float(self.tier.opportunity_bps)

    @property
    def tier_note(self) -> str:
        return "" if self.tier is None else str(self.tier.note)

    @property
    def best_case_bps(self) -> float:
        if not self.width.resolved:
            raise CostSurfaceMisuse("the band is UNRESOLVED; see worst_case_bps")
        return max(0.0, self.point_bps - float(self.width.bps))

    @property
    def resolved(self) -> bool:
        return self.width.resolved

    @property
    def unmeasured(self) -> Tuple[str, ...]:
        return self.width.unmeasured

    def contains(self, bps: float) -> bool:
        """Is a figure inside the band? **Refuses while unresolved.**

        This is the question R6's third verdict asks — *a strategy inside its
        own cost error band returns NOT SURE* — so it must not silently answer
        "no" on a zero-width band, which is what a naive reading would do.
        """
        return self.best_case_bps <= bps <= self.worst_case_bps

    def summary(self) -> str:
        if self.width.resolved:
            band = (f"{self.point_bps:.2f} +/- {self.width.bps:.2f} bps "
                    f"[{self.best_case_bps:.2f}, {self.worst_case_bps:.2f}]")
        else:
            band = (f"{self.point_bps:.2f} bps, width UNRESOLVED "
                    f"(unmeasured: {', '.join(self.width.unmeasured)}); "
                    f"worst case AT LEAST {self.worst_case_floor_bps:.2f}")
        lines = [f"{self.estimate.instrument_id}/{self.estimate.venue} "
                 f"@ USD {self.estimate.size_usd:,.0f} {self.estimate.side}: {band}",
                 f"    schedule {self.estimate.schedule_id}"
                 f"@{self.estimate.schedule_version}, basis: {self.width.basis}"]
        if self.rung_note:
            lines.append(f"    {self.rung_note}")
        if self.tier is not None:
            lines.append(
                f"    TIER ({self.tier.basis}): commission point "
                f"{self.tier.point_bps:.4f} bps, could be dearer by "
                f"{self.tier_exposure_bps:.4f} and cheaper by "
                f"{self.tier_opportunity_bps:.4f}; {self.tier.note}")
        for e in self.estimate.exclusions:
            lines.append(f"    EXCLUDED: {e[:110]}")
        return "\n".join(lines)


def _width_for(estimate: RegistryCostEstimate, unmeasured_declared) -> Width:
    """Combine the banded components' widths, or refuse to combine them.

    Quadrature, matching `RegistryCostEstimate.total_spread_bps` — the
    components are independent, so widths add in quadrature and not linearly.
    **If ANY banded component's width is undeclared the whole width is
    unresolved**, because a partial band understates the total and a partial
    band is how a zero gets in.
    """
    unmeasured = tuple(c for c in BANDED_COMPONENTS if c in set(unmeasured_declared))
    measured_sq = 0.0
    for name in BANDED_COMPONENTS:
        if name in unmeasured:
            continue
        part = estimate.components.get(name)
        if isinstance(part, Amount):
            measured_sq += part.spread_bps ** 2
    if unmeasured:
        return Width(None,
                     basis=("width not combinable: the schedule declares these "
                            "components' uncertainty unmeasured. The FLOOR is "
                            "the quadrature of the rest and bounds the width "
                            "from below only"),
                     unmeasured=unmeasured,
                     floor_bps=measured_sq ** 0.5)
    total_sq = 0.0
    for name in BANDED_COMPONENTS:
        part = estimate.components.get(name)
        if isinstance(part, Amount):
            total_sq += part.spread_bps ** 2
    return Width(total_sq ** 0.5,
                 floor_bps=total_sq ** 0.5,
                 basis=("quadrature over " + ", ".join(BANDED_COMPONENTS)
                        + "; each component's width is the schedule's own "
                          "measured error"))


def surface(*, instrument_id: str, venue_id: str, account_class: str, side: str,
            size_usd: float, as_of: date, known_by: Optional[date] = None,
            share_price_usd: Optional[float] = None,
            registry: Optional[CostRegistry] = None,
            fee_state_root: Optional[str] = None) -> CostBand:
    """THE one entry point. A band, never a point.

    Raises exactly what the registry raises — `CostScheduleAbsent` for an
    unregistered instrument, `CostRegistryMisuse` for a per-share schedule with
    no share price — because a surface that softened either would be a second
    cost source with weaker rules.
    """
    reg = registry if registry is not None else build_default_registry()
    est = reg.resolve(instrument_id=instrument_id, venue_id=venue_id,
                      account_class=account_class, side=side, size_usd=size_usd,
                      as_of_timestamp=as_of, known_by=known_by,
                      share_price_usd=share_price_usd)

    # `R-COST-CORRECTIONS` (2026-10-09): `row_for` also finds a CORRECTION row,
    # which `schedules` does not list; matching on `schedules` alone would read a
    # restated row's declared unmeasured set as empty, i.e. as measured.
    schedule = reg.row_for(est)
    declared = tuple(getattr(schedule, "unmeasured_uncertainty", ()) or ())
    width = _width_for(est, declared)

    widths: Dict[str, Optional[float]] = {}
    for name in BANDED_COMPONENTS:
        part = est.components.get(name)
        widths[name] = (None if name in set(declared)
                        else (part.spread_bps if isinstance(part, Amount) else None))

    rung, note = _rung_note(venue_id, instrument_id, est,
                            known_by=known_by or as_of, root=fee_state_root)

    # `G25`: the registry resolved the rung and rebased the commission leg before
    # this estimate existed, so `point_bps` is still EXACTLY `est.total_bps` and
    # I5 holds. This carries the resolution through for the report only.
    return CostBand(point_bps=est.total_bps, width=width, estimate=est,
                    component_widths=widths, fee_rung=rung, rung_note=note,
                    tier=getattr(est, "tier", None))


def _rung_note(venue_id: str, instrument_id: str, est: RegistryCostEstimate, *,
               known_by: date, root: Optional[str]):
    """What the account was MEASURED to be charged as of the same date.

    Reported, never applied — **and as of `G25` (2026-09-28) that sentence is true
    of THIS LINE only, not of the surface.** The words stay because they are still
    the right description of a raw measured rate: it is never substituted for a
    registered figure. What `G25` added is the TIER line beside this one, where the
    rate is resolved against a COMMITTED ladder and IS applied. A reader seeing
    only this line would draw the pre-`G25` conclusion, which is why the
    distinction is written here rather than left to the module docstring.
    """
    from . import account_fee_state as afs
    kwargs = {} if root is None else {"root": root}
    try:
        rung = afs.rung_as_of(venue_id, instrument_id, known_by=known_by, **kwargs)
    except afs.FeeRungAbsent as exc:
        return None, f"measured rung: none as of {known_by} ({str(exc)[:70]})"
    delta = est.commission.bps - rung.taker_bps
    verdict = "EQUAL" if abs(delta) < 1e-9 else f"DRIFT {delta:+.4f} bps"
    return rung, (f"measured rung {rung.taker_bps:.4f} bps taker "
                  f"(measured {rung.measured_on}) vs registered commission "
                  f"{est.commission.bps:.4f}: {verdict} — this raw rate is "
                  "reported, never applied; the TIER line below is the applied one")
