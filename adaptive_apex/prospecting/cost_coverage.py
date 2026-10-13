r"""How much of what the fabric TARGETS can the cost registry actually price.

Raised by `G09 CP-FABRIC-COST` and built instead of it, on R3's own clause:
*"Where a build does not move the verdict, that is the finding — the gap was
misidentified or is larger than the build. Record it rather than building again
on the same reading."*

WHAT WAS MEASURED, AND IT STOPPED THE ROW
===========================================
Ledger addendum 363 step 8: *"Fabric publishes the cost block onto
`data/prospecting/targeting_table.json` rows ... **Pin: a row without a cost
block is not passed to creation.**"*

Measured 2026-09-26, before building it:

      TARGETED     120 (instrument, venue) pairs on the fabric's hand-over
      REGISTERED    10 (instrument, venue) pairs in the cost registry
      INTERSECTION   0

**Not one instrument appears in both.** The registry holds BTC-USD, XRP-USD,
ISUS, three fx crosses and four US equities; the targeting table holds 109 other
Kraken crypto pairs and 11 European equities. So step 8's pin, implemented as
written, **hands creation ZERO rows.** That is not a gate tightening, it is an
outage, and it is why the row is not built.

  **It also explains something the estate never wrote down: why the creation
  judge uses a per-CLASS flat constant at all.** `scripts/loop_background.py`
  carries `CLASS_COST = {"crypto": 2 * 80.0 / 1e4, "forex": 2 * 2.0 / 1e4}` and
  `DEFAULT_COST`. That is not laziness — **it is the only thing that can price a
  120-row universe against a 10-row registry.** The flat constant is a symptom
  of this coverage gap, not an independent defect.

  And the crypto constant is not even wrong: `2 x 80 bps` is exactly the
  registry's own Kraken figure, re-confirmed against the venue on 2026-09-26
  (addendum 433). **The forex constant is the wrong one** — 4.00 bps against a
  registry measuring 24 to 67 — and that is `G20 CP-FX-JUDGE`, blocked on the
  `CP-RESCORE` stage.

WHAT THIS MODULE IS FOR
=========================
To make the number above **repeatable and visible in the estate** rather than a
figure in one session's transcript. It answers one question — *what fraction of
the targeted universe is priceable, and for the rest, why not* — so that:

  * `G09` becomes buildable the day coverage is non-zero, and the estate can see
    that day arrive rather than discover it;
  * a registration programme has a denominator. Every schedule is a MEASUREMENT
    act, so "register the targeted universe" is 120 measurement acts and that
    cost belongs in front of whoever decides it.

**IT GATES NOTHING AND DROPS NOTHING.** Every targeted row comes back with a
verdict, including the unpriceable ones, each carrying the registry's own refusal
message. A row silently missing from a coverage report reads as a row with no
cost, which is the error this whole programme exists to close.

THE TWO WAYS FORWARD, NEITHER OF THEM ENGINEERING'S TO CHOOSE
==============================================================
  1. **Grow the registry to cover what is targeted.** 120 schedules, each a
     measurement act with its own provenance, and `G06 CP-COST-CONFIG` now makes
     each one a data row rather than a code change.
  2. **Keep a declared fallback in creation**, with the flat constant named as an
     interim and its error bounded — which is what happens today, undeclared.

Both are surfaced. Neither is taken here.

*Dated note, 2026-10-13 — `CL-207`, the fold of F10's last open row.* Until
this date `coverage_for` asked the registry for the **BUY LEG ONLY** and
`cost_block`'s PRICED branch published that one leg as `round_trip_bps` and
`round_trip`. A field named for the round trip held half of one. The MEASURED
branch beside it published a genuine round trip (`all_in_round_trip_bps`), so
one key carried two units depending on which branch wrote it — R-002's shape
inside the module built to close R-002.

It never reached a decision: no targeted row has ever been registry-priced (the
comment under the R6 branch below says so in its own words), and
`scripts/loop_background.py` refuses a REGISTRY block outright. What was wrong
was the PUBLICATION, and that is what a block is.

Fixed by resolving both legs. What the fix adds that merely doubling the buy leg
would not:

  * **both legs priced separately**, because they are not symmetric — measured
    2026-10-13, doubling the buy leg understates the round trip by up to 17.9%
    (AMD.US at USD 100,000), always permissively, since SEC Section 31 and
    FINRA TAF are SELL-only;
  * **the legs published beside the round trip** (`buy_bps`, `sell_bps`), so a
    reader wanting Perold's one-way implementation-shortfall unit has it stated
    rather than halving a figure to get it;
  * **a round-trip floor that sums both legs' floors**, since the sell floor is
    the higher one on every US equity schedule;
  * **a round-trip band resolved only when both legs are**;
  * **no fallback to a leg**: a coverage row carrying only a buy leg publishes a
    declared reason, never a halved number.

`points_bps` and `floors_bps` keep their per-leg meaning and their tests: a
*point* is `cost_surface`'s word for one side, so the names were never wrong —
only the field that read them was.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Sequence, Tuple

PRICED = "PRICED"
ABSENT = "ABSENT"
NEEDS_SHARE_PRICE = "NEEDS_SHARE_PRICE"

#: A fourth status, added 2026-10-01 (`G09`, ledger addendum 487). The row has
#: no registry schedule, but the estate has MEASURED its cost at the venue —
#: `data/health/per_instrument_cost.jsonl`, 105 rows from Kraken's own public
#: book under Hussain's ruling (addendum 479).
#:
#: **IT IS STRICTLY JUNIOR TO `PRICED` AND IS CHECKED ONLY AFTER THE REGISTRY
#: REFUSES.** A registry schedule is a dated, ratified governance act resolved
#: bitemporally; a measured row is one day's observation of a public book. They
#: are not the same evidence and the report must not add them together.
#:
#: **AND IT IS NOT NECESSARILY A BAND.** ~~Addendum 485 measured that every one
#: of those 105 rows carries NO resolved width — the three samples were taken
#: 1.2 s apart and read the same book, so no dispersion was observed.~~
#: **CORRECTED 2026-10-02 (`G09`): that was true of the 485 sampling and is no
#: longer true of the store.** Re-measured over the newest row per instrument:
#: **38 of 105 carry a RESOLVED width and 67 do not**, the 67 failing on
#: `quoted_spread_width` because their samples still never moved. The point the
#: note was making SURVIVES and is why the split is kept — a row can be MEASURED
#: and still be unable to answer R6's *is this inside its own cost band* — but
#: the count is a majority, not all, and `tally`'s
#: `measured_with_resolved_width` is the live figure rather than this sentence.
MEASURED = "MEASURED"

#: The notionals a cost block is reported at. **R1 — chosen a priori, and the
#: reasoning is that each decade is one the estate's own evidence sits in:**
#:
#:   100      the ISUS fill actually placed at GBP 77 notional, where a flat
#:            commission dominated everything else (ledger SS32)
#:   1_000    `config/system.yaml`'s own `placeholder_notional_usd`
#:   10_000   between the two, and above Kraken's USD 2,500 next-rung threshold
#:   100_000  where the fx USD 2.00 per-order minimum stops dominating, per the
#:            fx schedules' own stated gaps
#:
#: Not derived from data, and said so. A grid derived from each schedule's own
#: flat-fee crossover would be better and is not what this row needs.
SIZE_GRID_USD: Tuple[float, ...] = (100.0, 1_000.0, 10_000.0, 100_000.0)


@dataclass(frozen=True)
class RowCoverage:
    """One targeted row's costability, with the reason when there is none."""

    instrument: str
    venue: str
    asset_class: str
    status: str
    #: Present only when PRICED: notional -> point bps **for the BUY LEG**. A
    #: floor per size too, because every registered schedule's band is
    #: UNRESOLVED today (`G08`).
    #:
    #: **ONE LEG, AND THE NAME SAYS SO.** `point_bps` is `cost_surface`'s word
    #: for the registry's `total_bps` at one `side`, so a *point* is a leg and
    #: these two dicts are per-leg by definition. They are NOT the round trip —
    #: that is `round_trip_bps_by_size` below, and conflating the two was
    #: `CL-207`. Kept per-leg deliberately (`R-CL207-2`): Perold's
    #: implementation-shortfall unit is the one-way cost per execution, so a
    #: reader that wants a leg must be able to have one without halving
    #: anything.
    points_bps: Dict[float, float] = None                 # type: ignore[assignment]
    floors_bps: Dict[float, float] = None                 # type: ignore[assignment]
    band_resolved: Optional[bool] = None
    unmeasured: Tuple[str, ...] = ()
    schedule: str = ""
    reason: str = ""

    #: Present only when MEASURED: the measured round-trip and the measured
    #: spread width, which is None where no dispersion was observed (485).
    measured_round_trip_bps: Optional[float] = None
    measured_width_bps: Optional[float] = None
    measured_on: str = ""
    measured_tier: str = ""

    #: Present only when PRICED, added 2026-10-13 by the `CL-207` fold. The
    #: SELL_TO_CLOSE leg and the ROUND TRIP, per notional. Appended rather than
    #: inserted so no positional construction moves.
    #:
    #: **THE ROUND TRIP IS THE TWO LEGS SUMMED, NEVER ONE LEG DOUBLED**
    #: (`R-CL207-1`). The registry's own reason, carried verbatim from
    #: `runtime/config_resolution.py`: *"The round trip is BUY plus
    #: SELL_TO_CLOSE, resolved separately, because `RegistryCostEstimate.
    #: total_bps` is one side and the two sides are not required to be
    #: symmetric."* Measured 2026-10-13 over all ten registered schedules:
    #: doubling the buy leg understates the round trip by up to **17.9%**
    #: (AMD.US at USD 100,000) because SEC Section 31 and FINRA TAF are
    #: SELL-only — always in the permissive direction.
    sell_points_bps: Dict[float, float] = None            # type: ignore[assignment]
    round_trip_bps_by_size: Dict[float, float] = None     # type: ignore[assignment]
    #: The round-trip worst-case floor: the two legs' floors SUMMED. A sum of
    #: lower bounds is a lower bound on the sum, so this keeps
    #: `worst_case_floor_bps`'s own contract — *"a floor can justify a REJECT
    #: and can never justify an ACCEPT"* (`execution/cost_surface.py`).
    #: Doubling one leg's floor would be wrong in the same direction as
    #: doubling one leg's point: the SELL floor is the higher of the two on
    #: every US equity schedule (measured 2026-10-13).
    round_trip_floors_bps: Dict[float, float] = None      # type: ignore[assignment]

    @property
    def priceable(self) -> bool:
        """REGISTRY-priceable. Deliberately unchanged: a caller that gates on
        this keeps gating on a ratified schedule, and `MEASURED` cannot widen
        it by accident."""
        return self.status == PRICED

    @property
    def costed(self) -> bool:
        """Does a cost figure of ANY grade exist for this row? Opt-in, and a
        caller choosing it is choosing to act on one day's observation."""
        return self.status in (PRICED, MEASURED)

    @property
    def can_answer_r6(self) -> bool:
        """Can this row answer *is the edge inside its own cost band*? Only
        with a RESOLVED width — a point is not a band (`G08`)."""
        if self.status == PRICED:
            return bool(self.band_resolved)
        if self.status == MEASURED:
            return self.measured_width_bps is not None
        return False


