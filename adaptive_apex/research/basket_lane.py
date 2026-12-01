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


#: F03 / CL-962, K3R, PROVISIONAL on R-CL962-1 (research/R-CL962-basket-calendar.md, READY; gate
#: scripts/mc_cl962_basket_calendar.py at 48a53573, results 44a82100). The name of the FX basket's calendar.
FX_CALENDAR = ("own FX candle (series/fx_candle): one 17:00 New York day, weekdays, the days every member "
               "has a COMPLETE candle; no vendor bar spliced in")


@dataclass(frozen=True)
class FxSeries:
    """An FX basket's members on the own-candle calendar, with the store's age on the record.

    `series`: member -> [(date, close)] on the common days. `newest`: each member store's newest
    complete candle day (CL-967: the store has no refresh schedule, so a reader compares this with its
    OWN decision day; no clock is read here). `last_common`: the basket's last day. `sources`: the files."""
    series: Dict[str, list]
    newest: Dict[str, Optional[str]]
    last_common: Optional[str]
    sources: Dict[str, Optional[str]]
    calendar: str = FX_CALENDAR


def _is_fx(member: str) -> bool:
    return str(member).upper().endswith(".FOREX")


def fx_member_series(basket: "Basket", cache=None) -> FxSeries:
    """The FX basket's members read from the estate's OWN FX candle, joined on true common days.

    F03 / CL-962 (K3R), PROVISIONAL on R-CL962-1. THE GAP: `align` intersects whatever stamps it is
    handed, and the vendor's FX daily files are on two clocks (CHFZAR offset by a day in all 23 of its
    measured quarters) and carry weekend bars since 2025 (CL-966), so a plain date join pairs returns a
    day apart; step 4 measured the joined correlation at about half the truth (bias 0.17-0.34, against
    0.011-0.018 on the own candle). Each member is read through `series/fx_candle.read` (COMPLETE candles
    only); the calendar is their intersection, so a HOLE on one member drops the day for the basket and
    is never filled from the vendor. A member with no complete candle is REFUSED, never an empty basket.
    It is a reader of the own store, admitted by the provisional build (addendum 797's census)."""
    if basket.lane != "fx":
        raise BasketLaneMisuse(f"fx_member_series reads an FX basket, not {basket.lane!r}")
    from adaptive_apex.series import fx_candle as FC
    per: Dict[str, list] = {}
    newest: Dict[str, Optional[str]] = {}
    sources: Dict[str, Optional[str]] = {}
    for m in basket.members:
        cl = FC.read(m, cache)
        rows = [(c.date, float(c.close)) for c in cl if c.close is not None]
        if not rows:
            raise BasketLaneMisuse(f"{m}: no complete own candle in {cl.source}; an FX member is never "
                                   "joined on the vendor's date stamps (CL-962)")
        per[m], newest[m], sources[m] = rows, cl.newest, cl.source
    al = align(per)
    days = [d for d, _ in next(iter(al.values()))]
    return FxSeries(al, newest, days[-1] if days else None, sources)


def basket_returns(series_by_member, family: str, params, costs: Mapping[str, float],
                   *, fills=None) -> list:
    """The equal-weight basket's per-bar NET returns on the common calendar.

    Each member runs the SAME rule on its own prices through
    `run_specifications.single_returns` (the creation path's own function, so
    nothing is re-implemented) with ITS OWN cost at N/B; the basket's bar is
    the mean of its members' bars. Returned as [(date, return)].

    F03 / CL-962 (PROVISIONAL on R-CL962-1): an FX basket is taken ONLY as the `FxSeries` that
    `fx_member_series` returns. A plain mapping holding a `.FOREX` member is refused: its stamps are
    the vendor's, which this function cannot put on one clock."""
    import scripts.run_specifications as rs
    if isinstance(series_by_member, FxSeries):
        series_by_member = series_by_member.series
    elif any(_is_fx(m) for m in series_by_member):
        raise BasketLaneMisuse("an FX basket is read from the own FX candle: pass "
                               "fx_member_series(basket), never the vendor's daily series (CL-962)")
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


# ---------------------------------------------------------------------------
# PART 2b (R-2): REFUSED AT KC, RECORDED, NEVER JUDGED.
#
# RULED by Hussain 2026-11-18, "yes" (ledger note c1703b0e): both ruled
# baskets are refused at KC because no kill-criteria reading is admissible for
# a basket yet (K-a's false pass exceeded its reference on one of two seeds;
# K-b passes almost no real edge; the four steps 7c07a50f, af438bfe,
# c1fe8d08, pre-registration 9b52f931, results efba3ad3). The lane judges no
# basket until a basket KC is designed, which takes its own route.
#
# What this does that the ruling's words alone do not: every basket TRIAL the
# lane forms (one per member set, `Basket.trial_key`) is written ONCE, with
# each member's own cost at N/B, so a later basket-KC route starts from a
# COUNTED number of looks (the build method's "uncounted trials"), and a
# member the registry cannot price is on record with its reason.
#
# Limits carried from the ruling: R-3's plant was not seen and its step-3
# break withdrawn; R-5 rests on White (2000) and Sullivan, Timmermann & White
# (1999), with no power measured here; R-3, R-5 and R-6 are unreachable until a
# basket KC exists, so none is wired into a judge.
# ---------------------------------------------------------------------------
REFUSALS_BASENAME = "bg_basket_refusals.jsonl"
REFUSED_STATE = "REFUSED_KC_UNDESIGNED"
UNFORMED_STATE = "UNFORMED"
REFUSAL_RULING = ("CL-697 part 2b (R-2), RULED by Hussain 2026-11-18, ledger "
                  "note c1703b0e: refused at KC, recorded, never judged")


