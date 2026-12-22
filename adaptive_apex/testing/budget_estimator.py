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

Dated note, 2026-09-19 (build order line 13, item 11): the recommendation
is now the EVIDENCE-SHRUNK quarter-Kelly (`testing/evidence_sizing.py`:
0.25 x t^2/(1+t^2) x Kelly on the INFORMATIVE forward observations,
Baker & McHale 2013) x Grossman-Zhou, and every estimate — viable or
not, sized or not — carries its `evidence` record and the 2x-Kelly
`bound` statement, so the T2 status row shows evidence ACCUMULATING
before a size exists. PROVISIONAL until the ruling on the growth trade
the MC gate measured (addendum 322).
*(Dated note, 2026-11-13, F122 / CL-466, session A8: the ruling is given,
R-CL466-1 in ledger addendum 1008 — the trade is item 11's intent and the
30 floor stands. The label is off; every sized basis cites
`evidence_sizing.RULED_BASIS` instead.)*

Dated note, 2026-10-13 (F68 / CL-209): THE FLOOR FROM THE REGISTRY
==================================================================
`cost_floor_gbp` priced the floor from `FLAT_FEE_PER_SIDE_GBP` and
`VENUE_MINIMUM_GBP` — two undated constants beside the cost registry, R-002's
shape — and the T2 station wrote it into every status row. One flat fee per
venue cannot express the registry's schedules: US equities are priced PER
SHARE (USD 0.35 minimum a ORDER, so the minimum stops binding at 100 shares,
a notional that moves with the share price), the fx crosses carry a USD 2
minimum, ISUS a GBP 1 minimum. On 2026-10-13 it floored AMD at GBP 33,626 and
read NOT VIABLE from GBP 1 over a 0.297 bps rate. `registry_cost_floor_gbp`
is the same rule — the notional where the flat fee stops exceeding the rate,
i.e. effective cost <= 2x the rate model (the a-priori 1x tolerance, grade E,
unchanged) — with BOTH sides read from `testing/cost_dial.resolve_cost_dial`
at each size, round trip, as of the cycle day. The fixed-cost literature
says why the fee function and not a constant: "a fixed cost corresponds to a
larger proportional cost if rebalancing trades are small" (Altarovici,
Muhle-Karbe & Soner 2015). `estimate_budget` takes the result as `floor`;
`cost_floor_gbp` stays for its legacy callers and is read by no live path.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from adaptive_apex.testing.dynamic_envelope import drawdown_multiplier
from adaptive_apex.testing.evidence_sizing import (
    NON_POSITIVE, RULED_BASIS, SIZED, evidence_sizing)

#: Flat per-side fee by venue, GBP — R1: ibkr GBP3/side is §32's
#: documented interim (one real fill, flat commission dominating);
#: kraken's schedule is percentage-only (registry v2), flat 0.
#: 2026-09-21: the IBKR account moved to the TIERED plan (Hussain, in
#: session) — the flat leg is now the published GBP 1.00 per-order minimum
#: (cost_registry.ISUS_TIERED_MIN_USD, effective 2026-09-22), not the fixed
#: plan's GBP 3.00. This constant is UNDATED (the same date-blindness as
#: config/system.yaml's round_trip scalar, stated): it matches the current
#: plan only; a budget for a pre-switch date would be re-derived by hand.
FLAT_FEE_PER_SIDE_GBP = {"ibkr": 1.0, "kraken": 0.0}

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
    evidence: Optional[dict] = None      # evidence_sizing record (item 11)
    bound: str = ""                      # the 2x-Kelly bound, in words
    #: F101 / CL-1183 (R-CL1183-1, PROVISIONAL): the point after every cap (ES budget, framework bound),
    #: GBP, as a NUMBER beside the words; None where nothing was sized.
    point_gbp: Optional[float] = None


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


#: Grid for the registry floor search: multiplicative step, then refined by
#: bisection to GBP 1. A priori: the answer is a notional to the pound.
_FLOOR_STEP = 1.25
_FLOOR_TOP_GBP = 10_000_000.0


