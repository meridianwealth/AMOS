"""Per-strategy recommended budget range — floor from costs, ceiling
from capacity, recommendation from ruled sizing. Operator request
2026-09-03 (addendum 185).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The estate can say a strategy
is live-ready (the T2 gate) but not WHAT MONEY it deserves: the ruled
sizing machinery (quarter-Kelly, drawdown melt, ES budget —
dynamic_envelope, all in force) yields a FRACTION, while the venue's
flat fees set a floor and the market's depth sets a ceiling that no
fraction sees. What the system does in its absence: the operator picks
a notional by feel — the one number in the ladder with no basis.

THE RANGE, BOUND BY BOUND (every constant R1-tagged)
=====================================================
* **Floor — where costs stop eating the edge.** A flat per-side fee is
  a RATE that explodes as notional shrinks (the ISUS lesson, ledger
  §32: GBP3/side at GBP77 notional = 390bps against a 5.51bps model).
  Floor = the notional where the flat fee equals the declared bps cost
  (effective cost <= 2x model; the 1x tolerance is a priori, grade E),
  never below the venue minimum. IBKR's GBP3/side flat -> floor
  ~GBP5,400 for equities; percentage-fee venues (Kraken) floor at the
  venue minimum.
* **Ceiling — capacity.** 1% participation of median daily dollar
  volume (the SAME a-priori convention the fabric's P-R27 term uses —
  one number, two consumers), and never above the operator's capital.
* **Recommendation — the ruled fraction, reused not rebuilt.**
  quarter-Kelly from FORWARD evidence only x the Grossman-Zhou
  drawdown multiplier (both `dynamic_envelope`'s, no fourth copy),
  applied to the operator's capital and clipped into [floor, ceiling].
  Below the forward floor the recommendation is UNMEASURED and says so
  — the range then reads "pilot only", never a guessed size.
* **NOT VIABLE is a real verdict:** when the floor exceeds the ceiling
  (thin market, fat flat fees, small capital), the honest answer is
  that no budget trades this strategy well at this venue — reported,
  never clamped away.

DETERMINISM: pure function of supplied evidence; no clock, no fetch.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from adaptive_apex.testing.dynamic_envelope import (
    drawdown_multiplier,
    kelly_fraction,
)

#: Flat per-side fee by venue, GBP — R1: ibkr GBP3/side is §32's
#: documented interim (one real fill, flat commission dominating);
#: kraken's schedule is percentage-only (registry v2), flat 0.
FLAT_FEE_PER_SIDE_GBP = {"ibkr": 3.0, "kraken": 0.0}

#: Venue minimum order, GBP — a priori stand-ins, grade E: the pilot
#: envelope's GBP25 doubles as the smallest order either venue accepts
#: at current prices; re-ruled when venue minima are measured.
VENUE_MINIMUM_GBP = {"ibkr": 25.0, "kraken": 25.0}

#: Capacity participation of median daily dollar volume — the SAME 1%
#: a-priori the fabric's P-R27 capacity term uses. One number, two
#: consumers, no drift.
CAPACITY_PARTICIPATION = 0.01


class BudgetMisuse(Exception):
    pass


@dataclass(frozen=True)
class BudgetEstimate:
    strategy_id: str
    viable: bool
    floor_gbp: float
    ceiling_gbp: float
    recommended_gbp: Optional[Tuple[float, float]]
    sizing_fraction: Optional[float]
    basis: str


def cost_floor_gbp(*, venue: str, declared_side_cost_bps: float) -> float:
    """The notional where the flat fee equals the declared bps cost —
    below it the effective rate more than doubles the model."""
    flat = FLAT_FEE_PER_SIDE_GBP.get(venue)
    minimum = VENUE_MINIMUM_GBP.get(venue)
    if flat is None or minimum is None:
        raise BudgetMisuse(f"venue {venue!r}: no fee/minimum record — a "
                           "floor from a guessed fee is a guessed floor")
    if declared_side_cost_bps <= 0:
        raise BudgetMisuse("a non-positive declared cost cannot set a floor")
    if flat == 0.0:
        return minimum
    return max(minimum, flat / (declared_side_cost_bps / 1e4))


def estimate_budget(*, strategy_id: str, venue: str,
                    declared_side_cost_bps: float,
                    median_dollar_volume: Optional[float],
                    capital_gbp: float,
                    forward_returns: Sequence[float],
                    current_drawdown: float,
                    ruled_dd_limit: float) -> BudgetEstimate:
    if capital_gbp <= 0:
        raise BudgetMisuse("no capital, no budget question")
    floor = cost_floor_gbp(venue=venue,
                           declared_side_cost_bps=declared_side_cost_bps)
    caps = [capital_gbp]
    gaps = []
    if median_dollar_volume and median_dollar_volume > 0:
        caps.append(CAPACITY_PARTICIPATION * median_dollar_volume)
    else:
        gaps.append("capacity unmeasured (no dollar volume) — ceiling "
                    "falls back to capital alone")
    ceiling = min(caps)

    if floor > ceiling:
        return BudgetEstimate(
            strategy_id=strategy_id, viable=False,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=None,
            basis=(f"NOT VIABLE: cost floor GBP{floor:,.0f} (flat fee vs "
                   f"{declared_side_cost_bps}bps model at {venue}) exceeds "
                   f"the ceiling GBP{ceiling:,.0f} "
                   f"(min of capital and {CAPACITY_PARTICIPATION:.0%} ADV)"
                   + ("; " + "; ".join(gaps) if gaps else "")))

    kelly = kelly_fraction(list(forward_returns))
    if kelly is None:
        return BudgetEstimate(
            strategy_id=strategy_id, viable=True,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=None,
            basis=(f"range [GBP{floor:,.0f}, GBP{ceiling:,.0f}] is "
                   "viable but the SIZE inside it is UNMEASURED: forward "
                   "evidence below dynamic_envelope's floor — pilot only "
                   "until fills accumulate (quarter-Kelly needs forward "
                   "observations, Samuelson's point made operational)"
                   + ("; " + "; ".join(gaps) if gaps else "")))

    fraction = kelly * drawdown_multiplier(
        current_drawdown=current_drawdown, ruled_limit=ruled_dd_limit)
    point = fraction * capital_gbp
    lo = max(floor, 0.5 * point)
    hi = min(ceiling, max(1.5 * point, floor))
    if lo > hi:
        lo = hi
    return BudgetEstimate(
        strategy_id=strategy_id, viable=True,
        floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
        recommended_gbp=(round(lo, 2), round(hi, 2)),
        sizing_fraction=round(fraction, 4),
        basis=(f"quarter-Kelly x Grossman-Zhou = {fraction:.3f} of "
               f"GBP{capital_gbp:,.0f} -> GBP{point:,.0f} point estimate; "
               f"range = +-50% (a priori, grade E) clipped to "
               f"[cost floor GBP{floor:,.0f}, "
               f"min(capital, {CAPACITY_PARTICIPATION:.0%} ADV) "
               f"GBP{ceiling:,.0f}]; the book-level ES budget still "
               "clamps at allocation (dynamic_envelope layer 1)"
               + ("; " + "; ".join(gaps) if gaps else "")))