def measured_index(measured_rows: Sequence[dict], *, as_of: date
                   ) -> Dict[Tuple[str, str], dict]:
    """(instrument, venue) -> the NEWEST measured row dated on or before
    `as_of`. Bitemporal like the registry: a measurement taken after the
    date being asked about cannot inform it.

    Pure. A row without a readable `run_on` is skipped rather than assumed
    current — an undated cost is the defect this programme exists to close.
    """
    out: Dict[Tuple[str, str], dict] = {}
    cutoff = as_of.isoformat()
    for r in measured_rows or ():
        inst, venue = str(r.get("instrument", "")), str(r.get("venue", ""))
        on = str(r.get("run_on") or "")
        if not inst or not venue or not on or on > cutoff:
            continue
        key = (inst, venue)
        prev = out.get(key)
        if prev is None or on >= str(prev.get("run_on") or ""):
            out[key] = r
    return out


def coverage_for(rows: Sequence[dict], *, as_of: date,
                 account_class: str = "retail_spot",
                 known_by: Optional[date] = None,
                 share_prices: Optional[Dict[str, float]] = None,
                 registry=None,
                 measured_rows: Optional[Sequence[dict]] = None
                 ) -> List[RowCoverage]:
    """One verdict per targeted row, in order. **Never drops a row.**

    `rows` are the targeting table's own dicts — `instrument`, `venue`,
    `asset_class`. A row the registry cannot price returns ABSENT carrying the
    registry's own message, which names the identity it looked for.

    `measured_rows` are the venue-measured store's rows
    (`data/health/per_instrument_cost.jsonl`). **They are consulted ONLY where
    the registry refuses**, so a ratified schedule always wins, and supplying
    none reproduces the pre-2026-10-01 behaviour exactly.

    **BOTH LEGS ARE RESOLVED, as of the `CL-207` fold (2026-10-13).** Before it
    this pass asked the registry for `side="BUY"` alone and the published block
    called that single leg a round trip. Each size now costs two registry
    resolutions instead of one; a refusal on EITHER leg lands in the same
    ABSENT / NEEDS_SHARE_PRICE branch as before, because an instrument the
    registry will not sell is not an instrument it can price.

    The schedule is read from the BUY leg, as it always was: `CostRegistry.
    resolve` selects the row by (instrument, venue, account class, `as_of`,
    `known_by`) and the side only PRICES the row it selected, so the two legs
    cannot land on different schedules. Stated rather than guarded, because a
    guard on an unreachable branch is a claim that it is reachable.
    """
    measured = measured_index(measured_rows or (), as_of=as_of)
    from adaptive_apex.execution.cost_registry import (
        CostRegistryMisuse, CostScheduleAbsent,
    )
    from adaptive_apex.execution.cost_surface import surface

    prices = share_prices or {}
    out: List[RowCoverage] = []
    for r in rows:
        inst, venue = r.get("instrument", ""), r.get("venue", "")
        cls = r.get("asset_class", "")
        points: Dict[float, float] = {}
        floors: Dict[float, float] = {}
        sell_points: Dict[float, float] = {}
        round_trips: Dict[float, float] = {}
        rt_floors: Dict[float, float] = {}
        band = None
        sell_band = None
        try:
            for size in SIZE_GRID_USD:
                band = surface(instrument_id=inst, venue_id=venue,
                               account_class=account_class, side="BUY",
                               size_usd=size, as_of=as_of, known_by=known_by,
                               share_price_usd=prices.get(inst),
                               registry=registry,
                               fee_state_root=None)
                sell_band = surface(instrument_id=inst, venue_id=venue,
                                    account_class=account_class,
                                    side="SELL_TO_CLOSE",
                                    size_usd=size, as_of=as_of,
                                    known_by=known_by,
                                    share_price_usd=prices.get(inst),
                                    registry=registry,
                                    fee_state_root=None)
                points[size] = band.point_bps
                floors[size] = band.worst_case_floor_bps
                sell_points[size] = sell_band.point_bps
                round_trips[size] = band.point_bps + sell_band.point_bps
                rt_floors[size] = (band.worst_case_floor_bps
                                   + sell_band.worst_case_floor_bps)
        except CostScheduleAbsent as exc:
            m = measured.get((inst, venue))
            if m is not None:
                # A wrong TYPE here must not lose the other 119 rows. `or {}`
                # covered absent and None; it did not cover a string, which
                # raised and took the whole pass with it. Tier reads UNSTATED.
                tier = m.get("fee_tier")
                if not isinstance(tier, dict):
                    tier = {}
                out.append(RowCoverage(
                    inst, venue, cls, MEASURED,
                    measured_round_trip_bps=(
                        float(m["all_in_round_trip_bps"])
                        if m.get("all_in_round_trip_bps") is not None
                        else None),
                    measured_width_bps=(
                        float(m["quoted_spread_width_bps"])
                        if m.get("quoted_spread_width_bps") is not None
                        else None),
                    measured_on=str(m.get("run_on") or ""),
                    measured_tier=(
                        f"taker {tier.get('taker_bps')} bps"
                        if tier.get("taker_bps") is not None else ""),
                    reason=(
                        "no registry schedule; venue-MEASURED cost on record "
                        f"({m.get('run_on')}). Registry said: {exc}")))
                continue
            out.append(RowCoverage(inst, venue, cls, ABSENT, reason=str(exc)))
            continue
        except CostRegistryMisuse as exc:
            # A per-share schedule with no share price. Distinct from ABSENT: the
            # schedule EXISTS and the caller has not supplied what it needs.
            out.append(RowCoverage(inst, venue, cls, NEEDS_SHARE_PRICE,
                                   reason=str(exc)))
            continue
        out.append(RowCoverage(
            inst, venue, cls, PRICED, points_bps=points, floors_bps=floors,
            # BOTH legs, as of `CL-207`. A round-trip band is resolved only
            # when each leg's band is: the round trip is a SUM, and a sum whose
            # second term has an unresolved width has an unresolved width. On
            # all ten registered schedules at all four grid sizes the two legs
            # agree on `resolved` and on `unmeasured` (measured 2026-10-13), so
            # this tightening moves no live verdict — it closes the day a
            # schedule's legs differ.
            band_resolved=bool(band and sell_band
                               and band.resolved and sell_band.resolved),
            unmeasured=_leg_union(band, sell_band),
            schedule=(f"{band.estimate.schedule_id}@{band.estimate.schedule_version}"
                      if band else ""),
            sell_points_bps=sell_points,
            round_trip_bps_by_size=round_trips,
            round_trip_floors_bps=rt_floors))
    return out


