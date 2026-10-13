"""The T2 gate proves CONTAINMENT, not proximity — build order line 14
(item 12), built 2026-09-19 under the 2026-09-19 ruling (never blocked
on evidence: build, wire, prove with a planted pass; the ruling on the
gate is requested when real dispersion exists — addendum 295).

THE GAP, NAMED (R3). `promotion_judge.t2_promotion_gate` condition (c)
was `abs(paper_shortfall_mean_bps) <= cost_dial_bps` — a threshold test
on a POINT ESTIMATE — and `scripts/loop_tester.py` re-asks it every
hourly cycle, taking the first yes. Measured (addendum 294, arm 7 of
scripts/mc_anytime_valid_gate.py, 20,000 paths): a strategy whose TRUE
cost sits exactly ON the dial passes 0.9441 of the time where one honest
look passes it 0.3983. Every individual check is correct; the defect is
re-asking a point estimate. It does not bite today only because no
strategy has the fills to pass anything — which is exactly when to
build the gate, not after.

THE MECHANISM. Condition (c) becomes `abs(mean) + hw <= dial` with `hw`
the anytime-valid half-width — Robbins' normal-mixture boundary (Howard,
Ramdas, McAuliffe & Sekhon 2021, the sub-Gaussian mixture boundary) with
the running sample variance plugged in:
    hw_n = sqrt( s^2 * 2(n rho + 1) / (n^2 rho) * ln( sqrt(n rho + 1) / alpha ) )
rho = 1/30 tunes the boundary tightest at T-R3's own n >= 30 floor (a
stated choice, not a fitted one); alpha = 0.05. Both halves are required
and the harness says why: containment with the FIXED-n width still leaks
0.2198 (an early lucky variance shrinks a fixed-n width fast enough);
with the uniform width it leaks 0.0130; and a strategy whose true cost is
30% of the dial still passes 1.0000 of the time, at 2.41x the fills.
Condition (d)'s 25%-of-dial line and its 95% confidence are UNTOUCHED —
this changes what is asked of the MEAN, not how precise the ruler is.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
===============================================
- BOTH WIDTHS ARE ON THE RECORD, and the point test beside them: a
  reader sees whether a verdict turned on the ruler, and by how much.
- DISPERSION ZERO IS NAMED, NOT HIDDEN. Paper charges its declared cost
  by construction, so today every paper shortfall is the same number and
  s^2 = 0: containment collapses to the point test and the record SAYS
  so ("dispersion zero: containment reads the point"). That is the
  honest first state; the mechanism starts grading the day real
  dispersion arrives, and the ruling is asked for then.
- THE PROVISIONAL LABEL RIDES ON EVERY RESULT — the gate's own result
  says it is provisional under the ruling, so a pass today cannot be read
  as a pass under a ruled gate.
- ONE IMPLEMENTATION. `uniform_half_width` is the harness's `uniform_hw`
  ported verbatim; tests pin the two numerically identical so the gate
  is graded by exactly the arithmetic the break-test measured.

DETERMINISM: pure arithmetic; no clock, no randomness.

Dated note, 2026-10-13 (F68 / CL-208, R-F68-1): ONE UNIT EACH SIDE
=================================================================
`contain` is unit-agnostic arithmetic: the sample and the dial must already
be in the same unit, and nothing here can tell. The T2 gate gave it PER-FILL
(one-way) shortfalls and a ROUND-TRIP dial, so a cost up to twice the model
read CONTAINED (`scripts/mc_f68_forward_cost_basis.py` leg M: 10.35% of
worlds whose true per-fill cost is 2x the model, at the dispersions decision
3's own break-test covered). `contain_cost` is the unit-declared entry point
and the only one the gate calls: it takes the per-fill sample and the
round-trip dial BY NAME, halves the dial (the mean of the BUY and SELL legs;
a strategy's fills alternate entry and exit, so the mean over its fills
weights each leg equally to within one open fill — the per-leg asymmetry,
SEC/FINRA on sells, is under 0.1 bps on the registry's US rows), and
contains within an EXPLICIT margin:

    CONTAINED  iff  n >= floor  and  |mean_fill| + hw  <=  (1 + COST_MARGIN) x d_fill

A zero margin cannot be used: a correctly modelled cost sits ON a
zero-margin boundary and is never contained (EMA/CPMP 2005 §V.5.1; leg M,
P = 0.01). The margin is R-F68-1, self-resolved and PROVISIONAL —
research/R-F68-forward-cost-basis.md carries the rule, its departure and the
literature's objection to how it was chosen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

#: Two-sided 95% — T-R3's own confidence, unchanged.
ALPHA = 0.05
Z_95 = 1.959963984540054
#: T-R3's own fill floor.
FLOOR_N = 30
#: The mixture boundary is tuned tightest at this n — the floor. A
#: stated choice (addendum 294), not fitted.
RHO_TUNE_N = 30

PROVISIONAL = ("item 12 (build order line 14) built and wired 2026-09-19 "
               "under the never-blocked ruling; the ruling that makes "
               "containment THE gate is requested when real paper dispersion "
               "exists (addendum 295) — until then this result is provisional")


#: R-F68-1 (self-resolved 2026-10-13, PROVISIONAL until Hussain's word): the
#: realised all-in per-fill cost may exceed the registry's all-in per-fill
#: model at the deployed size by at most this fraction and read contained.
#: BASIS: chosen by a rule pre-registered before the simulation ran
#: (research/R-F68-forward-cost-basis.md §0): the smallest of {0.25, 0.5,
#: 0.75, 1.0} containing a correctly modelled cost >= 95% and a 2x cost <= 5%
#: within 480 fills, over the planted worlds AND decision 3's own scenarios
#: (scripts/mc_f68_forward_cost_basis.py legs M and R, grade E/D). 1.0 is the
#: margin the unit slip had applied silently, and it fails the 2x test.
COST_MARGIN = 0.5

R_F68_1 = ("R-F68-1 (2026-10-13, self-resolved, PROVISIONAL): per-fill cost "
           "contained within (1 + %.2f) x the per-fill all-in model; "
           "research/R-F68-forward-cost-basis.md" % COST_MARGIN)


class ContainmentMisuse(Exception):
    """Asked in a way the arithmetic cannot answer honestly."""


def fixed_half_width(var: float, n: int) -> float:
    """The former ruler: 1.96 * sqrt(s^2 / n). Kept for the record beside
    the uniform width, never for the verdict."""
    return Z_95 * math.sqrt(var / n) if n > 0 else float("inf")


def uniform_half_width(var: float, n: int, *, rho: Optional[float] = None,
                       alpha: float = ALPHA) -> float:
    """Robbins normal-mixture boundary — valid at ALL n simultaneously.
    Ported verbatim from scripts/mc_anytime_valid_gate.uniform_hw."""
    if n <= 0 or var < 0:
        return float("inf")
    if rho is None:
        rho = 1.0 / RHO_TUNE_N
    inner = (2.0 * (n * rho + 1.0)) / (n * n * rho)
    return math.sqrt(var * inner * math.log(math.sqrt(n * rho + 1.0) / alpha))


@dataclass(frozen=True)
class Containment:
    n: int
    mean_bps: Optional[float]
    var_bps2: Optional[float]
    hw_uniform_bps: Optional[float]
    hw_fixed_bps: Optional[float]
    dial_bps: float
    #: THE verdict: abs(mean) + hw_uniform <= dial, at n >= floor.
    contained: bool
    #: Reported beside, never the verdict.
    contained_fixed: Optional[bool]
    point_inside: Optional[bool]
    reason: str
    provisional: str = PROVISIONAL
    #: F68: the units and margin when asked through `contain_cost`; None for a
    #: bare `contain` call, whose record is unchanged.
    units: Optional[dict] = None

    def as_record(self) -> dict:
        rec = self._base_record()
        if self.units is not None:
            rec["units"] = dict(self.units)
        return rec

    def _base_record(self) -> dict:
        return {"n": self.n, "mean_bps": self.mean_bps, "var_bps2": self.var_bps2,
                "hw_uniform_bps": self.hw_uniform_bps, "hw_fixed_bps": self.hw_fixed_bps,
                "dial_bps": self.dial_bps, "contained": self.contained,
                "contained_fixed_reported": self.contained_fixed,
                "point_inside_reported": self.point_inside,
                "reason": self.reason, "provisional": self.provisional,
                "basis": ("Robbins normal-mixture boundary, rho = 1/%d, alpha = %.2f "
                          "(Howard et al. 2021; addendum 294 arm 7)" % (RHO_TUNE_N, ALPHA))}


def contain(shortfalls_bps: Sequence[float], *, cost_dial_bps: float,
            floor_n: int = FLOOR_N) -> Containment:
    """Is the strategy's mean shortfall PROVEN inside the dial: the whole
    anytime-valid interval within it, at n >= the floor. Below the floor
    nothing is proven; a zero dispersion is named."""
    if cost_dial_bps is None or cost_dial_bps <= 0:
        raise ContainmentMisuse("a non-positive cost dial cannot contain anything")
    xs = [float(x) for x in shortfalls_bps]
    n = len(xs)
    if n == 0:
        return Containment(0, None, None, None, None, float(cost_dial_bps), False,
                           None, None, "no fills: nothing to contain")
    m = sum(xs) / n
    var = (sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    hw_u = uniform_half_width(var, n)
    hw_f = fixed_half_width(var, n)
    point = abs(m) <= cost_dial_bps
    c_u = (abs(m) + hw_u) <= cost_dial_bps
    c_f = (abs(m) + hw_f) <= cost_dial_bps
    if n < floor_n:
        return Containment(n, m, var, hw_u, hw_f, float(cost_dial_bps), False, c_f, point,
                           f"n={n} below the {floor_n} floor (T-R3): nothing is proven "
                           f"inside the dial yet (point {'inside' if point else 'outside'})")
    if var == 0.0:
        reason = (f"dispersion zero: containment reads the point ({m:.2f} bps vs dial "
                  f"{cost_dial_bps:.2f}) — paper charges its declared cost by "
                  "construction; the ruler has nothing to measure until real fills")
    else:
        reason = (f"|mean| {abs(m):.2f} + hw {hw_u:.2f} = {abs(m) + hw_u:.2f} bps vs "
                  f"dial {cost_dial_bps:.2f} at n={n} "
                  f"({'contained' if c_u else 'NOT contained'}; fixed-n ruler would say "
                  f"{'contained' if c_f else 'not contained'})")
    return Containment(n, m, var, hw_u, hw_f, float(cost_dial_bps), c_u, c_f, point, reason)


def contain_cost(per_fill_shortfalls_bps: Sequence[float], *,
                 round_trip_dial_bps: float,
                 margin: float = COST_MARGIN,
                 floor_n: int = FLOOR_N) -> Containment:
    """Condition (c) in one unit: per-fill (one-way) shortfalls against the
    per-fill model, the round-trip dial / 2, within the explicit margin
    (R-F68-1). Refuses a zero or negative margin rather than read a
    correctly modelled cost as uncontainable."""
    if round_trip_dial_bps is None or round_trip_dial_bps <= 0:
        raise ContainmentMisuse("a non-positive cost dial cannot contain anything")
    if margin is None or margin <= 0:
        raise ContainmentMisuse(
            "a zero margin puts a correctly modelled cost ON the boundary, where "
            "it is never contained (EMA/CPMP 2005 §V.5.1) — name a margin")
    d_fill = float(round_trip_dial_bps) / 2.0
    limit = (1.0 + float(margin)) * d_fill
    c = contain(per_fill_shortfalls_bps, cost_dial_bps=limit, floor_n=floor_n)
    units = {
        "sample": "per fill (one-way): explicit + implicit shortfall, bps",
        "round_trip_dial_bps": float(round_trip_dial_bps),
        "per_fill_dial_bps": d_fill,
        "margin": float(margin),
        "contain_limit_bps": limit,
        "ruling": R_F68_1 if margin == COST_MARGIN else
                  f"margin {margin} supplied by the caller (not R-F68-1)",
        # precision is a FEASIBILITY check on the design, never a reason to
        # widen the margin (EMA/CPMP 2005 §II.2; Lakens 2017): (d)'s ruled
        # limit, 25% of the round-trip dial, is this many per-fill dials
        "precision_limit_in_per_fill_dials": 0.5,
        "basis": ("CL-208: the sample and the dial in one unit; the margin "
                  "explicit, never a unit slip"),
    }
    reason = (f"per fill vs (1 + {margin:g}) x per-fill model "
              f"{d_fill:.2f} = {limit:.2f} bps: {c.reason}")
    return Containment(c.n, c.mean_bps, c.var_bps2, c.hw_uniform_bps, c.hw_fixed_bps,
                       float(round_trip_dial_bps), c.contained, c.contained_fixed,
                       c.point_inside, reason, c.provisional, units)
