"""The BASKET LANE — one timing rule run over a fixed basket of instruments,
judged as ONE cell (F176 / CL-697).

THE GAP (R3). `research/spawn.py` and the creation cell are one rule on one
instrument. A daily rule then has about 2,250 holdout bars and fails the
sample-sufficiency door, which MinTRL says is reached by years or by
BREADTH, never by more bars of the same span. No object ran a rule across
many instruments. This module is that object's definition: which members,
at what cost each, and the basket's return series. It does not decide
anything: the basket series goes to the same judge as any cell.

WHAT IS RULED (Hussain, "yes", ledger note c4fe9d04 under addendum 1284; the
evidence is research/R-CL697-sample-size-and-basket.md, the dated additions
of 2026-11-17):
  * US: a basket of 3, chosen by rule R-a (below). Today AMD, LIN, COST.
  * fx: a basket of 2, EURUSD and CHFZAR (the only tradeable crosses: CHFSGD
    and MXNZAR are research-only, register G26 / addendum 488).
  * No basket for commodity or other non-US equities; no crypto lane.
  * R-a is re-applied only when eligibility changes, never on returns; every
    re-application is a new basket trial (its member set is in its trial id).

R-a, stated before any returns (condition (a)):
  1. Eligible: US names in `config/instrument_universe.yaml` whose screening
     starts PASS, that the cost registry prices on the decision date.
  2. Rank each by its registry ALL-IN round trip at the member notional
     (`CREATION_NOTIONAL_USD` / B) with the share price FIXED at USD 100, so a
     stock that has risen cannot look cheaper (Lo & MacKinlay 1990's channel).
  3. Keep the cheapest name per sector; the basket is the B cheapest of those,
     ties broken by symbol.

COST, condition (b). An equal-weight basket at notional N trades each member
at N/B and pays each member's own fee there: `member_cost` asks
`cell_cost.registry_cost` at N/B, never the basket's notional (that was
CL-765's mechanism in the hold route).

KNOWN LIMITS, carried from the ruling's evidence:
  * The size 3 was chosen on a 0.1 Sharpe grid that cannot separate 3 from 4;
    under a rho + 0.1 stress, B = 3 slipped one grid step on one seed.
  * The size run's gate G3 was corrected after its first full runs
    (df915f43); those runs' own records are research/R-CL697-us-size-first-
    runs-a694437a/ (1a261fa9), and the choice was 3 before and after.
  * Eligible names are today's survivors (CL-481's survivorship): R-a cannot
    fix that.
Deterministic: the decision date is a parameter; nothing reads a clock.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from datetime import date
from typing import Callable, Dict, Mapping, Optional, Sequence, Tuple

US_BASKET_SIZE = 3            # ruled, c4fe9d04
FX_BASKET = ("EURUSD.FOREX", "CHFZAR.FOREX")   # ruled, c4fe9d04
RANK_SHARE_PRICE_USD = 100.0  # R-a step 2, chosen a priori (condition (a) note)
RESEARCH_ONLY_FX = ("CHFSGD.FOREX", "MXNZAR.FOREX")   # register G26, addendum 488


class BasketLaneMisuse(ValueError):
    """A basket asked of this module that the ruling does not define."""


@dataclass(frozen=True)
class Basket:
    lane: str                       # "us" or "fx"
    members: Tuple[str, ...]
    rule: str                       # "R-a" or "fixed"
    decided_on: str                 # ISO date the members were chosen on

    @property
    def trial_key(self) -> str:
        """Its member set is part of its identity: a re-application that
        changes the set is a NEW trial, never a continuation (c4fe9d04)."""
        h = hashlib.sha1("|".join(sorted(self.members)).encode()).hexdigest()[:10]
        return f"BASKET:{self.lane}:{len(self.members)}:{h}"


def _eligible_us(universe_rows: Sequence[Mapping]) -> Dict[str, str]:
    """{symbol: sector} of the US universe rows whose screening PASSes."""
    out = {}
    for r in universe_rows:
        sym = str(r.get("symbol", ""))
        if not sym.endswith(".US"):
            continue
        if not str(r.get("screening") or "").startswith("PASS"):
            continue
        out[sym] = str(r.get("sector") or "unsectored")
    return out


def select_us(universe_rows: Sequence[Mapping], *, on: date,
              price_fn: Optional[Callable[[str, float], Optional[float]]] = None,
              size: int = US_BASKET_SIZE) -> Basket:
    """R-a. `price_fn(symbol, notional_usd)` returns the round trip (fraction)
    at the FIXED rank share price, or None where the registry cannot price
    the symbol; by default it is the registry's own (`cell_cost`).

    No return series is an input, by construction: the only inputs are the
    universe rows (sector, screening) and the registry's fee."""
    if size < 1:
        raise BasketLaneMisuse("a basket has at least one member")
    if price_fn is None:
        from adaptive_apex.research import cell_cost as cc
        reg = cc._default_registry()

        def price_fn(sym: str, notional: float) -> Optional[float]:
            r = cc.registry_cost(sym, as_of=on, registry=reg, notional_usd=notional,
                                 share_price_usd=RANK_SHARE_PRICE_USD)
            return r.round_trip if r.priced else None
    from adaptive_apex.research.cell_cost import CREATION_NOTIONAL_USD
    notional = CREATION_NOTIONAL_USD / size
    ranked = []
    for sym, sector in _eligible_us(universe_rows).items():
        fee = price_fn(sym, notional)
        if fee is not None:
            ranked.append((fee, sym, sector))
    ranked.sort()
    cheapest_per_sector, seen = [], set()
    for fee, sym, sector in ranked:
        if sector not in seen:
            cheapest_per_sector.append((fee, sym))
            seen.add(sector)
    if len(cheapest_per_sector) < size:
        raise BasketLaneMisuse(
            f"R-a needs {size} sectors with a priced eligible name; found "
            f"{len(cheapest_per_sector)}")
    members = tuple(sym for _, sym in sorted(cheapest_per_sector)[:size])
    return Basket("us", members, "R-a", on.isoformat())