def _leg_union(buy, sell) -> Tuple[str, ...]:
    """The unmeasured components of a ROUND TRIP: the union over both legs,
    in BUY order then any the sell leg declares alone.

    A union and not the buy leg's list, because a component the registry
    declares unmeasured on the sell side is unmeasured in the round trip — the
    rule `cost_surface._width_for` applies within a leg, applied across the
    two. Order is deterministic (no set iteration) because this tuple is
    reported.
    """
    out: List[str] = []
    for leg in (buy, sell):
        if leg is None:
            continue
        for name in leg.unmeasured:
            if name not in out:
                out.append(name)
    return tuple(out)


def tally(coverages: Sequence[RowCoverage]) -> Dict[str, int]:
    """Counts by status, plus how many priced rows have a RESOLVED band.

    The second number matters as much as the first: a priceable row whose band is
    unresolved still cannot produce a worst case (`G08`), so it cannot answer
    R6's *is this inside its own cost band* either.
    """
    out = {"targeted": len(coverages), PRICED: 0, ABSENT: 0,
           NEEDS_SHARE_PRICE: 0, MEASURED: 0,
           "priced_with_resolved_band": 0,
           "measured_with_resolved_width": 0,
           "can_answer_r6": 0}
    for c in coverages:
        out[c.status] = out.get(c.status, 0) + 1
        if c.priceable and c.band_resolved:
            out["priced_with_resolved_band"] += 1
        if c.status == MEASURED and c.measured_width_bps is not None:
            out["measured_with_resolved_width"] += 1
        if c.can_answer_r6:
            out["can_answer_r6"] += 1
    return out