def registry_cost_floor_gbp(*, instrument: str, on, venue: str,
                            gbp_usd: float,
                            share_price_usd: Optional[float] = None,
                            registry=None) -> dict:
    """The smallest notional (GBP) at which the registry's flat round trip at
    that size is no more than its rate round trip, never below the venue
    minimum. Returns {"floor_gbp", "basis"} or {"floor_gbp": None, "why"} —
    never a constant in the registry's place."""
    from adaptive_apex.execution.cost_registry import build_default_registry
    from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial
    reg = registry or build_default_registry()
    minimum = VENUE_MINIMUM_GBP.get(venue)
    if minimum is None:
        return {"floor_gbp": None, "why": f"venue {venue!r}: no minimum order on record"}

    def flat_over_rate(gbp: float):
        d = resolve_cost_dial(instrument=instrument, on=on,
                              notional_usd=gbp * gbp_usd, registry=reg,
                              share_price_usd=share_price_usd)
        if not isinstance(d, CostDial):
            return None, d.reason
        return d.at_notional["flat_round_trip_bps"] - d.dial_bps, d

    grid = [minimum]
    while grid[-1] < _FLOOR_TOP_GBP:
        grid.append(grid[-1] * _FLOOR_STEP)
    vals = []
    for g in grid:
        v, d = flat_over_rate(g)
        if v is None:
            return {"floor_gbp": None, "why": f"cost dial ABSENT: {str(d)[:160]}"}
        vals.append((g, v, d))
    # the first grid point from which flat <= rate holds at every larger one
    first = None
    for i in range(len(vals)):
        if all(v <= 1e-9 for _, v, _ in vals[i:]):
            first = i
            break
    if first is None:
        return {"floor_gbp": None,
                "why": f"flat fee exceeds the rate at every size to GBP {_FLOOR_TOP_GBP:,.0f}"}
    if first == 0:
        floor = minimum
    else:
        # integer bisection: `hi` always passes and `lo` always fails, so the
        # floor is tight to the pound (a float tolerance then a ceiling left it
        # up to GBP 1 high — found by the F68 gate's leg B, 2026-10-13)
        lo, hi = int(math.floor(vals[first - 1][0])), int(math.ceil(vals[first][0]))
        if flat_over_rate(float(lo))[0] <= 1e-9:      # the grid point rounded down
            lo = lo - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if flat_over_rate(float(mid))[0] <= 1e-9:
                hi = mid
            else:
                lo = mid
        floor = float(hi)
    d = flat_over_rate(floor)[1]
    return {"floor_gbp": floor,
            "basis": (f"registry {d.schedule_id}@{d.schedule_version} as of "
                      f"{d.as_of}: at GBP {floor:,.0f} the flat round trip "
                      f"{d.at_notional['flat_round_trip_bps']:.2f} bps <= the rate "
                      f"round trip {d.dial_bps:.2f} bps (effective <= 2x model, "
                      f"a priori); venue minimum GBP {minimum:,.0f} "
                      "(VENUE_MINIMUM_GBP, grade E, an order-size bound, not a cost)")}


