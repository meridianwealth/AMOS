"""The CAPACITY READING: at what notional does a strategy's measured edge get eaten by its own market impact?

F304 / CL-1312 (session A15, 2026-12-25). Research and the four-step note:
`research/R-CL1312-capacity-sweep.md`.

THE GAP (R3), NAMED BEFORE THE BUILD
====================================
Nothing swept a strategy's notional against market impact to find the size at which its edge is consumed.
`execution/impact_estimate.py` prices impact at a notional; `scripts/impact_measure.py` `capacity_usd` solves
the size at which walking a BOOK costs an a-priori 5 bps (an impact budget, not this strategy's edge);
`execution/auction_capacity.py` caps one live auction order; `testing/budget_estimator.py` caps the budget at
1% of ADV, the same a-priori convention for every strategy whatever its edge or turnover. What the system did
in the absence: a strategy with an edge of 0.5 bps a fill and one with 50 bps got the same ceiling, and the size
ladder above the pilot had nothing that said where the edge runs out.

WHAT THIS DOES
==============
For each held leg, with the leg's ADV (the ruled 20-bar window, R-CL1192-1) and its daily volatility over the
same 20 bars, the net mean step return at notional N is

    m(N) = m - f * I(N),       f = fills per step,     I(N) = Y * sigma * g(N / ADV)

and the BREAKEVEN capacity is the N at which m(N) = 0. `m` is the evidence record's own mean step return
(`evidence_sizing`, the one computation of it), net of every cost the paper path is charged. The registry
charges impact 0.0 on every schedule that carries no `impact_profile` (all 61 on 2026-12-25), so the path pays
none and the whole modelled impact is subtracted; a leg whose schedule DOES price impact is refused (UNMEASURED),
because subtracting a model on top would charge impact twice.

THE IMPACT FORMS, AND WHY FOUR
==============================
  * `sqrt`        g = phi ** 0.5   Toth et al. 2011 (Phys. Rev. X 1, 021006), eq. (1), Y of order one.
  * `power_0.4`   g = phi ** 0.4   } Toth et al. 2011 p. 2: "a power-law relation Delta(Q) ~ Q^delta, with
  * `power_0.7`   g = phi ** 0.7   } delta in the range 0.4 to 0.7" across the published studies.
  * `linear_then_sqrt`             Bucci, Benzaquen, Lillo & Bouchaud 2019 (Phys. Rev. Lett. 122, 108302):
                                   impact is "close to a square-root in an intermediate regime of volume
                                   fraction 1e-3 <~ phi <~ 1e-1, but shows an approximate linear behaviour for
                                   smaller volume fractions"; g = phi / sqrt(PHI_STAR) below PHI_STAR, sqrt above.
The breakeven is reported under EVERY form, with the band (min, max). One form would be a claim the literature
does not make: the exponent is contested inside its range, and Zarinelli et al. 2015 argue for a logarithm.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE
============================================
  1. THE LOWER BOUND, NOT ONLY THE POINT. Under the square-root law N* = ADV * (m / (f Y sigma))**2, so the
     capacity is QUADRATIC in a noisy mean: a 2x error in m is a 4x error in N*. The reading is also solved at
     the evidence's own one-sided 95% lower bound (`edge_lower_95`), and where that bound is not positive the
     record says capacity is NOT DEMONSTRATED rather than reporting the point as if it were measured.
  2. THE DOMAIN, ON EVERY FIGURE. Below phi = 1e-3 the square-root family OVER-states impact (Bucci 2019's
     linear regime), so a sqrt figure there is a LOWER bound on capacity; above 1e-1 no form was established.
  3. THE MOST ILLIQUID LEG BINDS. A multi-leg strategy reads every leg at the full fill rate and takes the
     smallest breakeven: the conservative direction, said on the record.
  4. THE DOMAIN BOUNDS THE ANSWER. A breakeven past 1e-1 of ADV (a buy-and-hold row's single fill amortised over
     its whole path solves to several times a day's volume) is not reported as a capacity: the ESTABLISHED
     capacity is the smaller of the band's floor and 1e-1 of ADV, and beyond it the record says UNKNOWN.
  5. THE EXIT IS A FILL. A position still open at the path's end has an exit fill owed; the caller passes it as
     `owed_exits` and it is charged with the fills made, said on the record.
  6. THE CEILING IT STANDS BESIDE. The reading carries the 1%-ADV ceiling the budget uses, and whether the edge
     is consumed below it, so a reader sees where the a-priori ceiling and the strategy's own breakeven part.

RECORD ONLY. No door reads it, and nothing here changes a ceiling, a size or a verdict: making it decide would put
a new number in a decision path (FIX_DRILL step 6), which is a ruling. `gates` is False on every reading.

DETERMINISM: pure functions of the supplied evidence and series rows; no clock, no store, no network.
"""

