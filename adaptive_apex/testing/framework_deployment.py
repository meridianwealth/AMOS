"""The deployed size, and the all-in cost there — what the forward stage judges.

THE GAP THIS CLOSES (F02, CL-65 decisions 1 and 3; 2026-10-12)
---------------------------------------------------------------
Decision 3, ratified 2026-10-09 (addendum 665, *"yes"*):

    "Every cost the forward stage judges is all-in, at the size the framework
    deploys the strategy, from the cost book as of the day: T-R7's cost
    channel, T-R14's break-even, and T2's containment and precision tests.
    For those two tests each fill's fixed fee is restated at the deployed
    size. The £25 pilot cost is a label that never decides."

Measured 2026-10-12, before this module: every one of those reads the RATE
round trip at the £25 pilot (`scripts/t2_live_run.py` -> `t2_promotion_gate`
on `dial_rec.dial_bps`; `research/forward_edge_check.py` on `dial.dial_bps`
at `pilot_notional_gbp`). Nothing computed a deployed size at all.

THE DEPLOYED SIZE (R-F02-6, self-resolved; the ratified derivation's own rule)
-----------------------------------------------------------------------------
Each venue's strategies are sized TOGETHER by `capital_framework.size_book`,
RISK-ONLY: R-ECON-1 cannot drop a strategy, so its size is a function of the
book's risk and never of its own capture. That is the size the ratified
SESOI and decision-3 break-test priced at (`scripts/mc_cl65_sesoi_v2.py`,
`risk_only_cell`, "non-circular by construction"); a cost basis that moved
with a strategy's own gross would let a strategy's results choose the bar it
is judged against. The ECONOMIC size (R-ECON-1 on, a strategy dropped when
uneconomic at its size) is recorded beside it: 0 there means the framework
would not fund it, which is information, never a cost basis.

THE RESTATEMENT: a paper fill's shortfall carries the paper RATE only
(`testing/t1_paper.py`, size-blind — register row G10). Restated, each fill
adds HALF the deployed size's flat and impact round-trip terms — the per-side
share — so the fill and the all-in dial are in the same currency of cost.
Known, and the research says so (research/R-F02-gates-wiring.md): a fee added
to both sides of a containment test cancels, so containment still tests the
paper's RATE against the registry's, never the fee; and containment compares
a per-FILL shortfall with a ROUND-TRIP dial, about 2x slack — that is the
check's own defect, logged through the fault door and not changed here (R3).
*Fixed 2026-10-13 (F68 / CL-208): `containment.contain_cost` compares per fill
with the round-trip dial / 2 within the explicit margin R-F68-1. Under a
MULTIPLICATIVE margin the fee restated on both sides no longer cancels: it
adds margin x the per-side flat term of slack, stated in
research/R-F68-forward-cost-basis.md.*

DETERMINISM: no clock; `as_of` threaded; the registry is resolved as of it.
"""
from __future__ import annotations

from typing import Callable, Mapping, Optional, Sequence

from adaptive_apex.testing.capital_framework import (
    CapitalFrameworkBlank, Cell, econ_rule, instrument_risk, limits_for,
    size_book)
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial

#: Bars a year by class — the ratified SESOI derivation's own table
#: (scripts/mc_cl65_sesoi_v2.py BPY): equities 252, fx 260, crypto 365.
BARS_PER_YEAR = {"equity": 252, "fx": 260, "crypto": 365}


def _unreachable(_n: float) -> float:
    return 1.0       # risk-only sizing: cost never decides who is sized