def report_line(coverages: Sequence[RowCoverage]) -> str:
    """One line for the nightly report. Says ZERO out loud when it is zero."""
    t = tally(coverages)
    if not t["targeted"]:
        return ("COST COVERAGE (targeted vs registered): no targeting rows — "
                "nothing to price, and that is not coverage")
    pct = 100.0 * t[PRICED] / t["targeted"]
    head = (f"COST COVERAGE (targeted vs registered): {t[PRICED]} of "
            f"{t['targeted']} priceable ({pct:.1f}%), "
            f"{t['priced_with_resolved_band']} with a RESOLVED band")
    if t[MEASURED]:
        mpct = 100.0 * t[MEASURED] / t["targeted"]
        head += (f"; plus {t[MEASURED]} venue-MEASURED ({mpct:.1f}%), "
                 f"{t['measured_with_resolved_width']} of those with a "
                 f"resolved width")
    if t[PRICED] == 0 and not t[MEASURED]:
        head += ("  — ZERO. `G09 CP-FABRIC-COST` cannot gate on a cost block "
                 "that no row has; the per-class flat constant is what stands "
                 "in its place")
    elif t["can_answer_r6"] == 0:
        # The honest successor to the ZERO sentence: a cost exists, a BAND
        # does not, and R6's third verdict needs the band and not the point.
        head += (f"  — but {t['can_answer_r6']} of {t['targeted']} can answer "
                 f"R6's *is the edge inside its own cost band*: a cost figure "
                 f"is not a band, and no measured row has a resolved width "
                 f"(addendum 485 — the samples never moved)")
    if t[NEEDS_SHARE_PRICE]:
        head += (f"; {t[NEEDS_SHARE_PRICE]} registered but awaiting a share "
                 "price (schedule exists, input missing)")
    return head


