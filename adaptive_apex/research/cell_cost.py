r"""What a creation cell is CHARGED, and whether the order edge could price it.

F10 `LOOP-COST-INPUT` (fault rows CL-06 and CL-17; ledger addendum of
2026-10-12). Read `research/R-F10-loop-cost-input.md` before changing a rule
here: every rule below was measured on the estate's own record first.

THE GAP, NAMED (R3)
===================
`scripts/loop_background.py` priced a cell in two steps: a fabric cost block
where the TARGETING TABLE published one, and otherwise
`CLASS_COST.get(cls, DEFAULT_COST)` keyed on the UNIVERSE BUCKET's name.
Measured 2026-10-12 over all 1,265 universe members:

  * **the registry was never asked about an instrument the fabric did not
    target.** All nine instruments the registry can price — the estate's
    best-evidenced, every one a past creation pass — were charged the class
    interim: ATEYY 11.02 bps against its registered 63.9 (5.8x too cheap),
    CHFSGD 11.02 against 81.4 (7.4x), CHFZAR 11.02 against 41.7, MXNZAR 11.02
    against 46.4, AMD 11.02 against 7.8;
  * **the bucket name is not the asset.** 125 fx pairs sit in
    `equities_singles` and four Group-B crypto pairs in `research_only`; both
    fell through to the EQUITY figure, 11.02 bps — an fx cross that pays
    IBKR's USD 2.00 minimum twice costs at least 40 bps at USD 1,000, and a
    Kraken pair at least 160;
  * **priceability was decided only at the order edge.** T2 refused 5 of 15
    strategies with *"cost dial ABSENT"* (`data/tester/t2_status.json`) after
    they had been judged, passed and paper-traded, and no record asked for
    the registration that would have priced them.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
==============================================
1. **ONE ORACLE FOR PRICEABILITY.** `registry_cost` asks
   `testing.cost_dial.resolve_cost_dial` — the function T2 itself calls — so
   "creation priced it from the registry" and "T2 can price it" are the SAME
   statement by construction, never two readings that can drift (R-002's
   shape). A cell's `cost_source == REGISTRY` IS its T2 priceability.
2. **THE REGISTRY IS SENIOR TO EVERY OTHER FIGURE**, as `cost_coverage`
   already rules for the fabric: a venue measurement is consulted only where
   the registry refuses, and the class interim only where both are silent.
3. **THE FALLBACK IS KEYED ON WHAT THE INSTRUMENT IS**, via the estate's one
   asset-class authority (`testing.asset_access.asset_class_of`: its
   schedule first, its suffix second) — never on the universe bucket.
4. **THE FALLBACK IS A MATCHED IMPUTATION, FLOORED AT THE PUBLISHED FEE.**
   Where five or more same-day venue measurements of the instrument's kind
   exist at the notional, the interim is their median (Novy-Marx & Velikov
   2016's matched imputation; Chen & Velikov 2023 on why a figure near the
   cheap mode under-charges what a search selects — both A, research note
   §3). It never goes below the published fee: Kraken's taker fee for crypto,
   IBKR's fx commission computed by the registry's OWN fx builder
   (`fx_cross_ibkr_interim` at a zero spread, so no figure is re-typed here).
   With too few peers it IS that floor, declared as a lower bound. The flat
   constants these replace were below every measured instrument: 160 bps
   against 22 of 22 measured crypto pairs (median 247), 4.00 bps against
   every fx pair (`G20`).
5. **A PASS T2 CANNOT PRICE NAMES ITS OWN UNBLOCK.** `registration_need`
   writes the act — a dated schedule for this instrument at its venue — when
   the pass happens, not weeks later at T2; `open_registration_needs` folds
   those rows, plus T2's own ABSENT refusals, into one list per INSTRUMENT,
   re-checked against the registry as of the day asked.

WHAT IT DELIBERATELY DOES NOT DO
================================
* **It does not refuse to judge an unpriceable instrument.** 1,252 of the
  1,265 universe members are ABSENT to T2's oracle today; refusing them is the
  outage `cost_coverage` measured for `G09` (addendum 363 step 8 would have
  handed creation ZERO rows). Research may run on a DECLARED interim and say
  so; promotion may not (`testing/cost_dial.py`, R-B, addendum 291).
* **It does not price each cell at its own deployed size.** The ratified
  framework's size for a new cell (addendum 665; CL-65 v2: GBP 516-4,949)
  needs the live book's correlation and is not available per cell at the
  toll. Every source prices at ONE creation notional, `CREATION_NOTIONAL_USD`
  (USD 5,000), chosen by the gate's pre-registered rule against that
  deployed-size route; venue-measured fx blocks, published at USD 1,000, are
  re-priced to it (`block_round_trip`).
* **It changes no figure in the registry** and moves no threshold.

R1 — PROVENANCE OF EVERY FIGURE
===============================
* Notional USD 5,000 — `CREATION_NOTIONAL_USD`, DERIVED FROM DATA by the
  gate's pre-registered rule (its comment carries the figures). The block
  convention, USD 1,000, was the first candidate and FAILED it.
* crypto interim — the loop's `CLASS_COST["crypto"]`, 2 x 80 bps: Kraken's
  published taker fee, the registry's own BTC-USD v2 figure (verified against
  the venue's fills, CLAUDE.md cost section). Passed IN by the caller so the
  figure lives once.
* equity interim — the loop's `DEFAULT_COST`, 2 x 5.51 bps: ISUS v2's rate.
  For any other equity it is UNMEASURED and, under R4 (c), places no bound on
  the error in either direction. Passed IN by the caller.
* fx interim — the registry's `fx_cross_ibkr_interim` defaults (0.20 bps and a
  USD 2.00 minimum a side, IBKR's published tier, ratified with the fx crosses
  under addendum 267), resolved at the notional with the spread set to zero.
* share price — the cell's own last cached close, for the per-share US
  schedules only. An ADJUSTED close: a stated approximation, measured below
  1% on the four registered US names on 2026-10-12 and declared on the row.

DETERMINISM: no clock; `as_of` is threaded by the caller; no randomness.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Sequence

#: The source label of a registry-priced cell. The SAME string as
#: `prospecting.cost_coverage.REGISTRY`, imported rather than re-spelled.
from adaptive_apex.prospecting.cost_coverage import (  # noqa: E402
    BLOCK_NOTIONAL_USD, REGISTRY,
)

#: THE CREATION NOTIONAL. Every source below prices at this ONE size, so a
#: registry figure, a venue measurement and an interim are comparable.
#:
#: R1 — DERIVED FROM DATA, by a rule fixed before measuring:
#: `scripts/mc_f10_cost_input.py` I5 ran the F10 ruling harness's seeded worlds
#: (`mc_f10_rulings`, 691,200 worlds over the CL-65 v2 cells) at five candidate
#: notionals — USD 1,000 (the fabric block convention), 2,500, 5,000, the
#: ratified GBP 10,000 venue cap, and each instrument's own risk-only size —
#: and adopted the MOST CONSERVATIVE one keeping >= 95% of the economic cells
#: the ruled deployed-size route keeps (addendum 665, decision 1) under both
#: priors while funding no more uneconomic cells than today. USD 1,000 kept
#: only 73.6%: the flat per-order minimums make cost steeply size-dependent
#: (CHFSGD 81.4 bps at USD 1,000, 17.4 at 5,000), so the block convention
#: over-charged exactly the fx crosses. USD 5,000 kept 99.6% and funded 23%
#: (60%-null prior) to 37% (uniform) fewer uneconomic cells than today. It
#: sits inside the ratified framework's new-cell band (USD ~680-6,550). Five
#: candidates were tried; that count is recorded with the result.
CREATION_NOTIONAL_USD = 5_000.0

#: The fallback's source label, unchanged from the loop's own declared spelling
#: (`tests/test_creation_reads_cost_block.py` pins it on the loop's source).
CLASS_INTERIM = "class_interim"

#: The asset classes a fallback can be keyed on. `asset_class_of` returns one
#: of the first four or None; None is carried as UNKNOWN and priced as equity,
#: which is what the loop did for every unrecognised bucket before F10.
KINDS = ("crypto", "fx", "equity", "commodity", "unknown")

#: Where creation records a pass that T2 cannot price, one row per pass.
REGISTRATION_NEEDS_BASENAME = "bg_cost_registration_needs.jsonl"


class CellCostMisuse(ValueError):
    """A caller error — never raised for an absent cost."""


def _day(as_of) -> date:
    if isinstance(as_of, date):
        return as_of
    text = str(as_of or "").strip()
    if not text:
        raise CellCostMisuse("as_of is required; a cost has a date")
    return date.fromisoformat(text[:10])


@lru_cache(maxsize=1)
def _default_registry():
    """One registry per process. It is a function of the code alone, and the
    loop's daemon restarts when its code changes (the scheduled ensure)."""
    from adaptive_apex.execution.cost_registry import build_default_registry
    return build_default_registry()


