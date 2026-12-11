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
from adaptive_apex.execution.kappa_estimate import walk_decision  # noqa: E402
from adaptive_apex.prospecting.cost_coverage import (  # noqa: E402
    BLOCK_NOTIONAL_USD, REGISTRY,
)
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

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


class RegistryCharge:
    """F12 / CL-361 (a+), RATIFIED 2026-11-17 (ledger 3070381a): the station's
    per-order charge on a registry-priced cell.

    Each change d of p-bar is one order of value ``|d| x E`` (E the station's
    running equity, starting at `notional`), charged the registry's own
    per-side cost FOR THAT VALUE — BUY for an increase, SELL_TO_CLOSE for a
    decrease, the schedule the dial matched at the creation notional. It is
    the registry resolved per order, never a decomposition of it: a two-point
    ``F + k·v`` failed R8 on the US names (USD 0.068 an order,
    research/R-F12-station-four-step.md §8), and a second copy of a rate is
    what R-002 forbids. Resolutions are memoised on the cent, the registry's
    display precision, so one value is resolved once."""

    kind = "registry"
    equity_dependent = True

    def __init__(self, *, registry, instrument: str, venue: str,
                 account_class: str, on: date, known_by: date,
                 share_price_usd: Optional[float], schedule: str,
                 notional: float = CREATION_NOTIONAL_USD):
        if notional is None or float(notional) <= 0:
            raise CellCostMisuse("a positive notional is required")
        self.registry = registry
        self.instrument = instrument
        self.venue = venue
        self.account_class = account_class
        self.on = on
        self.known_by = known_by
        self.share_price_usd = share_price_usd
        self.schedule = schedule
        self.notional = float(notional)
        self._bps: dict = {}

    def side_bps(self, value_usd: float, buy: bool) -> float:
        key = (round(value_usd, 2), buy)
        if key not in self._bps:
            est = self.registry.resolve(
                instrument_id=self.instrument, venue_id=self.venue,
                account_class=self.account_class,
                side="BUY" if buy else "SELL_TO_CLOSE",
                size_usd=max(key[0], 0.01), as_of_timestamp=self.on,
                known_by=self.known_by, share_price_usd=self.share_price_usd)
            self._bps[key] = float(est.total_bps)
        return self._bps[key]

    def usd(self, value_usd: float, buy: bool) -> float:
        """The per-side cost of an order of `value_usd`, in USD."""
        if value_usd <= 0:
            return 0.0
        return self.side_bps(value_usd, buy) * 1e-4 * value_usd

    def fraction(self, d: float, equity_multiple: float) -> float:
        """The charge for change `d` as a fraction of the station's equity,
        ``notional x equity_multiple`` at the start of the bar."""
        e = self.notional * equity_multiple
        return self.usd(abs(d) * e, d > 0) / e

    def record(self) -> dict:
        return {"kind": self.kind, "schedule": self.schedule,
                "venue": self.venue, "account_class": self.account_class,
                "instrument": self.instrument, "as_of": str(self.on),
                "known_by": str(self.known_by),
                "share_price_usd": self.share_price_usd,
                "notional": self.notional}


def order_charge(symbol: str, *, as_of, round_trip: float,
                 share_price_usd: Optional[float] = None,
                 notional_usd: float = CREATION_NOTIONAL_USD, registry=None):
    """The station's charge for a cell (F12 / CL-361 (a+)).

    A cell the registry prices gets `RegistryCharge`, the registry per order.
    Any other cell (a venue block, the declared interim) has one scalar
    round trip and no size structure the estate has measured, so it gets
    `spec_ensemble.ProportionalCharge(round_trip)`: the old arithmetic,
    exactly. *Provisional reading (S10), surfaced in the F12 hand-off:* the
    ruling names the registry; where there is none the scalar is charged as a
    rate, never given a minimum nobody registered."""
    from adaptive_apex.research.spec_ensemble import ProportionalCharge
    from adaptive_apex.testing.cost_dial import (
        CostDial, CostDialMisuse, resolve_cost_dial,
    )
    reg = registry if registry is not None else _default_registry()
    try:
        d = resolve_cost_dial(instrument=symbol, on=_day(as_of),
                              notional_usd=float(notional_usd),
                              share_price_usd=share_price_usd, registry=reg)
    except CostDialMisuse:
        d = None
    if not isinstance(d, CostDial):
        return ProportionalCharge(round_trip)
    return RegistryCharge(
        registry=reg, instrument=d.matched_as, venue=d.venue,
        account_class=d.account_class, on=_day(d.as_of),
        known_by=_day(d.known_by), share_price_usd=share_price_usd,
        schedule=f"{d.schedule_id}@{d.schedule_version}",
        notional=notional_usd)


# ─────────────────────────────────────────────────────────── the fallback leg

@dataclass(frozen=True)
class KindInterim:
    round_trip: float                    # fraction
    basis: str


@lru_cache(maxsize=4096)
def _fx_commission_floor_bps(symbol: str, day: date, notional_usd: float) -> float:
    """IBKR's published fx commission, both legs, at the notional — computed by
    the registry's OWN fx builder on a scratch registry, spread set to zero,
    on the registry's MINIMUM form (max(USD 2.00, 0.20 bps) a side; CL-300's
    move, `minimum_form`, so no figure is re-typed here). Until CL-329
    (2026-10-19) this built the builder's default ADD form and over-stated the
    round trip by exactly 0.40 bps wherever the minimum binds (8.4 against the
    published 8.0 at USD 5,000). A correction restates the past: the minimum
    form is read at every date, as the registry reads its own restated rows."""
    from adaptive_apex.execution.cost_registry import (
        CostRegistry, fx_cross_ibkr_interim, minimum_form,
    )
    reg = CostRegistry()
    reg.register(minimum_form(fx_cross_ibkr_interim(symbol, 0.0, effective_from=day,
                                                    recorded_at=day)))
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
            # CL-433 (RULED, ledger addendum 965 and its dated note of
            # 2026-10-28): the walk is charged PER INSTRUMENT by R-CL216-3's
            # rule at the instrument's own clean kappa bound — P3 adds half
            # the one-read buy-side walk at this notional, P1 adds nothing.
            # Only a Kraken touch block carries a kappa decision; one with no
            # declared bound is P1 with the stated gap. The decision is
            # DECLARED (`kappa_estimate.WALK_CHARGE`), never read from the
            # live store here.
            dec = ({"design": "P1", "fraction": 0.0, "why": ""}
                   if str(block.get("venue") or "").lower() != "kraken"
                   else walk_decision(block.get("instrument")))
            walk = (snap.get("walk_bps") if isinstance(snap, dict)
                    and snap.get("filled") else None)
            if dec["fraction"] and walk is not None:
                add = dec["fraction"] * max(float(walk), 0.0)
                return rt + add / 1e4, (
                    f"the TOUCH round trip {rt * 1e4:.2f} bps (a LOWER BOUND, "
                    f"R-CL216-2) PLUS {dec['fraction']:g} of the one-read "
                    f"buy-side walk at USD {n:,.0f} ({add:.2f} bps) — "
                    + dec["why"] + " — "
                    + touch_snapshot_note(snap, n,
                                          charged_fraction=dec["fraction"]))
            gap = dec["why"]
            if dec["fraction"]:
                # Decided P3, but the one read holds no walk to charge a
                # share of: the touch, and the sentence says why.
                gap = (f"{dec['design']} decided, but the one book read gives "
                       f"no walk at USD {n:,.0f} to charge: the touch alone. "
                       + dec["why"])
            return rt, (
                f"carried unchanged: the TOUCH round trip, a LOWER BOUND at "
                f"USD {n:,.0f} (R-CL216-2) — "
                + touch_snapshot_note(snap, n)
                + (" — " + gap if gap else ""))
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