def deploy(strategies: Sequence[Mapping], *, as_of: str,
           venue_of: Callable[[Mapping], Optional[str]],
           instrument_of: Callable[[Mapping], str],
           f28_of: Callable[[str], Optional[float]],
           price_of: Callable[[str, str], Optional[float]],
           gbp_usd: float) -> dict:
    """Per venue: the limits, the risk-only and economic sizes; per strategy:
    its deployed size and the dial AT that size. Every absence named."""
    by_venue: dict = {}
    for s in strategies:
        by_venue.setdefault(venue_of(s), []).append(s)
    out = {"as_of": as_of, "venues": {}, "strategies": {}}
    rule = econ_rule()
    for venue, members in sorted(by_venue.items(), key=lambda kv: str(kv[0])):
        if venue is None:
            for s in members:
                out["strategies"][s["strategy_id"]] = {
                    "state": "UNMEASURED", "why": "no execution venue ruled"}
            continue
        try:
            lim = limits_for(venue, as_of)
        except CapitalFrameworkBlank as exc:
            out["venues"][venue] = {"state": "BLANK", "why": str(exc)}
            for s in members:
                out["strategies"][s["strategy_id"]] = {
                    "state": "UNMEASURED", "why": f"framework blank: {exc}"}
            continue
        # A strategy the registry cannot price at any size is not viable and
        # holds no place in the book — the ratified run excluded its five
        # registry-ABSENT cells the same way ("no silent zero"). Probed at the
        # venue capital; a per-share schedule with no price reads ABSENT too.
        unpriced = {}
        for s in members:
            d = resolve_cost_dial(instrument=instrument_of(s), on=as_of,
                                  notional_usd=lim.capital_gbp * gbp_usd,
                                  strategy_id=s["strategy_id"],
                                  share_price_usd=price_of(instrument_of(s), as_of))
            if not isinstance(d, CostDial):
                unpriced[s["strategy_id"]] = d.reason[:160]
        priced = [s for s in members if s["strategy_id"] not in unpriced]
        insts = [instrument_of(s) for s in priced]
        risk = instrument_risk(insts, as_of)
        sized = [s for s in priced if instrument_of(s) in risk["vol_annual"]]
        for s in members:
            sid, inst = s["strategy_id"], instrument_of(s)
            if sid in unpriced:
                why = f"cost dial ABSENT, excluded from the book: {unpriced[sid]}"
            elif inst in risk["seam_refused"]:
                why = (f"series REFUSED: a one-day 10x move (unit seam) on "
                       f"{risk['seam_refused'][inst]}")
            elif s not in sized:
                why = f"no cached daily series for {inst!r} to measure its risk"
            else:
                continue
            out["strategies"][sid] = {"state": "UNMEASURED", "venue": venue,
                                      "why": why}

        gross = {s["strategy_id"]: f28_of(s["strategy_id"]) for s in sized}
        # A pass row without an F28 block carries no measured capture: its
        # ECONOMIC size is unmeasured and it is left out of that solve — a
        # missing capture is never read as zero (the F28 reader's own rule).
        with_capture = [s for s in sized if gross[s["strategy_id"]] is not None]

        def cells(cost_of, members_):
            return [Cell(key=s["strategy_id"], instrument=instrument_of(s),
                         gross_bps=float(gross[s["strategy_id"]] or 0.0),
                         vol_annual=risk["vol_annual"][instrument_of(s)],
                         worst_day=risk["worst_day"][instrument_of(s)],
                         cost_at=cost_of(s)) for s in members_]

        def allin_at(s):
            inst = instrument_of(s)

            def f(notional_gbp: float):
                if notional_gbp <= 0:
                    return None
                d = resolve_cost_dial(instrument=inst, on=as_of,
                                      notional_usd=notional_gbp * gbp_usd,
                                      strategy_id=s["strategy_id"],
                                      share_price_usd=price_of(inst, as_of))
                return (d.at_notional["total_round_trip_bps"]
                        if isinstance(d, CostDial) else None)
            return f

        risk_only = size_book(cells(lambda s: _unreachable, sized), risk["corr"], lim,
                              rule={"min_edge_to_cost": 0.0, "haircut": 1.0,
                                    "min_net_edge_bps": -1e18})
        economic = size_book(cells(allin_at, with_capture), risk["corr"], lim,
                             rule=rule)
        out["venues"][venue] = {
            "state": "SIZED", "limits": lim.as_record(),
            "risk_only_binding": risk_only["binding"],
            "economic_binding": economic["binding"],
            "economic_dropped": economic["dropped"],
            "risk_window": risk["window"],
            "seam_refused": risk["seam_refused"]}
        for s in sized:
            sid, inst = s["strategy_id"], instrument_of(s)
            gbp = risk_only["notional_gbp"][sid]
            rec = {"state": "SIZED", "venue": venue,
                   "deployed_gbp": gbp,
                   "economic_gbp": (economic["notional_gbp"].get(sid, 0.0)
                                    if gross[sid] is not None else None),
                   "economic_basis": (
                       "R-ECON-1 on the all-in cost at the economic book's size"
                       if gross[sid] is not None else
                       "UNMEASURED: the pass row carries no F28 gross capture"),
                   "vol_bar": risk["vol_bar"][inst],
                   "basis": "risk-only framework size (R-F02-6)"}
            if gbp <= 0:
                rec.update({"state": "UNMEASURED",
                            "why": "the framework sized it at zero"})
            else:
                d = resolve_cost_dial(instrument=inst, on=as_of,
                                      notional_usd=gbp * gbp_usd,
                                      strategy_id=sid,
                                      share_price_usd=price_of(inst, as_of))
                if isinstance(d, CostDial):
                    a = d.at_notional
                    rec["dial_at_deployed"] = {
                        "rate_round_trip_bps": round(d.dial_bps, 4),
                        "all_in_round_trip_bps": round(a["total_round_trip_bps"], 4),
                        "per_fill_restatement_bps": round(
                            (a["flat_round_trip_bps"] + a["impact_round_trip_bps"]) / 2.0, 4),
                        # CL-225 (2026-10-14): the registry's own split, so
                        # T2's fidelity reading can separate the contractual
                        # flat from the modelled spread, slippage and impact
                        "flat_round_trip_bps": round(a["flat_round_trip_bps"], 4),
                        "impact_round_trip_bps": round(a["impact_round_trip_bps"], 4),
                        "notional_usd": a["notional_usd"], "basis": d.basis}
                else:
                    rec.update({"state": "UNMEASURED",
                                "why": f"cost dial ABSENT at the deployed size: "
                                       f"{d.reason[:160]}"})
            out["strategies"][sid] = rec
    return out