def unpriceable_by_class(coverages: Sequence[RowCoverage]) -> Dict[str, int]:
    """Where the gap is, by asset class — so a registration programme can be
    ordered rather than guessed at."""
    out: Dict[str, int] = {}
    for c in coverages:
        if not c.costed:          # MEASURED rows are no longer a gap to fill
            out[c.asset_class or "?"] = out.get(c.asset_class or "?", 0) + 1
    return out

#: The notional a published cost block is resolved AT. **R1 — primary source
#: cited:** `config/system.yaml`'s own `placeholder_notional_usd`, which is what
#: the creation loop already assumes everywhere else it needs a size. A
#: per-share or flat-fee schedule's cost is a FUNCTION of notional, so a block
#: published without one would be a number with no meaning; this names the one
#: it was resolved at so a reader can tell.
BLOCK_NOTIONAL_USD = 1_000.0

#: The round-trip fraction creation uses when no block exists. **It is NOT a
#: cost**: it is the declared per-class interim that stands in for one, and the
#: block says so in `basis` and `source` so no reader can mistake the two.
FALLBACK = "class_interim"
REGISTRY = "registry"
VENUE_MEASUREMENT = "venue_measurement"


def cost_block(c: RowCoverage, *, notional_usd: float = BLOCK_NOTIONAL_USD
               ) -> dict:
    """ONE targeted row's cost block, in the shape creation consumes.

    `G09 CP-FABRIC-COST`'s done-when, first half: *"fabric publishes the cost
    block and creation reads it"*. `coverage_for` already decides WHAT a row's
    cost is; this says it in round-trip FRACTION, which is the unit
    `scripts/loop_background.py` has always worked in, and attaches the two
    things a bare number cannot carry.

    **Every block carries a `basis`, and it is never blank** (R1). A block whose
    `round_trip` is None carries the reason it is None, so an absent cost is a
    declared condition and never a zero — the rule the whole cost registry is
    built on, restated at the point creation reads it.

    **`can_answer_r6` is reported SEPARATELY from the cost.** A row can have a
    perfectly good round-trip figure and still be unable to answer *is this
    edge inside its own cost band*, because that needs a WIDTH. Collapsing the
    two would make a point estimate look like a band, which is the error
    `execution/cost_surface.py` was built to refuse.

    Pure and deterministic: a `RowCoverage` in, a dict out, no clock and no
    store.
    """
    block = {
        "instrument": c.instrument,
        "venue": c.venue,
        "asset_class": c.asset_class,
        "status": c.status,
        "notional_usd": float(notional_usd),
        "round_trip_bps": None,
        "round_trip": None,
        # The two legs of a REGISTRY round trip, published beside it rather
        # than left to be inferred (`CL-207`). None on every other source: a
        # venue measurement records an all-in round trip and no leg split, and
        # halving it to invent one would be the same error in reverse. Present
        # on every block so the shape does not depend on the status.
        "buy_bps": None,
        "sell_bps": None,
        "width_bps": c.measured_width_bps,
        # **NOT `c.can_answer_r6`.** `RowCoverage.can_answer_r6` answers for a
        # PRICED row from `band_resolved`, but the registry band's WIDTH is not
        # among the fields a block carries: `floors_bps` holds
        # `worst_case_floor_bps`, a LOWER BOUND on the worst case, so
        # `floor - point` is a MINIMUM half-width. Using it would make the band
        # too NARROW, which makes NOT SURE rarer and biases the gate toward
        # deciding — the wrong direction. So a block reports R6 only where it
        # actually holds the width, and `_r6_reason` names why when it does not.
        # Set below, after the per-status branches.
        "can_answer_r6": False,
        "source": None,
        "measured_on": c.measured_on or "",
        "tier": c.measured_tier or "",
        "schedule": c.schedule or "",
        "basis": "",
        "reason": "",
    }

    if c.status == PRICED:
        # **THE ROUND TRIP, NOT A LEG** (`CL-207`, fixed 2026-10-13). This
        # branch read `points_bps` — the BUY leg — and published it under two
        # fields both named for the round trip. Reproduced on HEAD before the
        # fix, against `testing/cost_dial.resolve_cost_dial` at USD 1,000 as of
        # 2026-10-12: CHFZAR.FOREX 20.85 against 41.71, BTC-USD and XRP-USD
        # 80.0 against 160.0, ISUS 20.0 against 40.0, AMD.US 3.78 against
        # 7.7782 — exactly one half on all five.
        round_trip = (c.round_trip_bps_by_size or {}).get(float(notional_usd))
        buy = (c.points_bps or {}).get(float(notional_usd))
        sell = (c.sell_points_bps or {}).get(float(notional_usd))
        if round_trip is None:
            # The schedule exists but was not resolved at THIS notional. That
            # is an absence of an input, not an absence of a cost, and the two
            # must not read the same.
            #
            # A `RowCoverage` carrying only the buy leg reaches here too, and
            # that is deliberate: half a round trip is NOT a usable fallback
            # for a round trip, and Chen & Velikov (2023) name the direction —
            # a lower bound on cost is the PERMISSIVE direction, so the
            # fallback would admit cells.
            missing = ("the sell leg was not resolved, so no round trip exists"
                       if buy is not None else
                       "the block's notional is not one the coverage pass "
                       "priced")
            block["reason"] = (
                f"registry schedule {c.schedule!r} has no ROUND TRIP at "
                f"{notional_usd:.0f} USD — {missing}; ask coverage_for for "
                f"this size. Half a round trip is not published as one")
            block["basis"] = "registry schedule, round trip not resolved"
            return block
        block["round_trip_bps"] = float(round_trip)
        block["round_trip"] = float(round_trip) / 1e4
        block["buy_bps"] = float(buy) if buy is not None else None
        block["sell_bps"] = float(sell) if sell is not None else None
        block["source"] = REGISTRY
        block["basis"] = (
            f"registry schedule {c.schedule!r}, resolved bitemporally at "
            f"{notional_usd:.0f} USD; a dated, ratified governance act. ROUND "
            f"TRIP = BUY {float(buy):.4f} + SELL_TO_CLOSE "
            f"{float(sell):.4f} bps, each leg priced by the registry and "
            f"never one side doubled (R-B, addendum 291)"
            if buy is not None and sell is not None else
            f"registry schedule {c.schedule!r}, resolved bitemporally at "
            f"{notional_usd:.0f} USD; a dated, ratified governance act")
        if c.band_resolved:
            # The schedule HAS a resolved band — but its width is not among the
            # fields a coverage row carries, and deriving one from
            # `worst_case_floor_bps` would understate it. Declared, not guessed.
            block["reason"] = (
                "the registry schedule has a RESOLVED band, but its width is "
                "not plumbed through to the block: `floors_bps` carries "
                "`worst_case_floor_bps`, a LOWER bound on the worst case, so "
                "deriving a width from it would be too NARROW and would make "
                "NOT SURE rarer than the evidence warrants. R6 is reported "
                "UNANSWERABLE here rather than answered on an understated band "
                "(G08). No currently targeted row is registry-priced, so this "
                "path is unexercised by real data — it is the day a registered "
                "instrument is targeted that needs the width plumbed")
        else:
            block["reason"] = (
                "the registry schedule's band is UNRESOLVED — every interim "
                "schedule reports a width of exactly 0.000 and a zero width on "
                "an unmeasured figure reads as certainty (G08)")
        return block

    if c.status == MEASURED:
        if c.measured_round_trip_bps is None:
            block["reason"] = (
                "the measured row carries no all-in round trip — MEASURED "
                "without a figure is an absence, not a zero")
            block["basis"] = "venue measurement, round trip absent"
            return block
        block["round_trip_bps"] = float(c.measured_round_trip_bps)
        block["round_trip"] = float(c.measured_round_trip_bps) / 1e4
        block["source"] = VENUE_MEASUREMENT
        block["basis"] = (
            f"derived from data: the venue's own public book on "
            f"{c.measured_on or 'an undated day'}, fee tier "
            f"{c.measured_tier or 'unstated'}. **One day's observation, "
            f"STRICTLY JUNIOR to a registry schedule** — it is consulted only "
            f"because the registry refused this identity")
        if c.measured_width_bps is None:
            block["reason"] = (
                "the round trip is measured but its WIDTH is not: the samples "
                "never moved, so no dispersion was OBSERVED. This row cannot "
                "answer R6's *is the edge inside its own cost band*")
        else:
            block["can_answer_r6"] = True
        return block

    # ABSENT / NEEDS_SHARE_PRICE — carry the reason the coverage pass gave.
    block["reason"] = c.reason or f"no cost of any grade: status {c.status}"
    block["basis"] = f"no figure; {c.status}"
    return block