# ─────────────────────────────────────────────── the equity derivation (CL-224)

#: Where the loop's caches live, and the writer's own filename convention
#: (`symbol.replace("/", "-").replace(".", "_")`, read in
#: `series/cache_provenance.py`). Overridable for a planted world.
CACHE_DIR = os.path.join("data", "cache")

#: The registry's OWN liquid/thin split for US names (the US-equity block in
#: `execution/cost_registry.py`: "THIN / OTC names (ADR on OTC, median ADV
#: under 1M shares) Roll-15m is the point"). Read here, never re-decided.
#: Since CL-284 (ruled, ledger addendum 765) it selects NO case: a liquid
#: name without a quote record takes the thin rule regardless of volume.
#: Kept because the derivation still REPORTS the split on its basis.
LIQUID_ADV_SHARES = 1_000_000.0

#: The account's own quote record — `scripts/ibkr_quote_spread.py`'s ledger
#: (an E-class live store, read only here). Where it holds regular-session
#: two-sided samples for the held name inside the derivation window, the
#: name is charged the registry's quote statistic (CL-284, addendum 765:
#: "commission plus the registry's statistic for it, with the live tick
#: floor beneath it"). Overridable for a planted world; the committed
#: fixture `tests/fixtures/ibkr_quote_spreads_us_2026-09-30.jsonl` is the
#: 2026-09-30 slice of this file.
QUOTE_LEDGER = os.path.join("data", "health", "ibkr_quote_spreads.jsonl")

#: Fewer pooled regular-session samples than this and the quote record is
#: read as ABSENT (the thin rule applies). CHOSEN A PRIORI as the smallest
#: sample the registry itself has registered on (CHRW.US v2: n=5, one window
#: of 2026-09-30, `cost_registry.US_EQUITY_QUOTE_SPREADS_V2`); a smaller
#: record cannot be told from a single stale snapshot.
MIN_QUOTE_SAMPLES = 5

#: The window a derived spread is read over: the twelve months ending on the
#: cell's day — the registry's own derivation window length (2025-09-22 to
#: 2026-09-22), applied causally. A PRIORI on the length, which is the
#: registry's; nothing after `as_of` is read.
DERIVE_WINDOW_DAYS = 365

#: Fewer 15-minute closes than this and no spread is derived. A PRIORI: about
#: two weeks of a regular session (26 bars a day); below it Roll's test has
#: no power and the floor stands.
MIN_15M_CLOSES = 260

#: Where Roll is identified the charge is its ONE-SIDED 99% UPPER bound,
#: point + z x se, never the point. DESIGN 2 of 2, counted: design 1 charged
#: the point and the gate's pre-registered rule REJECTED it - an unbiased
#: estimator charges below the truth about half the time, and in the
#: low-volatility 5 bps worlds it was more permissive than the constant by
#: 32-42 points against a 2-point tolerance. CHOSEN A PRIORI from that
#: tolerance: a miss rate under 2% needs a one-sided level above 98%, and 99%
#: is the conventional one. The gate measures whether `spread_se_bps` actually
#: covers (the estimator flags `se_covers` False where it measured it not to).
ROLL_UPPER_Z = 2.326

#: US equities quote in USD 0.01 at or above USD 1 and USD 0.0001 below it —
#: SEC Regulation NMS Rule 612 (the sub-penny rule; PRIMARY, 17 CFR 242.612).
#: So ONE TICK is the narrowest spread that can be quoted: a TRUE lower bound
#: on the spread, which is what makes the floor below a floor.
def us_tick_usd(price: float) -> float:
    return 0.01 if price >= 1.0 else 0.0001


def _cache_file(symbol: str, suffix: str, cache_dir: Optional[str] = None) -> str:
    safe = str(symbol).replace("/", "-").replace(".", "_")
    return os.path.join(cache_dir or CACHE_DIR, f"{safe}_{suffix}.csv")


def _read_window(path: str, day: date, column: str) -> List[float]:
    """`column` from the cache rows dated inside the window ending at `day`."""
    return [v for _d, v in window_rows(path, day, column)]


def window_rows(path: str, day: date, column: str) -> List[tuple]:
    """`(date, value)` for exactly the rows `_read_window` consumes, in order:
    the one reader of the derivation window, so a fingerprint of these rows
    (`calibration_pins`, F10 / CL-1006) is the identity of the bytes a derived
    figure stood on, and never of a second, drifting reading of the file."""
    if not os.path.exists(path):
        return []
    import csv
    from datetime import timedelta
    lo = (day - timedelta(days=DERIVE_WINDOW_DAYS)).isoformat()
    hi = day.isoformat()
    out = []
    from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
    with open_shared(path, "utf-8") as fh:
        for r in csv.DictReader(fh):
            d = str(r.get("date") or "")[:10]
            # [as_of - 365 days, as_of): the registry's own window form
            # (2025-09-22 to 2026-09-22, end exclusive) - nothing dated on or
            # after the cell's day is read.
            if lo <= d < hi:
                try:
                    out.append((str(r.get("date")), float(r[column])))
                except (KeyError, TypeError, ValueError):
                    continue
    return out


def us_route(symbol: str, trade_via: Optional[str] = None) -> Optional[str]:
    """The US-listed instrument the account would HOLD, or None.

    The symbol itself where it is `.US`; else the first leg of an equity
    trade route (`XAUUSD.FOREX` -> `GLD.US`), which is the instrument whose
    price, tick and fees apply. A route naming a venue (`@`) changes nothing.
    """
    if str(symbol).upper().endswith(".US"):
        return str(symbol)
    route = str(trade_via or "").strip()
    if route and "@" not in route:
        first = route.split("/")[0].strip()
        if first.upper().endswith(".US"):
            return first
    return None


@dataclass(frozen=True)
class EquityDerivation:
    """One unregistered US equity's interim, with every input it stood on."""
    round_trip: float               # fraction, all-in at the notional
    floor: float                    # fraction: commission + fees + one tick
    case: str                       # QUOTE_<STAT> | THIN_ROLL | FLOOR_OR_CONSTANT
    basis: str
    held: str                       # the instrument whose price and fees apply
    share_price: float
    spread_bps: Optional[float]
    adv_shares: Optional[float]
    quote_n: Optional[int] = None   # pooled RTH samples the QUOTE case stood on