# ─────────────────────────────────────────────────────────── the asset class

def cost_kind(symbol: str, *, trade_via: Optional[str] = None,
              registry=None) -> str:
    """What the instrument IS, for the fallback only — never the bucket name.

    `trade_via` overrides the symbol where it names an EQUITY route without a
    venue marker: the universe's metals (`XAUUSD.FOREX`, trade route
    `"GLD.US / SGLN.L / PHYS.US"`) are researched on the spot series and held
    as an exchange-traded product, so the cost of holding them is an equity's.
    A route carrying `@` (`"BTC-USD @ kraken"`) names a venue, not a different
    instrument, and changes nothing.
    """
    from adaptive_apex.testing.asset_access import asset_class_of
    reg = registry if registry is not None else _default_registry()
    kind = asset_class_of(symbol, registry=reg)
    route = str(trade_via or "").strip()
    if route and "@" not in route:
        first = route.split("/")[0].strip()
        routed = asset_class_of(first, registry=reg) if first else None
        if routed == "equity":
            kind = "equity"
    return kind if kind in KINDS else "unknown"


# ─────────────────────────────────────────────────────────── the registry leg

@dataclass(frozen=True)
class RegistryCost:
    """The order edge's own answer for this instrument, at the cell's day."""
    priced: bool
    round_trip: Optional[float]          # fraction, all-in at the notional
    basis: str
    reason: str                          # why NOT priced; "" when priced
    schedule: str = ""

    @property
    def absence_note(self) -> str:
        if self.priced:
            return ""
        return ("T2 CANNOT PRICE THIS INSTRUMENT (" + self.reason[:220]
                + "); a pass here is refused at the order edge until a dated "
                  "schedule is registered in execution/cost_registry")