from __future__ import annotations

import math
import statistics
from typing import Dict, List, Optional, Sequence

from adaptive_apex.execution.impact_estimate import SQRT_LAW_Y

#: Bucci et al. 2019's empirical crossover between the linear and the square-root regime, as a fraction of
#: daily volume: "empirical data points towards a much smaller value eta* ~ 1e-3" (p. 3), and the volume-fraction
#: statement quoted in the module note. PRIMARY SOURCE CITED.
PHI_STAR = 1e-3

#: The volume fraction above which no impact form was established (Bucci et al. 2019 p. 3: "data for large
#: volume fractions phi >~ 1e-1 are difficult to interpret, as they are prone to strong conditioning effects").
#: PRIMARY SOURCE CITED.
PHI_ESTABLISHED_TO = 1e-1

#: The daily-volatility window, in bars. CHOSEN A PRIORI: the same 20 bars the ADV is read over (R-CL1192-1,
#: RULED addendum 1809), because Toth et al. measure sigma and V "contemporaneously to the trade"; one window
#: keeps the two inputs of phi and sigma on the same days. Record only, so the choice moves no decision.
VOL_WINDOW_BARS = 20

FORMS = ("sqrt", "power_0.4", "power_0.7", "linear_then_sqrt")

MEASURED = "MEASURED"
NO_EDGE = "NO_EDGE"
UNMEASURED = "UNMEASURED"

NOT_DEMONSTRATED = ("NOT DEMONSTRATED: the edge's one-sided 95% lower bound is not positive, so no size is shown "
                    "to keep an edge; the point figure is the mean's, and capacity is quadratic in it")


class CapacityMisuse(ValueError):
    pass


def _g(form: str, phi: float) -> float:
    if form == "sqrt":
        return math.sqrt(phi)
    if form == "power_0.4":
        return phi ** 0.4
    if form == "power_0.7":
        return phi ** 0.7
    if form == "linear_then_sqrt":
        return phi / math.sqrt(PHI_STAR) if phi < PHI_STAR else math.sqrt(phi)
    raise CapacityMisuse(f"unknown impact form {form!r}; declared forms are {FORMS}")


def _g_inverse(form: str, k: float) -> float:
    """The volume fraction phi at which g(phi) = k (k > 0)."""
    if form == "sqrt":
        return k * k
    if form == "power_0.4":
        return k ** (1.0 / 0.4)
    if form == "power_0.7":
        return k ** (1.0 / 0.7)
    if form == "linear_then_sqrt":
        knee = math.sqrt(PHI_STAR)            # g at the crossover, from either side
        return k * math.sqrt(PHI_STAR) if k < knee else k * k
    raise CapacityMisuse(f"unknown impact form {form!r}; declared forms are {FORMS}")


def impact_fraction(form: str, *, notional: float, adv: float, daily_vol: float, y: float = SQRT_LAW_Y) -> float:
    """I(N) as a fraction of price, one fill of `notional` against a market of `adv` a day."""
    if notional < 0 or adv <= 0 or daily_vol <= 0:
        raise CapacityMisuse("notional must be non-negative, adv and daily_vol positive")
    if notional == 0:
        return 0.0
    return y * daily_vol * _g(form, notional / adv)


def domain_of(phi: float) -> str:
    if phi < PHI_STAR:
        return ("below 1e-3 of ADV: impact there is linear in size (Bucci et al. 2019), so a square-root-family "
                "figure OVER-states it and the capacity is a LOWER bound")
    if phi <= PHI_ESTABLISHED_TO:
        return "inside 1e-3..1e-1 of ADV, the domain the square-root law was established on (Toth 2011, Bucci 2019)"
    return ("above 1e-1 of ADV: no impact form was established there (Bucci et al. 2019, conditioning effects); "
            "an extrapolation under every form")