def estimate_budget(*, strategy_id: str, venue: str,
                    declared_side_cost_bps: float,
                    median_dollar_volume: Optional[float],
                    capital_gbp: float,
                    forward_returns: Sequence[float],
                    current_drawdown: float,
                    ruled_dd_limit: float,
                    exposure_now: Optional[str] = None,
                    kelly_cap: Optional[float] = None,
                    framework_notional_gbp: Optional[float] = None,
                    book_multiplier: Optional[float] = None,
                    floor: Optional[dict] = None,
                    fixed_fees: Optional[Sequence[float]] = None,
                    fees_in_path: bool = False,
                    book_es_fraction: Optional[float] = None,
                    book_es_basis: Optional[str] = None,
                    benchmark_returns: Optional[Sequence[float]] = None,
                    timing_route: bool = False
                    ) -> BudgetEstimate:
    # F284 / CL-1135 (R-CL1135-1, RULED addendum 1834): `benchmark_returns` (the strategy's own instrument held,
    # one return per forward step) and `timing_route` go to `evidence_sizing` unchanged; a timing route with no
    # timing edge, or no benchmark, is NO_TIMING_EDGE and sized ZERO below, beside NON_POSITIVE.
    # `book_es_fraction` (F101 / CL-1183, R-CL1183-1 PROVISIONAL, research/R-CL1183-book-es-budget.md):
    # dynamic_envelope's layer-1 book ES budget, `es_budget_fraction` of the book the caller measured,
    # with `book_es_basis` saying which book and how long. It CAPS the point. 0.0 (a book below its floors,
    # a refusing machine, or a non-positive book: addendum 153's hard zeros) recommends NO range and says so.
    # None means no budget was supplied, and the record says that no tail clamp applies; it never claims one.
    # `fixed_fees` (F101 / CL-346, RULED addendum 837): the deployed size's
    # per-fill fixed fee per return step, netted by `evidence_sizing` before
    # sizing; None keeps the record exactly as it was. `fees_in_path`
    # (F101 / CL-1039): the returns already carry that fee, replayed into
    # each fill's charge; it is recorded and not subtracted again.
    # `exposure_now` (L12, 2026-10-07, CL-63): passed to `evidence_sizing`
    # so the evidence block says whether evidence is accruing at all.
    if capital_gbp <= 0:
        raise BudgetMisuse("no capital, no budget question")
    # F68 / CL-209: a caller holding the registry's floor passes it; the
    # flat-fee table is the legacy route for callers that do not.
    if floor is not None:
        if floor.get("floor_gbp") is None:
            raise BudgetMisuse(f"registry floor UNMEASURED: {floor.get('why')}")
        floor_basis = floor["basis"]
        floor = float(floor["floor_gbp"])
    else:
        floor = cost_floor_gbp(venue=venue,
                               declared_side_cost_bps=declared_side_cost_bps)
        floor_basis = (f"flat fee vs {declared_side_cost_bps}bps model at "
                       f"{venue} (FLAT_FEE_PER_SIDE_GBP, undated)")
    caps = [capital_gbp]
    gaps = []
    if median_dollar_volume and median_dollar_volume > 0:
        caps.append(CAPACITY_PARTICIPATION * median_dollar_volume)
    else:
        gaps.append("capacity unmeasured (no dollar volume) — ceiling "
                    "falls back to capital alone")
    ceiling = min(caps)
    # Item 11: the evidence is computed FIRST and rides on every branch,
    # so a NOT VIABLE or below-floor row still shows what has been
    # measured — evidence accumulates on the record before a size exists.
    es = evidence_sizing(list(forward_returns), exposure_now=exposure_now,
                         fixed_fees=fixed_fees, fees_in_path=fees_in_path,
                         benchmark_returns=benchmark_returns, timing_route=timing_route)
    ev, bound = es.as_record(), es.bound_statement

    if floor > ceiling:
        return BudgetEstimate(
            strategy_id=strategy_id, viable=False,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=None,
            basis=(f"NOT VIABLE: cost floor GBP{floor:,.0f} ({floor_basis}) exceeds "
                   f"the ceiling GBP{ceiling:,.0f} "
                   f"(min of capital and {CAPACITY_PARTICIPATION:.0%} ADV)"
                   + ("; " + "; ".join(gaps) if gaps else "")),
            evidence=ev, bound=bound)

    if es.status == NON_POSITIVE:
        return BudgetEstimate(
            strategy_id=strategy_id, viable=True,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=0.0,
            basis=(f"range [GBP{floor:,.0f}, GBP{ceiling:,.0f}] is "
                   f"viable but the evidence is AGAINST: {es.basis}"
                   + ("; " + "; ".join(gaps) if gaps else "")),
            evidence=ev, bound=bound)

    from adaptive_apex.testing.evidence_sizing import NO_TIMING_EDGE
    if es.status == NO_TIMING_EDGE:
        return BudgetEstimate(
            strategy_id=strategy_id, viable=True,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=0.0,
            basis=(f"range [GBP{floor:,.0f}, GBP{ceiling:,.0f}] is "
                   f"viable but there is NO TIMING EDGE over holding the instrument: {es.basis}"
                   + ("; " + "; ".join(gaps) if gaps else "")),
            evidence=ev, bound=bound)

    if es.status != SIZED:
        return BudgetEstimate(
            strategy_id=strategy_id, viable=True,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=None,
            basis=(f"range [GBP{floor:,.0f}, GBP{ceiling:,.0f}] is "
                   "viable but the SIZE inside it is UNMEASURED: forward "
                   f"evidence below the ruled floor ({es.n_informative} "
                   f"informative of {es.n} steps) — pilot only until fills "
                   "accumulate (quarter-Kelly needs forward observations, "
                   f"Samuelson's point made operational); {es.basis}"
                   + ("; " + "; ".join(gaps) if gaps else "")),
            evidence=ev, bound=bound)

    fraction = es.sized_fraction * drawdown_multiplier(
        current_drawdown=current_drawdown, ruled_limit=ruled_dd_limit)
    # F02 (2026-10-12, CL-65 decision 1, addendum 665): the framework's
    # Kelly is min(1/4, c(L)) — "which can only reduce size against addendum
    # 151's quarter". `evidence_sizing` is linear in its ruled quarter, so
    # the cap applies as the ratio. The framework's own deployed size, times
    # the BOOK ladder's multiplier, is an upper bound on the point: the two
    # sizing routes are combined by MIN, the conservative direction
    # (R-F02-5, self-resolved). None leaves each step as it was.
    framework = []
    if kelly_cap is not None:
        from adaptive_apex.testing.dynamic_envelope import KELLY_FRACTION
        fraction *= min(1.0, float(kelly_cap) / KELLY_FRACTION)
        framework.append(f"Kelly capped at min(1/4, c(L)) = {kelly_cap:.3f}")
    point = fraction * capital_gbp
    if framework_notional_gbp is not None:
        bound_gbp = float(framework_notional_gbp) * (
            1.0 if book_multiplier is None else float(book_multiplier))
        if bound_gbp < point:
            point = bound_gbp
            fraction = point / capital_gbp
        framework.append(
            f"framework deployed size GBP{float(framework_notional_gbp):,.0f}"
            + ("" if book_multiplier is None else
               f" x book ladder {float(book_multiplier):.3f}")
            + " bounds the point")
    if framework:
        gaps.append("capital framework (addendum 665): " + "; ".join(framework))
    # F101 / CL-1183 (R-CL1183-1, PROVISIONAL): the book-level ES budget caps the point, in the MIN direction
    # with the framework's bound; it is never claimed without being applied.
    if book_es_fraction is None:
        es_words = ("NO book-level ES budget was supplied: no tail clamp applies to this range "
                    "(dynamic_envelope layer 1 not computed by this caller; CL-1183)")
    elif float(book_es_fraction) <= 0.0:
        return BudgetEstimate(
            strategy_id=strategy_id, viable=True,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=None,
            basis=(f"the book-level ES budget is 0.0, UNMEASURED or non-positive "
                   f"({book_es_basis or 'no basis given'}): addendum 153's hard zero, so no range is "
                   f"recommended above the pilot; the evidence alone would size GBP{point:,.0f} "
                   f"(CL-1183); {es.basis}" + ("; " + "; ".join(gaps) if gaps else "")),
            evidence=ev, bound=bound, point_gbp=round(point, 2))
    else:
        es_cap = float(book_es_fraction) * capital_gbp
        es_words = (f"book-level ES budget {float(book_es_fraction):.4f} of capital = GBP{es_cap:,.0f} "
                    f"({book_es_basis or 'no basis given'})")
        if es_cap < point:
            point = es_cap
            fraction = point / capital_gbp
            es_words += " caps the point"
        else:
            es_words += " does not bind"
    hi_bound = 1.5 * point
    if framework_notional_gbp is not None:
        # the range's top never exceeds the framework's own deployed size (CL-1183: hi was 1.5x that bound)
        hi_bound = min(hi_bound, float(framework_notional_gbp) * (
            1.0 if book_multiplier is None else float(book_multiplier)))
    lo = max(floor, 0.5 * point)
    hi = min(ceiling, hi_bound)
    if floor > hi:
        # R-CL1183-1 (the depth report's item 20): a floor above the bounded point's range is not a size to
        # recommend; the numbers stay beside the verdict
        return BudgetEstimate(
            strategy_id=strategy_id, viable=True,
            floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
            recommended_gbp=None, sizing_fraction=round(fraction, 4),
            basis=(f"NOT FUNDABLE AT FRAMEWORK SIZE: the cost floor GBP{floor:,.0f} is "
                   f"{floor / max(hi, 1e-9):.1f}x the top of the bounded range GBP{hi:,.0f} "
                   f"(point GBP{point:,.0f}); no range is recommended at the floor (CL-1183); {es_words}; "
                   f"{bound}; {RULED_BASIS}" + ("; " + "; ".join(gaps) if gaps else "")),
            evidence=ev, bound=bound, point_gbp=round(point, 2))
    if lo > hi:
        lo = hi
    return BudgetEstimate(
        strategy_id=strategy_id, viable=True,
        floor_gbp=round(floor, 2), ceiling_gbp=round(ceiling, 2),
        recommended_gbp=(round(lo, 2), round(hi, 2)),
        sizing_fraction=round(fraction, 4),
        basis=(f"quarter-Kelly x evidence shrink {es.shrink:.3f} "
               f"(t^2={es.t_squared:.2f} on {es.n_informative} informative "
               f"of {es.n} steps) x Grossman-Zhou = {fraction:.3f} of "
               f"GBP{capital_gbp:,.0f} -> GBP{point:,.0f} point estimate; "
               f"range = +-50% (a priori, grade E) clipped to "
               f"[cost floor GBP{floor:,.0f}, "
               f"min(capital, {CAPACITY_PARTICIPATION:.0%} ADV) "
               f"GBP{ceiling:,.0f}] and the framework's bound; {es_words}; {bound}; "
               f"{RULED_BASIS}"
               + ("; " + "; ".join(gaps) if gaps else "")),
        evidence=ev, bound=bound, point_gbp=round(point, 2))


