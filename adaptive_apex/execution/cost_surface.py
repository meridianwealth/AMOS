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
"""
from __future__ import annotations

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
        """`point + width`, or a RAISE while the width is unresolved.

        **The pin's substance.** A gate comparing cost to a threshold must
        either have a measured width or say out loud that it is proceeding
        without one (`point_bps`, with the unresolved list in hand).
        """
        if not self.width.resolved:
            raise CostSurfaceMisuse(
                f"the cost band for {self.estimate.instrument_id} is UNRESOLVED: "
                f"no measured uncertainty for {list(self.width.unmeasured)}. "
                "A worst case computed from a zero width would read as "
                "certainty. Either measure those components, or gate on "
                "`point_bps` and record that the band was unknown.")
        return self.point_bps + float(self.width.bps)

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

    schedule = next((s for s in reg.schedules
                     if s.schedule_id == est.schedule_id
                     and s.version == est.schedule_version), None)
    declared = tuple(getattr(schedule, "unmeasured_uncertainty", ()) or ())
    width = _width_for(est, declared)

    widths: Dict[str, Optional[float]] = {}
    for name in BANDED_COMPONENTS:
        part = est.components.get(name)
        widths[name] = (None if name in set(declared)
                        else (part.spread_bps if isinstance(part, Amount) else None))

    rung, note = _rung_note(venue_id, instrument_id, est,
                            known_by=known_by or as_of, root=fee_state_root)
    return CostBand(point_bps=est.total_bps, width=width, estimate=est,
                    component_widths=widths, fee_rung=rung, rung_note=note)


def _rung_note(venue_id: str, instrument_id: str, est: RegistryCostEstimate, *,
               known_by: date, root: Optional[str]):
    """What the account was MEASURED to be charged as of the same date.

    Reported, never applied. CLAUDE.md: *"The registry changes only by a dated
    commit, never by the loop."* A disagreement is a finding for the COST DRIFT
    line, not a figure to substitute here.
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
                  f"{est.commission.bps:.4f}: {verdict} — reported, never applied")
