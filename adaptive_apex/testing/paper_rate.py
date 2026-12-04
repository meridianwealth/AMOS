"""PAPER RATE: the registry's side rate on a paper fill's own bar date, and the
exact judge-time restatement of the paper path (F95 / CL-801).

RULED. R-CL801-1, option T-prime, Hussain "approved", ledger addendum 1538.
The four steps and the gate are A3's: `research/R-CL801-1-paper-sig-condition-3.md`
(sections 4 to 6), gate `scripts/mc_cl801_paper_rate.py` (run 2 PASS on seeds
801, 20261202 and 3034705327; each of its four plants RED).

What it is for. The paper twin charged a CLASS figure (5.51 bps a side for every
equity), which under-charges 41 of 43 live equity strategies against their own
registered schedules (ATEYY worst, x0.9886 over 5 fills). Ruling 737's
condition 2 says the twin charges the dial's RATE. This module is the one place
that rate is read for a paper fill, and the one place a decision reader
restates a stored fill at the judge day.

The five items as ruled, and where each lives:

1. `side_rate_on` / `registry_side_rate`: the registry RATE a side on the fill's
   BAR date, known by that date (`cost_dial.resolve_cost_dial`, `dial_bps / 2`).
   `t1_paper` takes it per fill.
2. A bar with no schedule known on its date is UNPRICED: `SideRate.rate` is
   None and its record carries the registry's own reason. It is never zero,
   and never a class figure. The engine applies no charge to its equity for
   such a fill and the trade row says so (`equity_charge_bps` 0.0 beside
   `cost.status` UNPRICED), so a reader can undo exactly what was applied.
3. `judge_side_rate`: a decision reader prices a stored fill at the rate in
   force on its own bar date as known on the judge day; where no schedule
   covers the bar date, at the judge-day rate (T2's restate convention,
   `framework_deployment`, graded E in the note); where the judge day has no
   rate either, the fill is UNMEASURED (None), never a number.
4. `restate_points` / `restated_bar_path`: the exact multiplicative replay of
   the paper path, never an additive per-fill netting. The engine's identity
   is entry x 1/(1+c), exit x (1-c) (`t1_paper.step_paper`), so replacing the
   stored charge s by the judge charge t multiplies every point from the fill
   bar on by (1+s)/(1+t) for an entry and (1-t)/(1-s) for an exit. The gate
   measured additive netting up to about 2 bps a step off the exact path.
5. Stored fills stay as stored (append-only). A row written before this build
   carries its class figure in `shortfall.explicit`; `stored_side_charge` reads
   that as what the engine applied, and the reader restates it.

The rate is size-invariant by `cost_dial`'s own contract ("the rate dial must
be EXACTLY size-invariant"), so the notional passed is a placeholder: the gate's
I5 measured 46 of 46 live instruments equal at USD 100 and USD 10,000. The
share price of a per-share leg is the fill bar's close (chosen a priori in the
note: paper's fill price is derived from that close).

Known gap, carried from the note: a new admission runs UNPRICED until its
schedule is registered, and reads UNMEASURED until then. Not ruled here: (a) a
declared class fallback in place of UNPRICED; (b) restarting the forward window
for the fills recorded before this build.

DETERMINISM: no clock. Every date is a parameter.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

PRICED = "PRICED"
UNPRICED = "UNPRICED"
UNMEASURED = "UNMEASURED"

#: The notional the dial is asked at. A placeholder: the RATE is size-invariant
#: (cost_dial's contract; the gate's I5, 46 of 46 instruments). Chosen a priori.
PLACEHOLDER_NOTIONAL_USD = 10_000.0

RULING = ("R-CL801-1 option T-prime, RULED by Hussain 'approved', ledger "
          "addendum 1538")


@dataclass(frozen=True)
class SideRate:
    """One fill's side rate. `rate` is a fraction a side, or None (UNPRICED)."""
    rate: Optional[float]
    record: Dict = field(default_factory=dict)

    @property
    def priced(self) -> bool:
        return self.rate is not None