#: F101 / CL-1183 (R-CL1183-1, PROVISIONAL): a single strategy step whose equity ratio is at least this factor
#: (up, or down by its inverse) is not a market move a daily paper path makes; it is an unmarked rescale, a
#: power of ten (S-BG-7900's x1001 step, logged by amos-assistant). Such a path is LEFT OUT of the paper book
#: and named. Chosen a priori: an order of magnitude, so a genuine large loss (a -50% day) stays IN the book;
#: a looser cut (0.5 as a return) was break-tested and dropped because leaving out a real tail loss makes the
#: book look safer than it is. The live paper paths' largest genuine step was 0.23
#: (research/R-CL1183-measure-2026-12-10.txt), far inside either cut.
UNMARKED_RESCALE = 10.0


def paper_book_es(state_rows, trades, strategy_ids, *, judge_day: str):
    """F101 / CL-1183 (R-CL1183-1, PROVISIONAL; research/R-CL1183-book-es-budget.md): the book-level ES
    budget on the PAPER book, the equal-weight mean of the given strategies' paper bar returns, each the
    sizer's own path (`paper_rate.restated_bar_path` at `judge_day`). Returns (fraction, basis).

    The fraction is `dynamic_envelope.es_budget_fraction` of that book, reused unchanged, hard zeros
    included. The basis says which book, how long, why a zero is a zero, and that the paper book is a PROXY
    for the venue book with no measured fit (the venue book observes equity only at fills). A path that cannot
    be restated, or that carries a step of `UNMARKED_RESCALE` or more either way, is left out and named."""
    from collections import defaultdict
    from adaptive_apex.testing.dynamic_envelope import MIN_FORWARD_OBS, es_budget_fraction
    from adaptive_apex.testing.paper_rate import restated_bar_path
    per_day, n_paths, left_out = defaultdict(list), 0, []
    for sid in sorted(set(strategy_ids)):
        path = restated_bar_path(state_rows, trades, sid, judge_day=judge_day)
        if not isinstance(path, list) or len(path) < 2:
            continue
        steps = [(d1, e1 / e0 - 1) for (_d0, e0), (d1, e1) in zip(path, path[1:]) if e0 > 0]
        if any(1 + r >= UNMARKED_RESCALE or 1 + r <= 1 / UNMARKED_RESCALE for _, r in steps):
            left_out.append(sid)
            continue
        n_paths += 1
        for d, r in steps:
            per_day[d].append(r)
    days = sorted(per_day)
    book = [sum(per_day[d]) / len(per_day[d]) for d in days]
    frac = es_budget_fraction(book) if book else 0.0
    why = ""
    if frac == 0.0:
        if len(book) < MIN_FORWARD_OBS:
            why = f"; 0.0 because {len(book)} days is below the {MIN_FORWARD_OBS}-observation floor"
        elif sum(book) <= 0:
            why = (f"; 0.0 because the book's mean is non-positive ({sum(book) / len(book):.6f} a day)"
                   + (f", and {len(book)} days is below path_risk's 100 periods" if len(book) < 100 else ""))
        else:
            why = ("; 0.0 because the drawdown machinery refused (path_risk needs 100 periods; "
                   f"the book has {len(book)})")
    basis = (f"paper book: equal-weight mean of {n_paths} budgeted strategies' restated paths, "
             f"{len(book)} days" + (f" ({days[0]} to {days[-1]})" if days else "")
             + f", es_budget_fraction {frac}{why}; a PROXY for the venue book, no measured fit "
             "(R-CL1183-1)"
             + (f"; left out for an unmarked step of x{UNMARKED_RESCALE:g} or more: {left_out}"
                if left_out else ""))
    return frac, basis