def publish_cost_blocks(rows, *, as_of, notional_usd=BLOCK_NOTIONAL_USD,
                        **kwargs):
    """`(instrument, venue) -> cost block` for every targeted row.

    **Never drops a row, and never returns a partial map silently.** Addendum
    363 step 8 proposed *"a row without a cost block is not passed to
    creation"*, and `cost_coverage.py` measured that implementing it literally
    handed creation ZERO rows, because the registry priced 10 of 120. So a row
    with no cost gets a block that SAYS so, and the decision about what to do
    with it belongs to creation, where the fallback can be declared rather than
    hidden.

    `kwargs` pass through to `coverage_for` — `registry`, `measured_rows`,
    `share_prices`, `account_class`, `known_by`.
    """
    return {(c.instrument, c.venue): cost_block(c, notional_usd=notional_usd)
            for c in coverage_for(rows, as_of=as_of, **kwargs)}


#: `G34 CP-SYMBOL-NS` (2026-10-03, ledger addendum 553+). The marker a
#: universe entry uses to name the venue it would actually be traded at:
#: `trade_via: "BTC-USD @ kraken"`. Operator-ruled — `config/
#: instrument_universe.yaml` carries it on every tradeable crypto row under
#: the contract recorded in ledger addendum 132, and
#: `prospecting/creation_universe_sync.py` writes it for synced rows.
TRADE_VIA_SEPARATOR = "@"