def fx_basket(on: date) -> Basket:
    return Basket("fx", FX_BASKET, "fixed", on.isoformat())


def member_cost(symbol: str, *, basket_size: int, on: date,
                share_price_usd: Optional[float] = None, registry=None):
    """The member's own round trip at N/B (condition (b)); `RegistryCost`."""
    from adaptive_apex.research import cell_cost as cc
    if basket_size < 1:
        raise BasketLaneMisuse("basket_size must be positive")
    return cc.registry_cost(symbol, as_of=on, registry=registry,
                            share_price_usd=share_price_usd,
                            notional_usd=cc.CREATION_NOTIONAL_USD / basket_size)


def align(series_by_member: Mapping[str, Sequence[Tuple[str, float]]]
          ) -> Dict[str, list]:
    """Each member restricted to the dates EVERY member has, in date order.

    The rule then reads each member on the same calendar, and bar i means the
    same day for all of them: `run_specifications.single_returns` averages by
    bar index, which is only a basket return on a common calendar."""
    if not series_by_member:
        raise BasketLaneMisuse("no members")
    common = None
    for s in series_by_member.values():
        d = {day for day, _ in s}
        common = d if common is None else common & d
    return {m: [(day, px) for day, px in s if day in common]
            for m, s in series_by_member.items()}


def basket_returns(series_by_member: Mapping[str, Sequence[Tuple[str, float]]],
                   family: str, params, costs: Mapping[str, float],
                   *, fills=None) -> list:
    """The equal-weight basket's per-bar NET returns on the common calendar.

    Each member runs the SAME rule on its own prices through
    `run_specifications.single_returns` (the creation path's own function, so
    nothing is re-implemented) with ITS OWN cost at N/B; the basket's bar is
    the mean of its members' bars. Returned as [(date, return)]."""
    import scripts.run_specifications as rs
    al = align(series_by_member)
    missing = [m for m in al if m not in costs]
    if missing:
        raise BasketLaneMisuse(f"no cost for {missing}: no default, no silent zero")
    dates = [d for d, _ in next(iter(al.values()))]
    per = {}
    for m, s in al.items():
        f = {m: fills[m]} if fills and m in fills else None
        per[m] = rs.single_returns({m: s}, family, params, float(costs[m]), fills=f)
    n = min(len(v) for v in per.values())
    out = []
    for i in range(n):
        out.append((dates[rs.WARMUP + i], sum(v[i] for v in per.values()) / len(per)))
    return out


def mean_cost(costs: Mapping[str, float]) -> float:
    """The basket's round trip as a fraction of ITS notional: the mean of the
    members' own round trips at N/B (each member is 1/B of the notional)."""
    if not costs:
        raise BasketLaneMisuse("no members")
    v = [float(c) for c in costs.values()]
    if any(math.isnan(x) for x in v):
        raise BasketLaneMisuse("a member cost is NaN")
    return sum(v) / len(v)