def daily_vol_from_closes(rows, *, on: Optional[str] = None, window: int = VOL_WINDOW_BARS) -> tuple:
    """(sigma or None, basis): the population sd of the last `window` daily LOG returns on or before `on`.

    `rows` are dicts with `date` and `close` (or `value`, the daily cache's column). A non-positive close is
    skipped; fewer than `window` returns is None with the reason, never a short-window figure."""
    day = str(on)[:10] if on is not None else None
    pts = []
    for r in rows or ():
        d = str((r or {}).get("date") or "")[:10]
        if not d or (day is not None and d > day):
            continue
        try:
            c = float(r.get("close") if r.get("close") not in (None, "") else r.get("value"))
        except (TypeError, ValueError):
            continue
        if c > 0:
            pts.append((d, c))
    pts.sort()
    closes = [c for _, c in pts][-(window + 1):]
    if len(closes) < window + 1:
        return None, f"{len(closes) - 1 if closes else 0} daily return(s) on or before {day}, {window} needed"
    rets = [math.log(b / a) for a, b in zip(closes, closes[1:])]
    return statistics.pstdev(rets), (f"sd of the last {window} daily log returns to {pts[-1][0]} "
                                     f"(VOL_WINDOW_BARS, a priori: the ADV's ruled window)")


def _breakeven(edge: float, *, fill_rate: float, adv: float, daily_vol: float, y: float) -> Dict[str, dict]:
    out = {}
    k = edge / (fill_rate * y * daily_vol)
    for form in FORMS:
        phi = _g_inverse(form, k)
        out[form] = {"notional_gbp": phi * adv, "participation": phi}
    return out