def universe_rows_from(repo) -> list:
    """Every row carrying a "symbol" in `config/instrument_universe.yaml`.

    R-a step 1 names this file, so the basket reads it, never the loop's merged
    universe (synced and discovered instruments are not in the ruling)."""
    import yaml
    from pathlib import Path
    u = yaml.safe_load((Path(repo) / "config" / "instrument_universe.yaml")
                       .read_text(encoding="utf-8"))
    rows: list = []

    def walk(x):
        if isinstance(x, dict):
            if "symbol" in x:
                rows.append(x)
            else:
                for v in x.values():
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(u)
    return rows


def basket_cross_rule_pool(reason: str = "") -> "object":
    """The R-5 seam. A basket's cross-rule pool is UNAVAILABLE, never an empty
    `RulePool`: an empty pool reads as `not_consulted` and lets own-grid KC4
    judge alone (four-step note af438bfe), which is the leak R-5 names."""
    from adaptive_apex.research import cross_rule_door as xrd
    return xrd.PoolUnavailable(
        "basket cross-rule pool not designed (R-5 unbuilt; " + REFUSAL_RULING
        + ")" + (": " + reason if reason else ""))


def _member_row(sym: str, cost) -> dict:
    priced = bool(getattr(cost, "priced", False))
    rt = getattr(cost, "round_trip", None) if priced else None
    return {"symbol": sym, "priced": priced,
            "round_trip": (float(rt) if rt is not None else None),
            "basis": str(getattr(cost, "basis", "") or ""),
            "reason": "" if priced else str(getattr(cost, "reason", "")
                                            or "not priced, no reason given")}


def refusals_due(*, on: date, universe_rows: Sequence[Mapping],
                 recorded: Sequence[Mapping],
                 price_fn: Optional[Callable[[str, float], Optional[float]]] = None,
                 cost_fn: Optional[Callable[..., object]] = None) -> list:
    """The refusal rows to append on `on`: one per ruled basket whose trial key
    is not in `recorded`. Pure: no clock, no store; the caller appends.

    `cost_fn(symbol, *, basket_size, on)` returns a `RegistryCost`-shaped
    answer; by default `member_cost` (the member at N/B, condition (b)). A
    member it cannot price is recorded NOT priced with its reason, never
    given a default. A US basket R-a cannot form is recorded once, keyed by
    its reason, so the absence is on record and not re-written each pass."""
    from adaptive_apex.research.cell_cost import CREATION_NOTIONAL_USD
    if cost_fn is None:
        def cost_fn(sym, *, basket_size, on):
            return member_cost(sym, basket_size=basket_size, on=on)
    seen = {str(r.get("trial_key")) for r in recorded if r.get("trial_key")}
    out = []
    baskets = []
    try:
        baskets.append(select_us(universe_rows, on=on, price_fn=price_fn))
    except BasketLaneMisuse as exc:
        reason = str(exc)
        key = ("BASKET:us:UNFORMED:"
               + hashlib.sha1(reason.encode()).hexdigest()[:10])
        if key not in seen:
            out.append({"recorded_on": on.isoformat(), "lane": "us",
                        "trial_key": key, "members": [], "rule": "R-a",
                        "state": UNFORMED_STATE, "reason": reason,
                        "judged": False, "ruling": REFUSAL_RULING})
            seen.add(key)
    baskets.append(fx_basket(on))
    for b in baskets:
        if b.trial_key in seen:
            continue
        size = len(b.members)
        members = [_member_row(s, cost_fn(s, basket_size=size, on=on))
                   for s in b.members]
        out.append({
            "recorded_on": on.isoformat(), "lane": b.lane,
            "trial_key": b.trial_key, "members": list(b.members),
            "rule": b.rule, "decided_on": b.decided_on,
            "member_notional_usd": CREATION_NOTIONAL_USD / size,
            "member_costs": members,
            "unpriced_members": [m["symbol"] for m in members if not m["priced"]],
            "state": REFUSED_STATE, "judged": False,
            "reason": "no basket kill-criteria reading is designed",
            "ruling": REFUSAL_RULING})
        seen.add(b.trial_key)
    return out