def side_rate_on(instrument: str, day: str, price: Optional[float], *,
                 known_by: Optional[str] = None, registry=None) -> SideRate:
    """The registry RATE a side for `instrument` on `day`, as known by
    `known_by` (default: `day` itself). UNPRICED, with the registry's reason,
    where none is known. Never raises for absence."""
    from adaptive_apex.testing.cost_dial import CostDialMisuse, resolve_cost_dial
    day = str(day)[:10]
    kb = str(known_by)[:10] if known_by is not None else day
    try:
        d = resolve_cost_dial(instrument=instrument, on=day,
                              notional_usd=PLACEHOLDER_NOTIONAL_USD,
                              known_by=kb, registry=registry,
                              share_price_usd=(float(price) if price else None))
        reason = getattr(d, "reason", None)
    except CostDialMisuse as exc:
        d, reason = None, f"dial misuse: {exc}"
    bps = getattr(d, "dial_bps", None)
    if isinstance(bps, (int, float)) and bps > 0:
        side = float(bps) / 2.0
        return SideRate(side / 1e4, {
            "status": PRICED, "instrument": instrument, "on": day,
            "known_by": kb, "dial_bps": float(bps), "side_bps": side,
            "schedule": f"{d.schedule_id} v{d.schedule_version}",
            "basis": "registry RATE dial / 2 on the fill's bar date; " + RULING})
    return SideRate(None, {
        "status": UNPRICED, "instrument": instrument, "on": day,
        "known_by": kb,
        "reason": str(reason or f"the dial returned no rate ({bps!r})")[:400],
        "basis": ("no schedule known on the bar date: UNPRICED, never zero "
                  "and never a class figure; " + RULING)})


def registry_side_rate(instrument: str, *, registry=None
                       ) -> Callable[[str, Optional[float]], SideRate]:
    """The engine's per-fill rate source: the rate on the bar date, known by
    the bar date (I3: the store holds the bar-date rate, never a later one)."""
    def _rate(day: str, price: Optional[float]) -> SideRate:
        return side_rate_on(instrument, day, price, known_by=day,
                            registry=registry)
    return _rate


def stored_side_charge(row: Mapping) -> Optional[float]:
    """What the engine applied to equity at this trade row, a fraction a side.
    A T-prime row says so in its `cost.equity_charge_bps`; a row written before the
    build carries its class figure in `shortfall.explicit` (item 5). None where
    neither is a number."""
    v = (row.get("cost") or {}).get("equity_charge_bps")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v) / 1e4
    ex = (row.get("shortfall") or {}).get("explicit")
    if isinstance(ex, (int, float)) and not isinstance(ex, bool):
        return float(ex) / 1e4
    return None


def fill_instrument(row: Mapping, default: Optional[str] = None) -> Optional[str]:
    cost = row.get("cost") or {}
    if cost.get("instrument"):
        return str(cost["instrument"])
    # F16 / CL-1058: a leg key names its instrument by the one grammar
    # (`leg_keys`); this read `sid|inst` only, never the written `sid::inst`.
    from adaptive_apex.testing.leg_keys import instrument_of
    inst = instrument_of(str(row.get("strategy_id") or ""))
    return inst if inst is not None else default


def fill_price(row: Mapping) -> Optional[float]:
    cost = row.get("cost") or {}
    if isinstance(cost.get("price"), (int, float)):
        return float(cost["price"])
    fills = row.get("fills") or []
    if fills and isinstance(fills[0].get("px"), (int, float)):
        return float(fills[0]["px"])
    return None


def judge_side_rate(instrument: str, fill_day: str, judge_day: str,
                    price: Optional[float], *, registry=None) -> SideRate:
    """Item 3: the rate a decision reader charges a stored fill on the judge
    day. The bar date's rate as known on the judge day; else the judge day's
    rate (T2's convention); else UNMEASURED (rate None)."""
    r = side_rate_on(instrument, fill_day, price, known_by=judge_day,
                     registry=registry)
    if r.priced:
        return SideRate(r.rate, dict(r.record, judged_on=str(judge_day)[:10],
                                     priced_at="bar date"))
    j = side_rate_on(instrument, judge_day, price, known_by=judge_day,
                     registry=registry)
    if j.priced:
        return SideRate(j.rate, dict(j.record, fill_on=str(fill_day)[:10],
                                     judged_on=str(judge_day)[:10],
                                     priced_at="judge day (T2's restate "
                                     "convention; graded E)"))
    return SideRate(None, dict(j.record, status=UNMEASURED,
                               fill_on=str(fill_day)[:10],
                               judged_on=str(judge_day)[:10]))


@dataclass(frozen=True)
class Restated:
    """A leg's points restated at the judge day, or UNMEASURED with why."""
    points: Optional[Dict[str, float]]
    fills: Tuple[dict, ...] = ()
    why: str = ""