def restate(fills_bps: Sequence[float], deployment: Optional[Mapping],
            qtys: Optional[Sequence[float]] = None) -> Optional[list]:
    """Each paper fill's shortfall with the deployed size's per-side fixed and
    impact terms added. None where the deployment has no dial — never the
    unrestated fills under the restated name.

    `qtys` (F102, fault CL-348, 2026-10-22): each order's size as a fraction
    of the deployed unit, where the strategy's position is averaged and an
    order can move part of it. The flat per-order term is a fixed currency
    fee, so in bps of an order of qty q it is the deployed-size figure / q;
    the impact term is left at its full-size bps, which a concave impact model
    can only overstate for a smaller order. A q = 1 order — every 0/1 fill —
    is restated exactly as before."""
    d = (deployment or {}).get("dial_at_deployed")
    if not d:
        return None
    add = float(d["per_fill_restatement_bps"])
    if qtys is None:
        return [float(x) + add for x in fills_bps]
    flat_side = float(d["flat_round_trip_bps"]) / 2.0
    return [float(x) + add + partial_flat_excess_bps(flat_side, q)
            for x, q in zip(fills_bps, qtys)]


def partial_flat_excess_bps(flat_side_bps: float, qty: float) -> float:
    """What a fixed per-order fee costs an order of `qty` of the deployed unit
    ABOVE its share at full size, in bps of the order: flat · (1/q − 1).
    Zero at q = 1. A q outside (0, 1] is refused — an order of nothing has no
    bps, and the families never trade more than the unit."""
    q = float(qty)
    if not 0.0 < q <= 1.0:
        raise ValueError(f"order qty {qty} outside (0, 1]")
    if q == 1.0:
        return 0.0
    return float(flat_side_bps) * (1.0 / q - 1.0)