def registry_cost(symbol: str, *, as_of, share_price_usd: Optional[float] = None,
                  notional_usd: float = CREATION_NOTIONAL_USD,
                  registry=None) -> RegistryCost:
    """Ask T2's oracle, `resolve_cost_dial`, for the all-in round trip.

    The ALL-IN figure (`at_notional.total_round_trip_bps`: rate, flat fee and
    impact at the notional), never the rate-only dial: the toll asks whether a
    cell pays its trading cost, and at USD 1,000 a flat per-order minimum is
    most of that cost (`G20`: 97% of an fx cross's). A registry defect
    (`CostDialMisuse` — two venues pricing one instrument, an overlap) is
    surfaced as NOT priced with the defect named; it is never picked through.
    """
    from adaptive_apex.testing.cost_dial import (
        CostDial, CostDialMisuse, resolve_cost_dial,
    )
    if notional_usd is None or float(notional_usd) <= 0:
        raise CellCostMisuse("a positive notional is required")
    reg = registry if registry is not None else _default_registry()
    try:
        d = resolve_cost_dial(instrument=symbol, on=_day(as_of),
                              notional_usd=float(notional_usd),
                              share_price_usd=share_price_usd, registry=reg)
    except CostDialMisuse as exc:
        return RegistryCost(False, None, "", f"registry defect: {exc}")
    if not isinstance(d, CostDial):
        return RegistryCost(False, None, "", " ".join(str(d.reason).split()))
    rt_bps = float(d.at_notional["total_round_trip_bps"])
    sched = f"{d.schedule_id}@{d.schedule_version}"
    basis = (f"registry {sched} ({d.venue}/{d.account_class}) as of {d.as_of} "
             f"known by {d.known_by}: ALL-IN round trip {rt_bps:.2f} bps at USD "
             f"{float(notional_usd):,.0f} (rate {d.dial_bps:.2f} + flat "
             f"{d.at_notional['flat_round_trip_bps']:.2f} + impact "
             f"{d.at_notional['impact_round_trip_bps']:.2f}); the order edge's "
             "own oracle, so T2 prices this instrument")
    if share_price_usd:
        basis += f"; share price {float(share_price_usd):.4g} (last cached close)"
    return RegistryCost(True, rt_bps / 1e4, basis, "", sched)