# ---------------------------------------------------------------------------
# F68 / CL-1192 and CL-1185 (session A2, 2026-12-21): THE CEILING'S ADV AND THE
# ACCOUNT'S RATE, READ ON ONE BASIS. Research: research/R-CL1192-1-adv-window-
# and-currency.md (the four steps; gate scripts/mc_cl1192_adv_window.py).
#
# THE GAP (R3). The capacity ceiling read the median close x volume of the WHOLE
# cached history (back to 1990), in the series' own quote currency, compared it
# with GBP capital unconverted, and multiplied crypto's quote-currency volume by
# price a second time; the T2 station priced each deployed GBP notional as USD
# at an a-priori 1:1. On 2026-12-21 the whole-history median put PME.AU NOT
# VIABLE (ceiling GBP 604 under floor 883) and would have put the live ISUS
# pilot at GBP 179.81 under its floor of 487 on the next run.
#
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE. The window ends at the as-of
# day (a replay for an earlier day reads no later bar); the rate is the cached
# cross ON OR BEFORE the as-of day and is returned WITH its date (`FxRate`), so
# every figure built on it says which rate it stands on; a missing cross is a
# stated gap (None and why), never a stand-in; crypto goes through
# `impact_estimate.daily_notional`, which also refuses an implausible notional.
# ---------------------------------------------------------------------------