@lru_cache(maxsize=8192)
def _us_tiered_round_trip_bps(held: str, day: date, notional_usd: float,
                              share_price: float, spread_bps: float,
                              floor_tick_usd: float = 0.0) -> float:
    """Both legs through the registry's OWN US-equity builder on a scratch
    registry — the same arithmetic the four registered names resolve by, so
    no fee is re-typed here (R-002). `floor_tick_usd` > 0 hands the schedule
    the registry's own LIVE tick floor (`CostSchedule.spread_floor_tick_usd`,
    R-F81-1): the point charged is max(spread_bps, one tick at the lookup
    price), priced by the registry and never re-derived here."""
    import dataclasses
    from adaptive_apex.execution.cost_registry import (
        CostRegistry, us_equity_ibkr_tiered,
    )
    s = us_equity_ibkr_tiered(held, float(spread_bps), 0.0,
                              spread_floor_tick_usd=float(floor_tick_usd))
    s = dataclasses.replace(s, effective_from=day, recorded_at=day)
    reg = CostRegistry()
    reg.register(s)
    tot = 0.0
    for side in ("BUY", "SELL_TO_CLOSE"):
        tot += reg.resolve(instrument_id=held, venue_id="ibkr",
                           account_class="retail_spot", side=side,
                           size_usd=float(notional_usd), as_of_timestamp=day,
                           known_by=day, share_price_usd=float(share_price)
                           ).total_bps
    return tot


def quote_record(held: str, day: date, quote_ledger: Optional[str] = None,
                 *, min_samples: int = MIN_QUOTE_SAMPLES, session_kw: Optional[dict] = None):
    """The held name's pooled regular-session quote summary over the
    derivation window `[day - DERIVE_WINDOW_DAYS, day)`, or None where the
    ledger is absent, holds no run for the name in the window, or holds
    fewer than `min_samples` counted samples. Delayed samples are read (the
    account has no US realtime entitlement, CL-286) by the same reader the
    registry's v2 rows stand on; realtime samples, if any ever land, are
    pooled with them. Nothing dated on or after `day` is read.

    `session_kw` (F94 / CL-331): the reader's session for a NON-US venue
    (`tz_name`, `session`, `delay_minutes`), from `non_us_quote_session`;
    None keeps the US regular session, unchanged."""
    from datetime import timedelta
    from adaptive_apex.execution.spread_estimate import quote_rth_window_summary
    from adaptive_apex.execution.ibkr_listing import stored_row_is_other_listing
    path = quote_ledger or QUOTE_LEDGER
    if not os.path.exists(path):
        return None
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            # F90 / CL-1364: a run whose own conid_source names another
            # listing than the held name's suffix is not the held name's quote.
            if (isinstance(r, dict) and r.get("symbol") == held
                    and not stored_row_is_other_listing(r)):
                rows.append(r)
    if not rows:
        return None
    lo = (day - timedelta(days=DERIVE_WINDOW_DAYS)).isoformat()
    hi = day.isoformat()
    counted = [q for q in (quote_rth_window_summary(rows, symbol=held, start=lo,
                                                    end=hi, grade=g, **(session_kw or {}))
                           for g in ("D", "R")) if q.n > 0]
    if not counted:
        return None
    q = counted[0] if len(counted) == 1 else _merge_quote_summaries(counted)
    if q.n < min_samples:
        return None
    return q


def _merge_quote_summaries(qs):
    """Pool the delayed and realtime summaries of ONE name over ONE window.
    The summaries carry order statistics, not samples, so the merge takes
    the CONSERVATIVE statistic of each (the larger p90 / max / median, the
    smaller min) and sums the counts — stated on the basis. No realtime
    sample lands on this account today (CL-286), so this branch is
    exercised by its test, never yet by data."""
    import dataclasses
    base = max(qs, key=lambda q: q.n)
    return dataclasses.replace(
        base, grade="mixed", n=sum(q.n for q in qs),
        windows=tuple(sorted(set().union(*(set(q.windows) for q in qs)))),
        min_bps=min(q.min_bps for q in qs), max_bps=max(q.max_bps for q in qs),
        median_bps=max(q.median_bps for q in qs), p75_bps=max(q.p75_bps for q in qs),
        p90_bps=max(q.p90_bps for q in qs),
        excluded_outside_session=sum(q.excluded_outside_session for q in qs),
        excluded_one_sided=sum(q.excluded_one_sided for q in qs),
        basis=base.basis + "; delayed and realtime grades pooled by the "
        "conservative order statistic of each (the larger p90, the smaller min)")