# ─────────────────────────────────────────────────────────── the fallback leg

@dataclass(frozen=True)
class KindInterim:
    round_trip: float                    # fraction
    basis: str


@lru_cache(maxsize=4096)
def _fx_commission_floor_bps(symbol: str, day: date, notional_usd: float) -> float:
    """IBKR's published fx commission, both legs, at the notional — computed by
    the registry's OWN fx builder on a scratch registry, spread set to zero."""
    from adaptive_apex.execution.cost_registry import (
        CostRegistry, fx_cross_ibkr_interim,
    )
    reg = CostRegistry()
    reg.register(fx_cross_ibkr_interim(symbol, 0.0, effective_from=day,
                                       recorded_at=day))
    tot = 0.0
    for side in ("BUY", "SELL_TO_CLOSE"):
        tot += reg.resolve(instrument_id=symbol, venue_id="ibkr",
                           account_class="retail_spot", side=side,
                           size_usd=float(notional_usd), as_of_timestamp=day,
                           known_by=day).total_bps
    return tot


#: The fewest same-day venue measurements of one kind from which a MATCHED
#: interim is imputed. R1 — chosen a priori: below five a median is one or two
#: instruments' figure dressed as a population's; the published-fee floor is
#: the honest answer there. The gate measures what changes at 3 and at 10.
PEER_MIN = 5

#: A block's own `asset_class` (the targeting row's, or `forex` for the fx rows
#: `G20` appends) mapped to this module's kinds. Read off the published blocks,
#: not guessed from a venue spelling, which carries no suffix (`ACA-USD`).
_BLOCK_CLASS_TO_KIND = {"crypto": "crypto", "forex": "fx", "fx": "fx",
                        "equity": "equity", "commodity": "commodity"}


def _map_at(mp, notional_usd: float, *, raw: bool = False):
    """`mp[notional_usd]` from a by-notional map whose keys may be floats
    (`cost_coverage` coerces them) or the store's own strings (`"5000"`).
    A finite float, or None — or, with `raw`, the entry itself."""
    if not isinstance(mp, dict):
        return None
    for k, v in mp.items():
        try:
            if abs(float(k) - float(notional_usd)) < 1e-9:
                if raw:
                    return v
                f = float(v)
                return f if f == f else None
        except (TypeError, ValueError):
            continue
    return None