#: R-CL1192-1, RULED by Hussain 2026-12-21 (addendum 1809, "1,2,3 recommendation taken"): the ceiling's ADV is the
#: median over the last 20 bars on or before the as-of day. PRIMARY SOURCES CITED:
#: SEC Rule 10b-18(a)(1) ("the four calendar weeks preceding the week"), Rule
#: 144(e)(1)(ii) (four calendar weeks) and the SEC's 2022 Rule 22e-4 proposal
#: ("the preceding 20 business days"), research note section 3.
ADV_WINDOW_BARS = 20


def cached_gbp_rate(currency: str, *, on: str, cache_dir):
    """(FxRate or None, why): GBP per ONE unit of `currency`, from the daily fx
    cache on or before `on` (`{CCY}USD_FOREX_daily.csv`, else `USD{CCY}`
    inverted, read by `series.seam_repair.cache_usd_leg`, the existing reader).
    The rate is dated by the OLDER of its two legs. GBP is 1.0 by identity."""
    from adaptive_apex.runtime.sizing import FxRate
    from adaptive_apex.series.seam_repair import cache_usd_leg
    ccy = str(currency or "").upper().strip()
    day = str(on)[:10]
    if not ccy:
        return None, "no currency declared for the series"
    if ccy == "GBP":
        return FxRate(pair="GBP/GBP", rate=1.0, as_of=day), "GBP: identity"
    leg = cache_usd_leg(str(cache_dir))

    def usd_per(c):
        if c == "USD":
            return 1.0, day
        got = leg(c)
        if not got:
            return None, None
        past = [d for d in got[0] if d <= day]
        if not past:
            return None, None
        d = max(past)
        return got[0][d], d

    u_ccy, d_ccy = usd_per(ccy)
    u_gbp, d_gbp = usd_per("GBP")
    if u_ccy is None:
        return None, f"no {ccy}/USD cross cached on or before {day}"
    if u_gbp is None:
        return None, f"no GBP/USD cross cached on or before {day}"
    as_of = min(d_ccy, d_gbp)
    return (FxRate(pair=f"{ccy}/GBP", rate=u_ccy / u_gbp, as_of=as_of),
            f"{ccy}USD {u_ccy:.6g} ({d_ccy}) / GBPUSD {u_gbp:.6g} ({d_gbp})")