def derive_us_equity(symbol: str, *, as_of, equity_rt: float,
                     trade_via: Optional[str] = None,
                     share_price_usd: Optional[float] = None,
                     notional_usd: float = CREATION_NOTIONAL_USD,
                     cache_dir: Optional[str] = None,
                     quote_ledger: Optional[str] = None) -> Optional[EquityDerivation]:
    """The interim for an UNREGISTERED US equity, derived from its own data by
    the registry's own rule — or None where it is not a US route or no price
    can be read (the caller then keeps the declared constant).

    THE RULE (CL-224, R-CL224-1 ratified in addendum 757; AMENDED in its
    liquid case by CL-284, ruled in addendum 765 — the LIQUID_TICK case is
    REMOVED; research note `R-F10-COST-KNOWLEDGE-AND-BOUNDS.md` section 5 and section 11):
      * FLOOR, always: IBKR's published tiered commission and venue, SEC and
        FINRA fees at the held instrument's share price, both legs, plus ONE
        TICK of spread — Rule 612 forbids a narrower quote, so no order can
        cost less. This is the bound the constant never had.
      * QUOTE_<STAT> where the account's own quote record holds at least
        `MIN_QUOTE_SAMPLES` regular-session two-sided samples for the held
        name inside the window (`quote_record`): commission + the registry's
        quote statistic (`cost_registry.US_EQUITY_QUOTE_STATISTIC`, p90 —
        R-F81-2's method, the one AMD.US and CHRW.US v2 stand on) with the
        registry's LIVE one-tick floor beneath it (R-F81-1, applied by the
        registry's own schedule, never re-derived here). Volume plays no
        part: the quote is the measurement.
      * THIN_ROLL where Roll (1984) on its own 15-minute closes is
        IDENTIFIED (`spread_estimate.roll_identification`): commission + that
        spread at its one-sided 99% upper bound, the registry's rule for thin
        names (ATEYY, AIQUY) — REGARDLESS of known volume (addendum 765). For
        a LIQUID name this OVER-reads (Jahan-Parvar & Zikes 2023: low-frequency
        measures are biased UP where the spread is small against volatility)
        — the conservative direction, stated on the basis.
      * FLOOR_OR_CONSTANT otherwise: the larger of the floor and the old
        declared constant. Above the floor it is still UNMEASURED (R4 (c)),
        but it is no longer unbounded below, and a low-priced name whose
        per-share commission alone exceeds the constant is charged its
        commission.
    ~~LIQUID_TICK where the held instrument's median daily volume over the
    window is known and >= 1M shares: commission + one tick, the registry's
    own rule for liquid listed names (AMD, CHRW).~~ *(Struck 2026-10-17,
    CL-284: the registry refuted its own one-tick rule on 2026-10-16 — the
    account's delayed RTH quotes read AMD 3.65-9.61 bps and CHRW 11.43-16.11
    against ticks of 0.18 and 0.70 — and a floor published as the point is
    the permissive direction for every liquid cell the hunt judges.)*
    Calibrated on the four registered US names: at the registry's own v1
    window (2026-09-22, no quote known yet) the rule reproduces ATEYY 56.00
    bps and lands AMD and CHRW on the thin or fallback case; at v2's
    effective date (2026-10-16) it reproduces AMD 9.14 and CHRW 16.11 bps
    EXACTLY from the quote record. AIQUY's registered 14.91 is a raw Roll the
    identification test now refuses, so it lands on FLOOR_OR_CONSTANT —
    stated, an under-charge against the registry's figure.
    """
    held = us_route(symbol, trade_via)
    if held is None:
        return None
    day = _day(as_of)
    closes = _read_window(_cache_file(held, "15m", cache_dir), day, "value")
    px = float(share_price_usd) if (share_price_usd and held == symbol) else None
    if px is None:
        px = closes[-1] if closes else None
    if px is None or px <= 0:
        return None
    tick_bps = us_tick_usd(px) / px * 1e4
    floor_bps = _us_tiered_round_trip_bps(held, day, float(notional_usd), px,
                                          tick_bps)
    vols = _read_window(_cache_file(held, "ohlcv", cache_dir), day, "volume")
    vols = [v for v in vols if v > 0]
    adv = None
    if vols:
        vs = sorted(vols)
        adv = vs[len(vs) // 2]
    roll = roll_hi = None
    se_covers = None
    if len(closes) >= MIN_15M_CLOSES:
        from adaptive_apex.execution.spread_estimate import roll_identification
        ident = roll_identification(closes)
        if ident.identified:
            roll = float(ident.spread_bps)
            roll_hi = roll + ROLL_UPPER_Z * float(ident.spread_se_bps or 0.0)
            se_covers = ident.se_covers
    head = (f"DERIVED interim for unregistered {symbol}"
            + (f" (held as {held})" if held != symbol else "")
            + f" at share price {px:.4g}, USD {float(notional_usd):,.0f}: ")
    fl_note = (f"floor {floor_bps:.2f} bps = IBKR's published tiered "
               f"commission and venue/SEC/FINRA fees (the registry's own US "
               f"builder) + one tick {tick_bps:.2f} bps (Rule 612: no narrower "
               "quote exists)")
    adv_note = (f"; ADV {adv:,.0f} shares"
                + (" (>= 1M, the registry's liquid split - volume selects no "
                   "case since CL-284, addendum 765)" if adv >= LIQUID_ADV_SHARES
                   else " (< 1M)")
                if adv is not None else "; ADV UNKNOWN (no volume in its cache)")
    q = quote_record(held, day, quote_ledger)
    if q is not None:
        from adaptive_apex.execution.cost_registry import US_EQUITY_QUOTE_STATISTIC
        stat = US_EQUITY_QUOTE_STATISTIC
        point = float(q.statistic(stat))
        rt = max(_us_tiered_round_trip_bps(held, day, float(notional_usd), px,
                                           point, us_tick_usd(px)), floor_bps)
        return EquityDerivation(
            rt / 1e4, floor_bps / 1e4, f"QUOTE_{stat.upper()}",
            head + f"QUOTE RECORD: the account's own IBKR {q.grade} regular-"
            f"hours quotes, {q.n} samples pooled over {q.run_on}, min "
            f"{q.min_bps:.2f} / median {q.median_bps:.2f} / p90 {q.p90_bps:.2f} "
            f"/ max {q.max_bps:.2f} bps; charged at the registry's statistic "
            f"{stat} = {point:.2f} bps (R-F81-2's method, the one AMD.US and "
            f"CHRW.US v2 stand on) with the registry's live one-tick floor "
            f"{tick_bps:.2f} bps beneath it (R-F81-1): commission + spread = "
            f"{rt:.2f} bps; CL-284 (addendum 765); " + fl_note + adv_note
            + "; " + q.basis, held, px, point, adv, q.n)
    if roll is not None:
        rt = max(_us_tiered_round_trip_bps(held, day, float(notional_usd), px,
                                           roll_hi), floor_bps)
        return EquityDerivation(
            rt / 1e4, floor_bps / 1e4, "THIN_ROLL",
            head + f"Roll-15m IDENTIFIED on its own {len(closes)} closes, "
            f"spread {roll:.2f} bps, charged at its one-sided 99% upper bound "
            f"{roll_hi:.2f} bps (design 2; the point was REJECTED by the gate's "
            f"pre-registered rule): commission + spread = {rt:.2f} bps - the "
            "registry's thin-name estimator; where the name is in fact liquid "
            "this over-reads (Jahan-Parvar & Zikes 2023), the conservative "
            "direction"
            + ("; the estimator measured its se NOT to cover its dispersion "
               "here, so the 99% is nominal" if se_covers is False else "")
            + "; no quote record for the name in the window (CL-284: the thin "
            "rule applies regardless of volume); " + fl_note + adv_note,
            held, px, roll, adv)
    old = float(equity_rt) * 1e4
    rt = max(floor_bps, old)
    why = ("Roll-15m NOT identified" if len(closes) >= MIN_15M_CLOSES else
           f"only {len(closes)} 15-minute closes in the window (< "
           f"{MIN_15M_CLOSES})")
    return EquityDerivation(
        rt / 1e4, floor_bps / 1e4, "FLOOR_OR_CONSTANT",
        head + f"{why}, no quote record for the name in the window"
        + f": the larger of the floor and the declared constant "
        f"({old:.2f} bps, ISUS v2's rate on both legs) = {rt:.2f} bps. Above "
        "the floor this is UNMEASURED (R4 (c)); the floor is a true bound; "
        + fl_note + adv_note, held, px, None, adv)


# ─────────────────────────────────────── the non-US derivation (F82 / CL-282)

#: The listing currency's units per USD, read for ONE purpose: comparing a
#: per-order MINIMUM (set in the listing currency) with the rate at the
#: creation notional. DERIVED FROM DATA where the estate caches the USD cross
#: (its own daily series, the last close before the cell's day); `True` marks
#: a cross quoted as USD per unit, which is inverted.
_FX_PER_USD_SERIES = {"JPY": ("USDJPY.FOREX", False),
                      "CAD": ("USDCAD.FOREX", False),
                      "CHF": ("USDCHF.FOREX", False),
                      "SGD": ("USDSGD.FOREX", False),
                      "AUD": ("AUDUSD.FOREX", True),
                      "EUR": ("EURUSD.FOREX", True),
                      "GBP": ("GBPUSD.FOREX", True)}

#: Where no cross is cached. HKD: 7.75, the STRONG side of the HKMA's
#: convertibility band (7.75-7.85; PRIMARY, HKMA) - the side that makes the
#: HKD notional smallest, so the minimum binds soonest (the conservative
#: reading). KRW: 1,300, CHOSEN A PRIORI as a reading below the won's 2024-26
#: range, for the same reason. DKK is DERIVED: EUR per USD x 7.46038, ERM II's
#: central rate (PRIMARY, ECB).
_FX_PER_USD_A_PRIORI = {"HKD": 7.75, "KRW": 1300.0}
_DKK_PER_EUR = 7.46038

#: ~~Whether the derivation CHARGES one currency conversion a leg. FALSE, and~~
#: ~~PROVISIONAL (R-CL282-2) ... One word reverts it.~~
#: ~~CHARGE_FX_CONVERSION = False~~
#:
#: *RETIRED 2026-10-26 by F93 / CL-330 (ruling 838: "charge it in creation AND
#: the registry in one act").* R-CL282-2 kept creation consistent with a
#: registry that charged no conversion. The registry now does, so a flag here
#: that could flip creation ALONE would be the very disagreement R-CL282-2
#: existed to prevent. The ONE switch for both is
#: `execution/account_conversion.CONVERSION_CHARGED`, and the conversion is
#: charged ONCE per cell by `conversion_for_cell` below - never inside a fee
#: derivation, so a fee figure and a peer median stay fees.


#: The suffixes whose listing currency is fixed by the exchange, for an
#: instrument the registry does not cover (the registry's own declared
#: `LISTING_CURRENCY` is read first). R1: .US is USD (every US listing); .LSE
#: and .L are GBP/GBX (the account's own ISUS and SGLN.LSE what-ifs priced in
#: GBP, `data/health/ibkr_cost_previews.jsonl`); every exchange in
#: `NON_US_EQUITY_TIERED` carries its own `currency`, read from that table.
_SUFFIX_CURRENCY = {"US": "USD", "LSE": "GBP", "L": "GBP"}


def listing_currency(symbol: str, *, trade_via: Optional[str] = None,
                     registry=None) -> tuple:
    """(the currency a buy of `symbol` pays, its basis) - or ("", reason) where
    nothing declares it. Registry first, then the exchange, then an fx pair's
    QUOTE currency; a metal routed through an exchange product takes the
    product's listing (`cost_kind`'s own trade-route reading)."""
    from adaptive_apex.execution.cost_registry import (
        LISTING_CURRENCY, NON_US_EQUITY_TIERED, listing_currency_of,
    )
    sym = str(symbol)
    route = str(trade_via or "").strip()
    if route and "@" not in route:
        first = route.split("/")[0].strip()
        if first and first != sym:
            c, b = listing_currency(first, registry=registry)
            if c:
                return c, f"via its trade route {first}: {b}"
    reg = registry if registry is not None else _default_registry()
    for s in reg.schedules:
        if s.instrument_id == sym and listing_currency_of(s):
            return listing_currency_of(s), "the registry's declared listing currency"
    if sym in LISTING_CURRENCY:
        return LISTING_CURRENCY[sym], "the registry's declared listing currency"
    sfx = sym.rsplit(".", 1)[-1].upper() if "." in sym else ""
    if sfx in _SUFFIX_CURRENCY:
        return _SUFFIX_CURRENCY[sfx], f"the {sfx} exchange lists in it"
    if sfx in NON_US_EQUITY_TIERED:
        return NON_US_EQUITY_TIERED[sfx].currency, f"the {sfx} exchange lists in it"
    if sfx == "FOREX" and len(sym.split(".")[0]) == 6:
        return sym[3:6].upper(), "an fx pair's QUOTE currency, which a buy of the base pays"
    if sfx == "CC" and "-" in sym:
        return sym.split(".")[0].rsplit("-", 1)[-1].upper(), "the crypto pair's quote currency"
    return "", f"no listing currency is declared for {sym}"


def conversion_for_cell(symbol: str, *, kind: str, as_of,
                        notional_usd: float = CREATION_NOTIONAL_USD,
                        trade_via: Optional[str] = None, registry=None):
    """The currency conversion a creation cell pays on a round trip at the
    notional - the SAME function the registry calls at lookup
    (`account_conversion`), on the venue the kind trades at (crypto on Kraken,
    everything else on IBKR), known by the cell's own day. Returns
    `(fraction, note)`. A cell priced from the REGISTRY never calls this: its
    figure already carries the leg, through T2's own oracle."""
    from adaptive_apex.execution import account_conversion as ac
    day = _day(as_of)
    venue = "kraken" if kind == "crypto" else "ibkr"
    ccy, ccy_basis = listing_currency(symbol, trade_via=trade_via, registry=registry)
    rt = ac.round_trip_bps(venue=venue, account_class="retail_spot",
                           listing_currency=ccy, asset_class=kind,
                           size_usd=float(notional_usd), known_by=day)
    if rt.bps:
        note = (f"+ currency conversion {rt.bps:.2f} bps a round trip at USD "
                f"{float(notional_usd):,.0f} (listed in {ccy}: {ccy_basis}; "
                f"{rt.note}; F93, ruling 838)")
    else:
        note = (f"currency conversion 0 ({rt.note}"
                + (f"; {rt.gap}" if rt.gap else "") + ")")
    return rt.bps / 1e4, note


def _local_per_usd(ccy: str, day: date, cache_dir: Optional[str] = None):
    """(units of `ccy` per USD, basis) or (None, reason)."""
    if ccy in _FX_PER_USD_A_PRIORI:
        return _FX_PER_USD_A_PRIORI[ccy], f"{ccy} per USD {_FX_PER_USD_A_PRIORI[ccy]:g} (a priori)"
    if ccy == "DKK":
        eur, b = _local_per_usd("EUR", day, cache_dir)
        if eur is None:
            return None, b
        return eur * _DKK_PER_EUR, f"DKK per USD {eur * _DKK_PER_EUR:.4g} (EUR x ERM II central)"
    if ccy not in _FX_PER_USD_SERIES:
        return None, f"no USD rate for {ccy}"
    sym, invert = _FX_PER_USD_SERIES[ccy]
    xs = _read_window(_cache_file(sym, "daily", cache_dir), day, "value")
    xs = [x for x in xs if x > 0]
    if not xs:
        return None, f"no {sym} close before {day}"
    v = 1.0 / xs[-1] if invert else xs[-1]
    return v, f"{ccy} per USD {v:.6g} ({sym} last close before {day})"


@lru_cache(maxsize=256)
def _fx_conversion_round_trip_bps(day: date, notional_usd: float) -> float:
    """One EXPLICIT currency conversion a leg, both legs, at IBKR's published fx
    tier on its MINIMUM form (max(USD 2.00, 0.20 bps); CL-300): the explicit
    route converting back after every close. A REFERENCE price printed on the
    non-US derivation's basis; what creation CHARGES is `conversion_for_cell`
    (the account's route, proceeds held - ruling 839). F93 (2026-10-26): read
    from `account_conversion.explicit_order_bps`, the one owner of the explicit
    price, which builds it from the registry's own fx builder; no figure is
    re-typed. `day` is kept for its callers and changes nothing."""
    from adaptive_apex.execution.account_conversion import explicit_order_bps
    return 2.0 * explicit_order_bps(float(notional_usd))


def non_us_exchange(symbol: str) -> Optional[str]:
    """The vendor suffix naming a non-US exchange the fee table carries, or None."""
    from adaptive_apex.execution.cost_registry import NON_US_EQUITY_TIERED
    sfx = str(symbol).rsplit(".", 1)[-1].upper() if "." in str(symbol) else ""
    return sfx if sfx in NON_US_EQUITY_TIERED else None


#: F94 / CL-331 (R-F94-1, PROVISIONAL under ledger note 0766b79b; research note
#: `research/R-F94-1-roll-print-bounce-four-steps.md`): IBKR's delayed data is
#: *"10-15 minute delayed"* (IBKR TWS API documentation, "Delayed streaming
#: data", grade B, IBKR sells the subscriptions). A delayed sample is shifted
#: back the LONGER delay and the session's close is pulled in by the
#: difference, so a sample is counted only where its quote's own time lies in
#: the session under EITHER delay - the conservative reading of the vendor's
#: own range, not a chosen number.
IBKR_DELAY_RANGE_MINUTES = (10, 15)

#: The quote session of a NON-US venue, by vendor suffix: where the account's
#: delayed quotes for a name there are COUNTED. Deliberately NOT
#: `bar_completeness.EQUITY_SUFFIX_VENUE`: that map decides a daily bar's
#: completeness from the venue's closing-auction END, and `.CO` is withheld
#: from it by CL-62's ruling (ledger note fe8a297e) until that end has a
#: published upper bound; a quote is counted only inside CONTINUOUS trading,
#: which needs no auction bound. So this map re-opens nothing.
#:   * LSE: the registered `lse` calendar's own hours, read from
#:     `runtime/session_calendar.build_default_session_calendar` (LSE's
#:     published 08:00-16:30 Europe/London), never restated here.
#:   * CO: DERIVED FROM DATA, grade D - no Nasdaq Copenhagen page could be
#:     read on 2026-11-20 (every fetch timed out). The vendor's own 15-minute
#:     bars for GMAB.CO and NOVO-B.CO, 2025-11-20..2026-11-20 in
#:     Europe/Copenhagen time, open at 09:00-09:10 and close at 16:45-16:55 on
#:     every day but one each; [09:10, 16:45) is the span inside every such
#:     day. It carries no holiday list: a holiday quote is closed-market and
#:     wider (the 274.4 bps indicative of 2026-09-27), so the gap errs toward
#:     over-charging. A stated gap.
NON_US_QUOTE_SESSIONS: Dict[str, tuple] = {
    "LSE": ("calendar", "lse"),
    "CO": ("Europe/Copenhagen", ((9, 10), (16, 45))),
}


def non_us_quote_session(symbol: str) -> Optional[dict]:
    """The quote reader's keywords (`tz_name`, `session`, `delay_minutes`)
    for a non-US name, or None where its venue has no quote session stated
    (its quotes are then not read, as before F94)."""
    sfx = str(symbol).rsplit(".", 1)[-1].upper() if "." in str(symbol) else ""
    spec = NON_US_QUOTE_SESSIONS.get(sfx)
    if spec is None:
        return None
    if spec[0] == "calendar":
        from adaptive_apex.runtime.session_calendar import build_default_session_calendar
        vc = build_default_session_calendar().for_venue(spec[1])
        tz = vc.timezone
        (o, c) = ((vc.open_time.hour, vc.open_time.minute),
                  (vc.close_time.hour, vc.close_time.minute))
    else:
        tz, (o, c) = spec
    lo_d, hi_d = IBKR_DELAY_RANGE_MINUTES
    close_min = c[0] * 60 + c[1] - (hi_d - lo_d)
    return {"tz_name": tz, "session": (tuple(o), (close_min // 60, close_min % 60)),
            "delay_minutes": hi_d}


def containment(symbol: str, day: date, cache_dir: Optional[str] = None) -> Optional[tuple]:
    """(closes outside the session's official [low, high], closes read) for
    the name's 15-minute series over the derivation window, against its own
    daily ohlcv cache; None where either cache is absent. STATED on a
    THIN_ROLL basis, never a decision (R-F94-1 step 3: no source bounds it):
    vendor bars printing outside the exchange's official range are the
    signature of per-bar error that Roll reads as a spread (CL-331)."""
    import csv
    from datetime import timedelta
    from adaptive_apex.runtime.durable_replace import open_shared
    p15, pd = _cache_file(symbol, "15m", cache_dir), _cache_file(symbol, "ohlcv", cache_dir)
    if not (os.path.exists(p15) and os.path.exists(pd)):
        return None
    lo = (day - timedelta(days=DERIVE_WINDOW_DAYS)).isoformat()
    hi = day.isoformat()
    rng = {}
    with open_shared(pd, "utf-8") as fh:
        for r in csv.DictReader(fh):
            d = str(r.get("date") or "")[:10]
            if lo <= d < hi:
                try:
                    rng[d] = (float(r["low"]), float(r["high"]))
                except (KeyError, TypeError, ValueError):
                    continue
    n = out = 0
    with open_shared(p15, "utf-8") as fh:
        for r in csv.DictReader(fh):
            d = str(r.get("date") or "")[:10]
            if d not in rng:
                continue
            try:
                v = float(r["value"])
            except (KeyError, TypeError, ValueError):
                continue
            n += 1
            if not (rng[d][0] <= v <= rng[d][1]):
                out += 1
    return (out, n) if n else None


def _containment_note(symbol: str, day: date, cache_dir: Optional[str]) -> str:
    c = containment(symbol, day, cache_dir)
    if c is None:
        return "; containment UNREAD (no daily ohlcv cache beside the 15m series)"
    out, n = c
    return (f"; containment STATED, deciding nothing (F94 / CL-331): {out} of {n} 15m "
            f"closes ({100.0 * out / n:.1f}%) lie outside their session's official "
            "[low, high] - per-bar vendor error reads as Roll spread")


def derive_non_us_equity(symbol: str, *, as_of, equity_rt: float,
                         share_price_local: Optional[float] = None,
                         notional_usd: float = CREATION_NOTIONAL_USD,
                         cache_dir: Optional[str] = None,
                         quote_ledger: Optional[str] = None) -> Optional[EquityDerivation]:
    """The interim for an UNREGISTERED non-US equity, on CL-224's footing - or
    None where the exchange is not in the fee table, or a per-share commission
    (Canada) has no price to read (the caller keeps the declared constant).

    THE RULE (F82 / CL-282; research note `R-F82-non-us-equity-cost.md`):
      * FLOOR, always: the exchange's published tiered commission (the larger
        of the rate and, where per-share, the capped per-share figure; the
        minimum is LEFT OUT, since it only ever raises the commission) plus
        the levies charged on EVERY trade there, both legs. Everything left
        out is non-negative, so this is a TRUE lower bound.
      * FEES CHARGED: the floor's commission with the per-order MINIMUM
        applied at the creation notional, plus each CONDITIONAL tax (HK stamp
        duty, UK SDRT, French FTT, Korea's STT - each depends on what the
        security is, which no store records): the CONSERVATIVE inclusion,
        every condition named on the basis. One explicit currency
        conversion a leg is computed and printed for reference and is NOT
        added here: the conversion is charged ONCE per cell, for every
        source, by `conversion_for_cell` (F93, ruling 838, which replaced
        R-CL282-2).
      * THIN_ROLL where Roll (1984) on its own 15-minute closes is IDENTIFIED:
        fees + that spread at its one-sided 99% upper bound (CL-224's US thin
        rule; Roll is unit-free, so the listing currency enters nothing),
        never below the declared constant - DESIGN 2, because design 1 (the
        US form, with no such floor) was rejected by the gate's
        pre-registered rule on Canada's tiny per-share fee.
      * FEES_OR_CONSTANT otherwise: the larger of the fees and the old
        declared constant. The spread is UNMEASURED there (R4 (c)).
    ~~No quote record is read: the account's sampler covers no non-US name.~~
    *(F94 / CL-331, 2026-11-20, PROVISIONAL R-F94-1 under ledger note
    0766b79b:)* QUOTE_P90 FIRST where the name's venue has a stated quote
    session (`NON_US_QUOTE_SESSIONS`) and the account's quote record holds at
    least `MIN_QUOTE_SAMPLES` in-session two-sided samples in the window: fees
    + the registry's quote statistic, floored at the declared constant as
    THIN_ROLL is. A witness of the quoted spread replaces Roll, which on a
    vendor series carrying its own per-bar error reads that error as a spread
    (GMAB.CO and NOVO-B.CO, research/R-F94-roll-print-bounce.md). With no such
    record the rule is unchanged. A THIN_ROLL basis also STATES the series'
    containment (`containment`), deciding nothing.
    No tick floor: no per-exchange tick table is held (a stated gap; the
    floor is still a bound, as a tick is non-negative).
    """
    from adaptive_apex.execution.cost_registry import NON_US_EQUITY_TIERED
    ex = non_us_exchange(symbol)
    if ex is None:
        return None
    f = NON_US_EQUITY_TIERED[ex]
    day = _day(as_of)
    closes = _read_window(_cache_file(symbol, "15m", cache_dir), day, "value")
    px = float(share_price_local) if share_price_local else (closes[-1] if closes else None)
    if f.per_share_local and (px is None or px <= 0):
        return None
    per_usd, fx_basis = _local_per_usd(f.currency, day, cache_dir)
    rate = float(f.rate_bps)
    if f.per_share_local:
        ps = float(f.per_share_local) / float(px) * 1e4
        rate = max(rate, min(ps, f.max_frac * 1e4) if f.max_frac else ps)
    comm = rate
    min_note = "no minimum"
    if f.min_local:
        if per_usd is None:
            min_note = f"minimum {f.currency} {f.min_local:g} NOT compared ({fx_basis})"
        else:
            mb = f.min_local / (float(notional_usd) * per_usd) * 1e4
            comm = max(rate, mb)
            min_note = (f"minimum {f.currency} {f.min_local:g} = {mb:.2f} bps at the "
                        f"notional ({fx_basis}), " + ("BINDS" if mb > rate else "does not bind"))
    levies = 2.0 * float(f.levies_bps_side)
    floor_bps = 2.0 * rate + levies
    cond = 0.0
    cond_notes = []
    for name, bps, side, condition in f.conditional:
        legs = 2.0 if side == "BOTH" else 1.0
        cond += legs * float(bps)
        cond_notes.append(f"{name} {bps:g} bps ({'both legs' if legs == 2.0 else side}; "
                          f"applies to {condition})")
    conv = _fx_conversion_round_trip_bps(day, float(notional_usd))
    fees = 2.0 * comm + levies + cond
    head = (f"DERIVED interim for unregistered non-US {symbol} ({ex}, {f.currency}) "
            f"at USD {float(notional_usd):,.0f}: ")
    fee_note = (f"floor {floor_bps:.2f} bps = the tiered commission {rate:.3g} bps a side"
                + (f" (CAD {f.per_share_local:g} a share at {px:.4g})" if f.per_share_local else "")
                + f" + every-trade levies {f.levies_bps_side:g} bps a side, both legs (a "
                "TRUE lower bound: exchange and clearing fees and the tick are left out, "
                f"all non-negative); fees charged {fees:.2f} bps = commission {comm:.3g} "
                f"a side ({min_note}) + levies {levies:.2f} + conditional taxes {cond:.2f}"
                + (" [" + "; ".join(cond_notes) + "]" if cond_notes else "")
                + (f"; one explicit currency conversion a leg ({conv:.2f} bps at IBKR's "
                   "fx tier on its minimum form) is NOT charged here - the cell's "
                   "conversion is charged once, by cell_cost.conversion_for_cell on the "
                   "account's route (F93, ruling 838; R-CL282-2 retired)")
                + " - the conditional taxes are INCLUDED, the conservative direction; "
                "source: " + f.source
                + ("; VERIFY: grade-secondary" if f.verify else ""))
    qkw = non_us_quote_session(symbol)
    q = quote_record(symbol, day, quote_ledger, session_kw=qkw) if qkw is not None else None
    if q is not None:
        from adaptive_apex.execution.cost_registry import US_EQUITY_QUOTE_STATISTIC
        stat = US_EQUITY_QUOTE_STATISTIC
        point = float(q.statistic(stat))
        rt = max(fees + point, float(equity_rt) * 1e4)
        return EquityDerivation(
            rt / 1e4, floor_bps / 1e4, f"QUOTE_{stat.upper()}",
            head + f"QUOTE RECORD (F94 / CL-331, provisional R-F94-1): the account's "
            f"own IBKR {q.grade} quotes in the venue's continuous session, {q.n} samples "
            f"pooled over {q.run_on}, min {q.min_bps:.2f} / median {q.median_bps:.2f} / "
            f"p90 {q.p90_bps:.2f} / max {q.max_bps:.2f} bps; charged at the registry's "
            f"statistic {stat} = {point:.2f} bps, replacing Roll: fees + spread = "
            f"{fees + point:.2f} bps, floored at the declared constant "
            f"{float(equity_rt) * 1e4:.2f} = {rt:.2f} bps; " + fee_note + "; " + q.basis,
            symbol, float(px or 0.0), point, None, q.n)
    if len(closes) >= MIN_15M_CLOSES:
        from adaptive_apex.execution.spread_estimate import roll_identification
        ident = roll_identification(closes)
        if ident.identified:
            roll = float(ident.spread_bps)
            hi = roll + ROLL_UPPER_Z * float(ident.spread_se_bps or 0.0)
            # DESIGN 2 of 2, counted: never below the declared constant it
            # replaces. Design 1 (fees + bound alone, CL-224's US form) was
            # REJECTED by the gate's pre-registered clause (b): on Canada's
            # per-share fee (~3 bps a round trip) an identified 5 bps spread
            # left the charge below a world's unmodelled exchange fee where the
            # constant was not, on 4 of 945 worlds (worst excess 62.5 points).
            rt = max(fees + hi, float(equity_rt) * 1e4)
            return EquityDerivation(
                rt / 1e4, floor_bps / 1e4, "THIN_ROLL",
                head + f"Roll-15m IDENTIFIED on its own {len(closes)} closes, spread "
                f"{roll:.2f} bps, charged at its one-sided 99% upper bound {hi:.2f} bps "
                f"(CL-224's thin rule): fees + spread = {fees + hi:.2f} bps, floored at "
                f"the declared constant {float(equity_rt) * 1e4:.2f} (design 2; the "
                f"gate rejected design 1 on Canada) = {rt:.2f} bps"
                + ("; the estimator measured its se NOT to cover its dispersion here, "
                   "so the 99% is nominal" if ident.se_covers is False else "")
                + _containment_note(symbol, day, cache_dir)
                + "; " + fee_note, symbol, float(px or 0.0), roll, None)
    old = float(equity_rt) * 1e4
    rt = max(fees, old)
    why = ("Roll-15m NOT identified" if len(closes) >= MIN_15M_CLOSES else
           f"only {len(closes)} 15-minute closes in the window (< {MIN_15M_CLOSES})")
    return EquityDerivation(
        rt / 1e4, floor_bps / 1e4, "FEES_OR_CONSTANT",
        head + f"{why}: the larger of the fees and the declared constant ({old:.2f} "
        f"bps, ISUS v2's rate on both legs) = {rt:.2f} bps; the spread is UNMEASURED "
        "here (R4 (c)); " + fee_note, symbol, float(px or 0.0), None, None)


def kind_interim(kind: str, *, symbol: str, as_of, crypto_rt: float,
                 equity_rt: float, peers: Sequence[float] = (),
                 notional_usd: float = CREATION_NOTIONAL_USD,
                 trade_via: Optional[str] = None,
                 share_price_usd: Optional[float] = None,
                 derive_us: bool = False,
                 derive_non_us: bool = False) -> KindInterim:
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
    if kind in ("equity", "unknown") and derive_us:
        # CL-224: an unregistered US equity is DERIVED from its own data by the
        # registry's own rule, floored at its published commission plus one
        # tick. Only a non-US equity, or one with no readable price, still
        # falls to the declared constant below.
        #
        # OPT-IN (`derive_us=True`, which the creation loop passes): the
        # function's default contract - the declared constant, stated under
        # R4 (c) - is pinned by `tests/test_cell_cost.py` and is not edited to
        # fit this build (R3). A caller that wants the derivation says so.
        d = derive_us_equity(symbol, as_of=as_of, equity_rt=equity_rt,
                             trade_via=trade_via,
                             share_price_usd=share_price_usd,
                             notional_usd=notional_usd)
        if d is not None:
            return KindInterim(d.round_trip, d.basis)
    if kind in ("equity", "unknown") and derive_non_us:
        # F82 / CL-282: an unregistered NON-US equity on an exchange the
        # fee table carries is derived on CL-224's footing. OPT-IN, as
        # `derive_us` is, so the default contract and CL-224's own pin
        # (a non-US name under `derive_us` alone keeps the constant) do
        # not move; the creation loop passes both.
        d = derive_non_us_equity(
            symbol, as_of=as_of, equity_rt=equity_rt,
            share_price_local=share_price_usd if us_route(symbol, trade_via) is None else None,
            notional_usd=notional_usd)
        if d is not None:
            return KindInterim(d.round_trip, d.basis)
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
            "places no bound on the error in either direction. Reached only by "
            "a NON-US equity (no published schedule is registered for its "
            "venue) or one whose price cannot be read; a US route is derived "
            "(CL-224)")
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

#: F213 / CL-779 (G39 CP-PRICEABLE-SPAN), PROVISIONAL R-CL779-1: the convention
#: every creation cell's cost is charged under: ONE figure, resolved as of the
#: judgement day, charged to every bar of the series.
SPAN_CONVENTION = "decision_date"


def priced_span(*, instrument: str, dates, as_of, registry=None) -> dict:
    """How much of the series the judge consumed lies inside a registered
    schedule for this instrument: the priced span beside the available span
    (G39's Done cell). F213 / CL-779, PROVISIONAL R-CL779-1; the rule is the
    one pre-registered in `research/R-CL779-priceable-span.md` section 4 and
    passed by `scripts/mc_cl779_priced_span.py`.

    `registered_from` is the earliest `effective_from` among the schedules
    T2's own matcher (`testing.cost_dial._candidates`: exact spelling, then
    the crypto vendor alias) finds for the instrument, counting only schedules
    KNOWN by `as_of` (`recorded_at <= as_of`), and None where there is none.
    `priced_bars` counts the consumed dates on or after it, exactly, never a
    calendar share. RECORDED, never gating: it reads no cost and moves none.

    It says which question the charged figure answered (`convention`): what
    the trade would cost on the judgement day, charged to every bar. A
    decision-date figure charged to 1990 is not a figure measured in 1990,
    and before this block no judged row said so (research note section 1.2).
    """
    from adaptive_apex.testing.cost_dial import _candidates
    reg = registry if registry is not None else _default_registry()
    day = _day(as_of)
    days = [_day(d) for d in dates]
    _matched, cands = _candidates(reg, instrument)
    known = [s for s in cands if s.recorded_at <= day]
    reg_from = min((s.effective_from for s in known), default=None)
    priced = 0 if reg_from is None else sum(1 for d in days if d >= reg_from)
    avail = len(days)
    return {"convention": SPAN_CONVENTION,
            "charged_as_of": day.isoformat(),
            "registered_from": reg_from.isoformat() if reg_from else None,
            "series_first": min(days).isoformat() if days else None,
            "series_last": max(days).isoformat() if days else None,
            "available_bars": avail,
            "priced_bars": priced,
            "priced_share": (round(priced / avail, 6) if avail else None),
            "gates": False,
            "basis": ("F213 / CL-779, PROVISIONAL R-CL779-1: one figure "
                      "resolved as of charged_as_of and charged to every bar; "
                      "priced_bars are the consumed bars on or after the first "
                      "registered schedule for this instrument known by that "
                      "day. Bars before it were never priced by the registry: "
                      "their charge is the decision-day figure, not a "
                      "measurement of that era's cost")}


def cost_record(*, cost: float, source: str, basis: str,
                span: Optional[dict] = None) -> dict:
    """The charged cost as a judged row carries it (health ask item 1: *"the
    charged cost per judged cell, bps and basis, as the judge used them"*).

    F213 / CL-779: `span`, where the caller has the consumed series, is the
    `priced_span` block, carried under its own key so the four fields above
    are unchanged with or without it."""
    out = {"round_trip_bps": round(float(cost) * 1e4, 6),
           "notional_usd": float(CREATION_NOTIONAL_USD),
           "source": str(source), "basis": str(basis),
           "t2_priceable": source == REGISTRY}
    if span is not None:
        out["span"] = dict(span)
    return out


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
        for line in _jsonl_rows.lines(fh):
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