def block_round_trip(block: dict, kind: str, *, as_of,
                     notional_usd: float = CREATION_NOTIONAL_USD):
    """A venue-measured block's round trip (fraction) AT `notional_usd`, and
    the note saying how it was carried there.

    Blocks are published at `BLOCK_NOTIONAL_USD` (USD 1,000). For **fx** the
    only size-dependent term is IBKR's commission, whose USD 2.00 minimum is
    most of the figure there (`G20`: 97%): the block minus the published
    commission at its own notional is the measured SPREAD part, which does not
    depend on size, and the published commission at `notional_usd` — the
    registry's own fx builder — is added back. Verified on the store's rows,
    which record the split (USDMXN: commission 40.40 + spread 3.22 at USD
    1,000). **Crypto** is charged a rate with no minimum, so it is carried
    unchanged; only the walk beyond the touch grows with size, a stated
    under-charge. A block not at the publication notional is carried as is.

    **`CL-216` (2026-10-13): the carry starts from where the figure WAS
    measured, never from a notional nobody stated.** Before this fold the fx
    re-pricing read `block.get("notional_usd") or BLOCK_NOTIONAL_USD` — the
    size the block answers FOR, defaulted when absent — and so would have
    removed the commission of a size the figure was never measured at. Now:
    an fx row's own by-notional map is READ where it holds `notional_usd`
    (on the 63 live (row, size) cells the re-pricing reproduces that map to
    1e-14 bps, so the map is the same arithmetic stated by the store); else
    the re-pricing starts from `figure_notional_usd`; and where the figure
    states no notional the fx figure is carried UNREBASED and says so (an fx
    commission share falls with size, so that over-charges — the conservative
    direction). A TOUCH figure is carried unchanged as before, and the note now
    says what it is: a LOWER BOUND at the creation notional (`R-CL216-2`), with
    what the one recorded book read showed there (`R-CL216-3`, never charged).
    """
    rt = float(block["round_trip"])
    n = float(notional_usd)
    if kind == "fx":
        hit = _map_at(block.get("round_trip_bps_by_notional"), n)
        if hit is not None:
            return hit / 1e4, (
                f"read at USD {n:,.0f} from the measurement's own "
                f"round-trip-by-notional map ({hit:.2f} bps): the row's figure "
                "at this size, not a carry")
        at_raw = (block["figure_notional_usd"] if "figure_notional_usd" in block
                  else block.get("notional_usd"))
        if at_raw is None:
            return rt, ("UNREBASED: the measurement states no notional, so its "
                        "commission share cannot be removed; carried as "
                        "published (an fx commission share falls with size, so "
                        "this over-charges)")
        at = float(at_raw)
        if abs(at - n) < 1e-9:
            return rt, ""
    else:
        if block.get("round_trip_is_lower_bound"):
            from adaptive_apex.prospecting.cost_coverage import (
                touch_snapshot_note,
            )
            snap = _map_at(block.get("touch_profile"), n, raw=True)
            return rt, (
                f"carried unchanged: the TOUCH round trip, a LOWER BOUND at "
                f"USD {n:,.0f} (R-CL216-2) — "
                + touch_snapshot_note(snap, n))
        at = block.get("figure_notional_usd", block.get("notional_usd"))
        return rt, (f"carried at its published notional (USD {float(at):,.0f})"
                    if at is not None else
                    "carried as published: the figure states no notional")
    sym = str(block.get("instrument") or "FX.FOREX")
    day = _day(as_of)
    spread = rt * 1e4 - _fx_commission_floor_bps(sym, day, at)
    new_bps = _fx_commission_floor_bps(sym, day, float(notional_usd)) + max(spread, 0.0)
    return new_bps / 1e4, (
        f"rebased from USD {at:,.0f} ({rt * 1e4:.2f} bps) to USD "
        f"{float(notional_usd):,.0f}: measured spread part {spread:.2f} bps kept, "
        "IBKR's published commission re-priced at the new size")


