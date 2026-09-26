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
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional, Sequence, Tuple

PRICED = "PRICED"
ABSENT = "ABSENT"
NEEDS_SHARE_PRICE = "NEEDS_SHARE_PRICE"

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
    #: Present only when PRICED: notional -> point bps. A floor per size too,
    #: because every registered schedule's band is UNRESOLVED today (`G08`).
    points_bps: Dict[float, float] = None                 # type: ignore[assignment]
    floors_bps: Dict[float, float] = None                 # type: ignore[assignment]
    band_resolved: Optional[bool] = None
    unmeasured: Tuple[str, ...] = ()
    schedule: str = ""
    reason: str = ""

    @property
    def priceable(self) -> bool:
        return self.status == PRICED


def coverage_for(rows: Sequence[dict], *, as_of: date,
                 account_class: str = "retail_spot",
                 known_by: Optional[date] = None,
                 share_prices: Optional[Dict[str, float]] = None,
                 registry=None) -> List[RowCoverage]:
    """One verdict per targeted row, in order. **Never drops a row.**

    `rows` are the targeting table's own dicts — `instrument`, `venue`,
    `asset_class`. A row the registry cannot price returns ABSENT carrying the
    registry's own message, which names the identity it looked for.
    """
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
        band = None
        try:
            for size in SIZE_GRID_USD:
                band = surface(instrument_id=inst, venue_id=venue,
                               account_class=account_class, side="BUY",
                               size_usd=size, as_of=as_of, known_by=known_by,
                               share_price_usd=prices.get(inst),
                               registry=registry,
                               fee_state_root=None)
                points[size] = band.point_bps
                floors[size] = band.worst_case_floor_bps
        except CostScheduleAbsent as exc:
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
            band_resolved=bool(band and band.resolved),
            unmeasured=tuple(band.unmeasured) if band else (),
            schedule=(f"{band.estimate.schedule_id}@{band.estimate.schedule_version}"
                      if band else "")))
    return out


def tally(coverages: Sequence[RowCoverage]) -> Dict[str, int]:
    """Counts by status, plus how many priced rows have a RESOLVED band.

    The second number matters as much as the first: a priceable row whose band is
    unresolved still cannot produce a worst case (`G08`), so it cannot answer
    R6's *is this inside its own cost band* either.
    """
    out = {"targeted": len(coverages), PRICED: 0, ABSENT: 0,
           NEEDS_SHARE_PRICE: 0, "priced_with_resolved_band": 0}
    for c in coverages:
        out[c.status] = out.get(c.status, 0) + 1
        if c.priceable and c.band_resolved:
            out["priced_with_resolved_band"] += 1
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
    if t[PRICED] == 0:
        head += ("  — ZERO. `G09 CP-FABRIC-COST` cannot gate on a cost block "
                 "that no row has; the per-class flat constant is what stands "
                 "in its place")
    if t[NEEDS_SHARE_PRICE]:
        head += (f"; {t[NEEDS_SHARE_PRICE]} registered but awaiting a share "
                 "price (schedule exists, input missing)")
    return head


def unpriceable_by_class(coverages: Sequence[RowCoverage]) -> Dict[str, int]:
    """Where the gap is, by asset class — so a registration programme can be
    ordered rather than guessed at."""
    out: Dict[str, int] = {}
    for c in coverages:
        if not c.priceable:
            out[c.asset_class or "?"] = out.get(c.asset_class or "?", 0) + 1
    return out