class BlockRoute:
    """How a cost block was found for a symbol — or why it was not.

    **A THIRD STATE, deliberately.** `found` and `absent` are not enough: a
    `trade_via` whose venue DISAGREES with the block's own venue is neither a
    hit nor a miss, it is a CONTRADICTION, and taking the block anyway would
    be a cost silently read from the wrong venue. `cost_coverage`'s own
    collision rule says that *"a cost silently taken from the wrong venue is
    worse than no cost, because no cost is declared"*, and this is the same
    rule one layer out.
    """

    __slots__ = ("block", "route", "reason")

    def __init__(self, block, route: str, reason: str):
        self.block = block
        self.route = route          # vendor_symbol | trade_via | none
        self.reason = reason

    @property
    def found(self) -> bool:
        return self.block is not None

    def __repr__(self) -> str:
        return (f"BlockRoute(route={self.route!r}, found={self.found}, "
                f"reason={self.reason!r})")


def resolve_block_for_symbol(blocks, *, symbol, trade_via=None) -> BlockRoute:
    """The cost block for a universe entry, across TWO namespaces.

    `G34 CP-SYMBOL-NS`. The creation loop hunts the DATA-VENDOR spelling
    (`ACA-USD.CC`, `EURUSD.FOREX` — see `data_vendors/market_data.py` and
    `data_vendors/routing.py`, which keys vendor routing on `.CC`), while the
    targeting table, the cost registry and therefore every published block key
    on the VENUE's own symbol (`ACA-USD`). Both are canonical in their own
    domain, so neither may be rewritten into the other.

    **NO SUFFIX IS STRIPPED AND NONE IS GUESSED.** The translation is READ
    from the entry's own `trade_via`, which is operator-ruled data, not a
    rule inferred here. Measured 2026-10-03 over the 1,276-entry merged
    universe the loop walks: 38 entries resolve by their own symbol and
    **110 only via `trade_via`, which is 148 — exactly the number of
    published blocks.** The route spans the whole published set and leaves
    nothing over, which is why it is a translation rather than a heuristic.

    Precedence, and it matters: the entry's OWN symbol wins. A block keyed on
    the vendor spelling is a block somebody published under that identity, and
    a declared trade route must not override an exact match.

    The venue is CHECKED, not assumed. `trade_via` names a venue and a block
    carries one; where they disagree the block is REFUSED with both named.

    Returns a `BlockRoute` whose `reason` is always fit to put in a cost
    basis — an absence here becomes the sentence a cell is judged under, so it
    has to say what was tried.
    """
    sym = str(symbol or "").strip()
    if not sym:
        return BlockRoute(None, "none", "no symbol to resolve")
    # `__error__` / `__fx_error__` are the loader's sentinels. `.get(sym)`
    # could never return one for a real symbol, but this function also takes
    # a `trade_via` instrument from a config file, so the guard is explicit.
    if sym.startswith("__"):
        return BlockRoute(None, "none",
                          f"{sym!r} is a loader sentinel, not an instrument")

    direct = blocks.get(sym)
    if direct is not None:
        return BlockRoute(direct, "vendor_symbol",
                          f"cost block published under {sym!r} itself")

    if not trade_via:
        return BlockRoute(
            None, "none",
            f"no cost block published for {sym} and the universe entry "
            f"declares no trade route, so no venue identity to look up")

    text = str(trade_via).strip()
    if TRADE_VIA_SEPARATOR not in text:
        return BlockRoute(
            None, "none",
            f"no cost block published for {sym}; its trade route "
            f"{text!r} names no venue (expected "
            f"'INSTRUMENT {TRADE_VIA_SEPARATOR} venue') so it cannot be "
            f"resolved")

    inst, _, venue = text.partition(TRADE_VIA_SEPARATOR)
    inst, venue = inst.strip(), venue.strip()
    if not inst:
        return BlockRoute(None, "none",
                          f"no cost block published for {sym}; its trade "
                          f"route {text!r} names no instrument")
    if inst.startswith("__"):
        return BlockRoute(None, "none",
                          f"trade route {text!r} names a loader sentinel")

    routed = blocks.get(inst)
    if routed is None:
        return BlockRoute(
            None, "none",
            f"no cost block published for {sym} or for its trade route "
            f"{inst!r} at {venue or 'an unnamed venue'}")

    block_venue = str((routed or {}).get("venue") or "").strip()
    if venue and block_venue and venue.casefold() != block_venue.casefold():
        # **THE REFUSAL THIS FUNCTION EXISTS FOR.** A name match is not a
        # reference: the instrument agreed and the venue did not, so the
        # block prices a different market than the one this entry would be
        # traded at.
        return BlockRoute(
            None, "none",
            f"REFUSED a cost block for {sym}: its trade route names "
            f"{inst!r} at {venue!r} but the published block for {inst!r} is "
            f"priced at {block_venue!r} — a cost taken from the wrong venue "
            f"is worse than no cost, because no cost is declared")

    return BlockRoute(
        routed, "trade_via",
        f"cost block resolved via the declared trade route {inst!r} at "
        f"{block_venue or venue!r}, because {sym} is the data-vendor "
        f"spelling and blocks key on the venue's own symbol")