def peer_round_trips(blocks, kind: str, *, as_of=None,
                     notional_usd: float = CREATION_NOTIONAL_USD) -> List[float]:
    """The same-day VENUE-MEASURED round trips (fractions) of one kind, from
    the loop's own published block map, AT `notional_usd` — the population a
    matched interim is imputed from. Registry blocks are excluded (they are
    priced directly) and so is the loader's error sentinel."""
    out = []
    for key, b in (blocks or {}).items():
        if str(key).startswith("__") or not isinstance(b, dict):
            continue
        if b.get("source") != "venue_measurement" or b.get("round_trip") is None:
            continue
        if _BLOCK_CLASS_TO_KIND.get(str(b.get("asset_class") or "")) == kind:
            if kind == "fx" and as_of is not None:
                out.append(block_round_trip(b, kind, as_of=as_of,
                                            notional_usd=notional_usd)[0])
            else:
                out.append(float(b["round_trip"]))
    return sorted(out)


def kind_interim(kind: str, *, symbol: str, as_of, crypto_rt: float,
                 equity_rt: float, peers: Sequence[float] = (),
                 notional_usd: float = CREATION_NOTIONAL_USD) -> KindInterim:
    """The DECLARED interim for an instrument with no registry schedule and no
    venue measurement — keyed on what it is, each figure's basis attached.

    THE RULE, from the literature leg (research note §3): a flat class figure
    set near the cheap mode UNDER-charges exactly the cells a search selects,
    because costs are right-skewed and selection drifts into the tail (Chen &
    Velikov 2023, A); the canonical remedy imputes an unmeasured instrument
    from MEASURED ones matched on its characteristics, and that imputation
    was within one basis point a month of direct estimates (Novy-Marx &
    Velikov 2016, A). So, where at least `PEER_MIN` same-day venue
    measurements of the same kind exist at the same notional, the interim is
    their MEDIAN — never below the published-fee FLOOR, which no instrument of
    the kind can trade under. Otherwise it is the floor itself, declared as a
    lower bound.

    Matched on kind, venue (each kind has one venue here) and notional only —
    not on size or volatility, which no store carries per instrument; stated
    on the row. `crypto_rt` and `equity_rt` are the caller's own constants
    (the loop's `CLASS_COST["crypto"]` and `DEFAULT_COST`), passed in so each
    figure lives in one place.
    """
    if kind not in KINDS:
        raise CellCostMisuse(f"unknown kind {kind!r}; one of {KINDS}")
    if kind == "crypto":
        floor, floor_basis = float(crypto_rt), (
            "Kraken's published taker fee on both legs (the registry's own "
            "BTC-USD v2 figure), spread EXCLUDED")
    elif kind == "fx":
        bps = _fx_commission_floor_bps(symbol, _day(as_of), float(notional_usd))
        floor, floor_basis = bps / 1e4, (
            f"IBKR's published fx commission (0.20 bps, USD 2.00 minimum per "
            f"order; the registry's own fx builder) on both legs at USD "
            f"{float(notional_usd):,.0f} = {bps:.2f} bps, spread EXCLUDED — the "
            "4.00 bps class constant this replaces was 10.4x-11.3x below every "
            "measured pair (G20)")
    else:
        floor, floor_basis = None, (
            f"ISUS v2's rate on both legs, applied to a {kind} instrument it was "
            "never measured on: UNMEASURED here, and under R4 (c) a declared gap "
            "places no bound on the error in either direction")
    xs = sorted(float(x) for x in peers or ())
    if len(xs) >= PEER_MIN:
        n = len(xs)
        med = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0
        rt = max(med, floor) if floor is not None else med
        return KindInterim(rt, (
            f"MATCHED interim: the median of {n} same-day venue-measured {kind} "
            f"round trips at USD {float(notional_usd):,.0f} = {med * 1e4:.2f} bps "
            f"(range {xs[0] * 1e4:.1f}-{xs[-1] * 1e4:.1f}; Novy-Marx & Velikov "
            "2016's matched imputation, matched on kind, venue and notional "
            "only)" + (f", floored at {floor * 1e4:.2f} bps — {floor_basis}"
                       if floor is not None else "")))
    if floor is not None:
        return KindInterim(floor, (
            f"FLOOR, a LOWER BOUND: {floor_basis}; fewer than {PEER_MIN} "
            f"same-day {kind} measurements ({len(xs)}) to impute from"))
    return KindInterim(float(equity_rt), floor_basis)