def capacity_reading(*, mean_step: Optional[float], lower_95_step: Optional[float], n_steps: int, fills: int,
                     legs: Sequence[dict], pilot_gbp: Optional[float] = None,
                     ceiling_gbp: Optional[float] = None, owed_exits: int = 0,
                     y: float = SQRT_LAW_Y) -> dict:
    """The capacity record for one strategy. Never raises on an absent input: it says which input is absent.

    `legs`: one dict per held leg with `instrument`, `adv_gbp`, `daily_vol`, optional `adv_basis`, `vol_basis`
    and `registry_prices_impact` (True where the leg's cost schedule already charges impact, which refuses the
    leg). `n_steps`: the steps the mean was taken over (the evidence record's `n_informative`); `fills`: the fill
    steps inside the same path; `owed_exits`: exit fills owed by positions open at the path's end, charged too."""
    base = {"gates": False, "record_only": "no door reads this reading (F304 / CL-1312)",
            "forms": list(FORMS), "y": y, "phi_star": PHI_STAR,
            "pilot_gbp": pilot_gbp, "ceiling_gbp": ceiling_gbp,
            "model": "m(N) = m - f * Y * sigma * g(N / ADV); breakeven where m(N) = 0"}
    if mean_step is None or not n_steps:
        return {**base, "status": UNMEASURED, "why": "no forward mean step return on the evidence record"}
    if mean_step <= 0:
        return {**base, "status": NO_EDGE, "mean_step": mean_step,
                "why": (f"the measured mean step return {mean_step:.6g} is not positive: there is no edge for "
                        "impact to consume, and capacity is not a size")}
    if fills <= 0:
        return {**base, "status": UNMEASURED, "mean_step": mean_step,
                "why": "no fill on the path: the turnover impact is charged on is UNMEASURED"}
    if owed_exits < 0:
        raise CapacityMisuse("owed_exits cannot be negative")
    charged = fills + int(owed_exits)
    if not legs:
        return {**base, "status": UNMEASURED, "mean_step": mean_step, "why": "no held leg supplied"}
    fill_rate = charged / float(n_steps)
    per_leg, gaps = [], []
    for leg in legs:
        inst = str(leg.get("instrument") or "?")
        if leg.get("registry_prices_impact"):
            gaps.append(f"{inst}: the registry already charges impact on this schedule; a model on top would "
                        "charge it twice")
            continue
        adv, vol = leg.get("adv_gbp"), leg.get("daily_vol")
        if not adv or adv <= 0:
            gaps.append(f"{inst}: ADV UNMEASURED ({leg.get('adv_basis') or 'no basis'})")
            continue
        if not vol or vol <= 0:
            gaps.append(f"{inst}: daily volatility UNMEASURED ({leg.get('vol_basis') or 'no basis'})")
            continue
        point = _breakeven(mean_step, fill_rate=fill_rate, adv=adv, daily_vol=vol, y=y)
        lower = (_breakeven(lower_95_step, fill_rate=fill_rate, adv=adv, daily_vol=vol, y=y)
                 if lower_95_step is not None and lower_95_step > 0 else None)
        per_leg.append({"instrument": inst, "adv_gbp": adv, "daily_vol": vol,
                        "adv_basis": leg.get("adv_basis"), "vol_basis": leg.get("vol_basis"),
                        "breakeven": point, "breakeven_at_lower_95": lower})
    if gaps:
        return {**base, "status": UNMEASURED, "mean_step": mean_step, "fill_rate": fill_rate,
                "why": "; ".join(gaps), "legs": per_leg}
    binding = min(per_leg, key=lambda r: r["breakeven"]["sqrt"]["notional_gbp"])
    band = [min(r["breakeven"][f]["notional_gbp"] for r in per_leg for f in FORMS),
            max(min(r["breakeven"][f]["notional_gbp"] for r in per_leg) for f in FORMS)]
    sqrt_n = binding["breakeven"]["sqrt"]["notional_gbp"]
    sqrt_phi = binding["breakeven"]["sqrt"]["participation"]
    # 4. the domain bounds the answer: past 1e-1 of the binding leg's ADV no form was established
    domain_cap = min(PHI_ESTABLISHED_TO * r["adv_gbp"] for r in per_leg)
    if band[0] <= domain_cap:
        established = {"gbp": band[0], "words": (f"the edge is consumed by GBP{band[0]:,.0f} under the most "
                                                  "impactful form, inside the established domain")}
    else:
        established = {"gbp": domain_cap, "words": (
            f"the edge survives every form to GBP{domain_cap:,.0f}, 1e-1 of the binding ADV, the edge of the "
            "domain any impact form was established on; capacity beyond it is UNKNOWN, and the extrapolated "
            f"breakeven GBP{band[0]:,.0f}..{band[1]:,.0f} is not a capacity")}
    if lower_95_step is not None and lower_95_step > 0:
        lower_sqrt = min(r["breakeven_at_lower_95"]["sqrt"]["notional_gbp"] for r in per_leg)
        demonstrated = {"sqrt_gbp": lower_sqrt,
                        "band_gbp": [min(r["breakeven_at_lower_95"][f]["notional_gbp"] for r in per_leg
                                         for f in FORMS),
                                     max(min(r["breakeven_at_lower_95"][f]["notional_gbp"] for r in per_leg)
                                         for f in FORMS)]}
        # the same domain bound as the point's: past 1e-1 of ADV the lower bound demonstrates no more than that
        demonstrated["established_gbp"] = min(demonstrated["band_gbp"][0], domain_cap)
    else:
        demonstrated = NOT_DEMONSTRATED
    sizes = sorted({s for s in ((pilot_gbp or 0) * k for k in (1, 10, 100, 1000)) if s > 0}
                   | ({ceiling_gbp} if ceiling_gbp else set()) | {sqrt_n})
    sweep = []
    for n in sizes:
        net = {f: mean_step - fill_rate * impact_fraction(f, notional=n, adv=binding["adv_gbp"],
                                                          daily_vol=binding["daily_vol"], y=y) for f in FORMS}
        sweep.append({"notional_gbp": n, "participation": n / binding["adv_gbp"], "net_mean_step": net})
    vs_ceiling = None
    if ceiling_gbp:
        vs_ceiling = {"breakeven_over_ceiling_sqrt": sqrt_n / ceiling_gbp,
                      "edge_consumed_below_ceiling": band[0] < ceiling_gbp,
                      "words": (f"the edge is consumed at GBP{band[0]:,.0f}..{band[1]:,.0f} (sqrt GBP{sqrt_n:,.0f}), "
                                f"{'BELOW' if band[0] < ceiling_gbp else 'above'} the budget's ceiling "
                                f"GBP{ceiling_gbp:,.0f}")}
    return {**base, "status": MEASURED, "mean_step": mean_step, "lower_95_step": lower_95_step,
            "n_steps": n_steps, "fills": fills, "owed_exits": int(owed_exits), "fill_rate": fill_rate,
            "established_capacity": established,
            "binding_leg": binding["instrument"],
            "breakeven_sqrt_gbp": sqrt_n, "breakeven_band_gbp": band,
            "domain": domain_of(sqrt_phi), "demonstrated": demonstrated,
            "vs_ceiling": vs_ceiling, "sweep": sweep, "legs": per_leg,
            "basis": (f"breakeven where the mean step return {mean_step:.6g} at {fills} fill(s)"
                      + (f" and {int(owed_exits)} owed exit(s)" if owed_exits else "")
                      + f" over {n_steps} "
                      f"step(s) is eaten by impact on {binding['instrument']} (the most illiquid leg binds): "
                      f"sqrt law GBP{sqrt_n:,.0f}, band GBP{band[0]:,.0f}..{band[1]:,.0f} over {len(FORMS)} "
                      f"forms; {domain_of(sqrt_phi)}; {established['words']}; the path is charged no impact (no impact_profile on its "
                      "schedule), so the full modelled impact is subtracted")}