def median_daily_notional(rows, *, symbol: str, to_account: float = 1.0,
                          on: Optional[str] = None,
                          window: Optional[int] = None,
                          splits=None) -> Tuple[Optional[float], str]:
    """(median daily traded notional in the series' account-unit currency, basis).
    `rows` are the OHLCV cache's dict rows. Only bars dated on or before `on`
    (when given) are read; `window` keeps the last N of them (None: all). A
    zero-volume bar is KEPT as a zero (a halt lowers the median: the
    conservative direction, R-CL1192-1 step 3); a crypto row's volume is its
    quote-currency notional already (`impact_estimate.daily_notional`).

    SPLITS (F68 / CL-1192, 2026-12-22; amos-assistant relaying Hussain's EODHD methodology text,
    vendor grade B: *"Multiply volume, which is split-adjusted, by a split-adjusted price ... Do not
    multiply it by raw close or by adjusted_close"*; OHLC is raw, volume is split-adjusted). Each
    bar's raw close is put in post-split units by the product of the CRSP-form `factor` of every
    split record (`split_records.records_for`) dated AFTER that bar, so price and volume are in one
    share unit. `splits=None` means no record was read and the raw close is used: correct only where
    no split falls after the bar, and the basis says so. A crypto row ignores price (its volume is
    notional already)."""
    from adaptive_apex.execution.impact_estimate import ImpactMisuse, daily_notional
    day = str(on)[:10] if on is not None else None
    recs = sorted(((str(x.effective_date)[:10], float(x.factor)) for x in (splits or [])))
    vals = []
    for r in rows:
        if day is not None and str(r.get("date") or "")[:10] > day:
            continue
        try:
            c, v = float(r["close"]), float(r["volume"])
        except (KeyError, TypeError, ValueError):
            continue
        if c <= 0 or v < 0:
            continue
        if v == 0:
            vals.append(0.0)
            continue
        d = str(r.get("date") or "")[:10]
        for eff, fac in recs:
            if eff > d:
                c *= fac
        try:
            vals.append(daily_notional(c, v, instrument=symbol) * to_account)
        except ImpactMisuse as exc:
            return None, f"volume units refused: {exc}"[:240]
    if window is not None:
        vals = vals[-int(window):]
    if not vals:
        return None, "no usable bar on or before the as-of day"
    srt = sorted(vals)
    return srt[len(srt) // 2], (f"median of {len(vals)} bar(s)"
                                + (f" (window {window})" if window is not None else
                                   " (whole history)")
                                + (f" to {day}" if day else "")
                                + ("; split records NOT READ: raw close x split-adjusted "
                                   "volume, right only where no split follows a bar"
                                   if splits is None else
                                   f"; close in post-split units by {len(recs)} split record(s)"))