# ─────────────────────────────────────────────────────────── the record

def cost_record(*, cost: float, source: str, basis: str) -> dict:
    """The charged cost as a judged row carries it (health ask item 1: *"the
    charged cost per judged cell, bps and basis, as the judge used them"*)."""
    return {"round_trip_bps": round(float(cost) * 1e4, 6),
            "notional_usd": float(CREATION_NOTIONAL_USD),
            "source": str(source), "basis": str(basis),
            "t2_priceable": source == REGISTRY}


def registration_need(*, run_on: str, instrument: str, interval: str,
                      strategy_id: str, family: str, source: str,
                      basis: str) -> Optional[dict]:
    """The row a PASS writes when T2 cannot price it, or None when it can."""
    if source == REGISTRY:
        return None
    return {"run_on": str(run_on), "instrument": str(instrument),
            "interval": str(interval), "strategy_id": str(strategy_id),
            "family": str(family), "cost_source": str(source),
            "basis": str(basis)[:600],
            "act": (f"register a dated cost schedule for {instrument} at its "
                    "trade venue in execution/cost_registry (a measurement "
                    "act; the registry changes only by a dated commit) — "
                    "until then this pass is refused at T2")}


def _jsonl(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def open_registration_needs(*, on, root: str = ".", registry=None,
                            share_prices: Optional[Dict[str, float]] = None
                            ) -> List[dict]:
    """ONE entry per INSTRUMENT still unpriceable as of `on`, never one per
    strategy — from creation's own pass rows AND T2's ABSENT refusals.

    Re-checked against the registry as of `on`: an instrument registered
    since its pass drops out by itself, so nothing here needs closing by hand.
    Each entry names what the registration unblocks (the strategy ids).
    """
    needs: Dict[str, dict] = {}

    def add(inst, sid, origin, run_on):
        e = needs.setdefault(inst, {"instrument": inst, "strategies": [],
                                    "origins": [], "first_seen": run_on})
        if sid and sid not in e["strategies"]:
            e["strategies"].append(sid)
        if origin not in e["origins"]:
            e["origins"].append(origin)
        if run_on and (not e["first_seen"] or run_on < e["first_seen"]):
            e["first_seen"] = run_on

    for r in _jsonl(os.path.join(root, "data", "loop_state",
                                 REGISTRATION_NEEDS_BASENAME)):
        add(str(r.get("instrument") or ""), str(r.get("strategy_id") or ""),
            "creation pass", str(r.get("run_on") or "")[:10])
    t2 = os.path.join(root, "data", "tester", "t2_status.json")
    if os.path.exists(t2):
        with open(t2, encoding="utf-8") as fh:
            status = (json.load(fh) or {}).get("status") or {}
        rows = status.items() if isinstance(status, dict) else enumerate(status)
        for sid, row in rows:
            why = str((row or {}).get("why") or "")
            if (row or {}).get("state") == "REFUSED" and "cost dial ABSENT" in why:
                start = why.find("for '")
                inst = why[start + 5: why.find("'", start + 5)] if start >= 0 else ""
                if inst:
                    add(inst, str(sid), "T2 refusal", "")
    out = []
    prices = share_prices or {}
    for inst in sorted(needs):
        if not inst:
            continue
        rc = registry_cost(inst, as_of=on, share_price_usd=prices.get(inst),
                           registry=registry)
        if rc.priced:
            continue
        e = dict(needs[inst])
        e["reason"] = rc.reason
        e["act"] = (f"register a dated cost schedule for {inst} at its trade "
                    "venue (execution/cost_registry); unblocks "
                    f"{len(e['strategies'])} strateg"
                    f"{'y' if len(e['strategies']) == 1 else 'ies'}")
        out.append(e)
    return out