def restate_points(points: Mapping[str, float], trade_rows: Sequence[Mapping],
                   *, instrument: str, judge_day: str, registry=None,
                   flat_per_side: float = 0.0) -> Restated:
    """Item 4: replay one leg's equity points EXACTLY with judge-time charges.

    `flat_per_side` (F101 / CL-1039): the deployed size's fixed fee a side, a
    fraction, added to EVERY replayed fill's charge, so the leg's path is the
    one the engine makes charging rate + flat (entry x 1/(1+t), exit x
    (1-t)). Subtracting the flat from a step's return afterwards misses that
    path by g x flat on an exit and flat^2 on an entry: measured up to 4.80
    bps a step on the live stores 2026-12-04
    (research/R-CL1039-sizer-flat-cross-term.md). 0.0 is the replay as before.

    `trade_rows` are that leg's T1 trade rows. A row's side is read from
    `cost.side` (written by this build) or, for a row before it, from the
    order of the rows: a 0/1 leg alternates buy, sell, buy from flat. A row of
    the AVERAGED engine (a fractional `qty`) is not a 0/1 fill, and this
    replay does not claim it: the leg reads UNMEASURED with that reason."""
    flat = float(flat_per_side)
    if not math.isfinite(flat) or flat < 0.0:
        raise ValueError(f"flat_per_side must be a finite non-negative fraction, "
                         f"got {flat_per_side!r}")
    rows = sorted((r for r in trade_rows if r.get("fills")),
                  key=lambda r: (str(r.get("decided_on") or "")[:10]))
    factors: List[Tuple[str, float]] = []
    out_fills = []
    held = False
    for r in rows:
        q = r["fills"][0].get("qty", 1.0)
        if not isinstance(q, (int, float)) or float(q) != 1.0 or len(r["fills"]) != 1:
            return Restated(None, why=(
                "an averaged or multi-fill paper row: the exact replay covers "
                "0/1 fills only, so this leg reads UNMEASURED"))
        side = (r.get("cost") or {}).get("side") or ("sell" if held else "buy")
        held = side == "buy"
        day = str(r.get("decided_on") or "")[:10]
        s = stored_side_charge(r)
        if s is None:
            return Restated(None, why=f"fill on {day}: no stored charge to undo")
        jr = judge_side_rate(instrument, day, judge_day, fill_price(r),
                             registry=registry)
        if not jr.priced:
            return Restated(None, why=(f"fill on {day}: {UNMEASURED} at the "
                                       f"judge day {judge_day}: "
                                       + str(jr.record.get("reason", ""))[:200]))
        t = jr.rate + flat
        f = (1.0 + s) / (1.0 + t) if side == "buy" else (1.0 - t) / (1.0 - s)
        factors.append((day, f))
        out_fills.append({"date": day, "side": side, "stored_side_bps": s * 1e4,
                          "judge_side_bps": t * 1e4,
                          "flat_side_bps": flat * 1e4,
                          "priced_at": jr.record.get("priced_at")})
    restated: Dict[str, float] = {}
    for d in sorted(points):
        m = 1.0
        for fd, f in factors:
            if fd <= d:
                m *= f
        restated[d] = float(points[d]) * m
    return Restated(restated, tuple(out_fills))


def restated_bar_path(state_rows: Sequence[Mapping], trade_rows: Sequence[Mapping],
                      strategy_id: str, *, judge_day: str,
                      default_instrument: Optional[str] = None, registry=None,
                      flat_per_side: float = 0.0):
    """The strategy's bar path (`forward_exposure.bar_path`'s shape) with every
    leg restated at the judge day: a list of (date, equity), or a `Restated`
    whose `points` is None (UNMEASURED) with the reason.

    `flat_per_side` (F101 / CL-1039) is replayed into every leg's fills by
    `restate_points`, each on its own leg's equity before the legs combine.

    `trade_rows` may be the whole telemetry store: only T1 trade rows are
    restated, and a leg's instrument is read from its key (`sid|inst`), else
    from the runner's `bucket_fields` row for that key (written each run by
    `scripts/t1_paper_run.py`), else `default_instrument`."""
    from adaptive_apex.testing.forward_exposure import (
        _belongs, combine_legs, leg_bar_points)
    legs = leg_bar_points(state_rows, strategy_id)
    by_leg: Dict[str, List[Mapping]] = {}
    inst_of: Dict[str, str] = {}
    # F57 / CL-813 (R-F57-1 option (H), PROVISIONAL): a re-based leg's trades
    # on its superseded series are history, not fills of this path.
    from adaptive_apex.testing.series_seam import on_current
    for r in on_current(trade_rows):
        if r.get("shape") == "bucket_fields" and r.get("instrument"):
            inst_of[str(r.get("strategy_id") or "")] = str(r["instrument"])
        if r.get("shape") == "trade" and r.get("stage") == "T1":
            k = str(r.get("strategy_id") or "")
            if k in legs or _belongs(k, strategy_id):
                by_leg.setdefault(k, []).append(r)
    out = {}
    for k, pts in legs.items():
        inst = fill_instrument({"strategy_id": k}, inst_of.get(k, default_instrument))
        rows = by_leg.get(k, [])
        if inst is None and rows:
            inst = fill_instrument(rows[0], None)
        if inst is None:
            if rows:
                return Restated(None, why=f"leg {k}: instrument unreadable")
            out[k] = pts
            continue
        res = restate_points(pts, rows, instrument=inst, judge_day=judge_day,
                             registry=registry, flat_per_side=flat_per_side)
        if res.points is None:
            return Restated(None, why=f"leg {k}: {res.why}")
        out[k] = res.points
    return combine_legs(out)