def block_report_line(blocks) -> str:
    """One line for the nightly report: what creation will actually read.

    Distinct from `report_line`, which answers *what can the registry price*.
    This answers *what did creation get handed*, and the two differ by exactly
    the venue-measured rows.
    """
    vals = list(blocks.values())
    if not vals:
        return ("COST BLOCKS (what creation reads): none published — creation "
                "falls back to the per-class interim for every cell")
    with_cost = [b for b in vals if b["round_trip"] is not None]
    by_src = {}
    for b in with_cost:
        by_src[b["source"]] = by_src.get(b["source"], 0) + 1
    r6 = sum(1 for b in vals if b["can_answer_r6"])
    parts = ", ".join(f"{n} {s}" for s, n in sorted(by_src.items())) or "none"
    return (f"COST BLOCKS (what creation reads): {len(with_cost)} of "
            f"{len(vals)} carry a cost ({parts}); {r6} can answer R6's *is "
            f"the edge inside its own cost band*; "
            f"{len(vals) - len(with_cost)} fall back to the per-class interim, "
            f"each with its reason stated")

def band_from_block(block):
    """The cost BAND a published block supports, or None where it supports none.

    Returns `cost_abstain.MeasuredBand`, which presents the same surface as
    `execution/cost_surface.CostBand` — `resolved`, `point_bps`,
    `best_case_bps`, `worst_case_bps` — so `cost_verdict` cannot tell the two
    apart and a caller cannot either.

    **None means the question cannot be asked, and that is not the same as a
    cell that fails it.** A caller must branch on None rather than substituting a
    zero width, which would turn "we do not know how wrong this cost is" into
    "this cost is exact" — the error `G08` exists to refuse.
    """
    from adaptive_apex.research.cost_abstain import MeasuredBand
    if not block or block.get("round_trip_bps") is None:
        return None
    if not block.get("can_answer_r6"):
        return None
    w = block.get("width_bps")
    if w is None:
        # Defence in depth: `cost_block` already refuses to claim R6 without a
        # width, so reaching here means that invariant broke. Returning an
        # UNRESOLVED band would be safe; returning None is safer still, because
        # it cannot be mistaken for an answered question.
        return None
    return MeasuredBand(point_bps=float(block["round_trip_bps"]),
                        width_bps=float(w))
