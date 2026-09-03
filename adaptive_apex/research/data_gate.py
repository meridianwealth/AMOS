"""Station 1 — the point-in-time data integrity and sample-size gate.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The loop's first station — the
spec's `data_gate` node, and step 2 of its own build order — was never built
as a module. Every strategy that entered did so past a gate that did not
exist; the calibration inherited whatever the price panel happened to be.

**What the gate found about the estate on its first real look, recorded here
because it is a property of the data and not of any strategy:** the working
ETF panel (`gtaa5_basket_prices_raw.csv` and siblings) is **CLOSE-ONLY** — a
date column and one price per instrument. The spec's completeness check
requires *"all four OHLC fields on one price basis"*, and Yang-Zhang — the
session-market estimator the ensemble names — needs exactly the fields the
panel lacks. That is a WAIVER on every current instrument, with the stated
consequence that range-based estimators are unavailable and volatility falls
back to close-to-close. Fixing it is a data-sourcing task (the remedy
branch's route 2), not a code change.

VERDICTS, WAIVERS, AND WHAT KILLS
==================================
On `compliance/shortlist`'s own pattern — §46's words: *"any requirement not
met is recorded as a waiver with a stated consequence, never passed over
silently"* — the gate emits every check's verdict rather than a boolean:

* **HARD (not-ready):** history under the floor; instrument not tradeable
  (eligibility absent or negative); a declared point-in-time defect.
* **WAIVER (ready, consequence stated):** OHLC fields missing (close-only
  panels); interior gaps above the tolerance.
* **PER-CELL ("cannot test"):** a regime cell whose estimated trade count
  falls short — the CELL is marked, the instrument stays ready for the
  cells that hold. R-CL-22's wording is implemented literally: the estimate
  is `bars x family a-priori turnover`, no rule is bound at this station,
  and the pilot verifies the actual count later.

POINT-IN-TIME IS DECLARED, NOT INFERRED
========================================
No computation over a series can prove the absence of look-ahead or
survivorship — those are properties of how the data was ASSEMBLED. The gate
takes a `provenance` declaration (the pattern R-TB-4 rules: *"completeness is
declared, not inferred"*) and refuses a blank one: an undeclared provenance
is not a pass, and the estate's own history includes a reconstruction that
reintroduced survivorship through its parser and was caught only by
cross-reference.

REGIME CELLS COUNT FILTERED LABELS ONLY
========================================
The same marking refusal as `regime_lag` and the pilot: coverage established
with hindsight labels would claim breadth the live loop will not have.

NEVER LOWER THE FLOOR
======================
The remedy branch's own rule rides on the output: the four routes (pool
wider, source longer, re-bar as a NEW hypothesis, park) are named on every
not-ready verdict, and there is no parameter that relaxes a floor to fit the
data at hand.

DETERMINISM
===========
No clock, no randomness, no I/O. Everything arrives as arguments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

#: §46's data-history floor is carried by `shortlist`; this is the gate's own
#: minimum for a single instrument series.
#: R1 — BASIS: **chosen a priori** at one trading year plus the estate's
#: standard warm-up (252 + 252): below it a regime cell cannot hold enough
#: bars for any family's estimated trade count, so the finer checks would all
#: fail anyway with less informative messages.
MIN_HISTORY_BARS = 504

#: Interior calendar gap, in days, above which a waiver is recorded.
#: R1 — BASIS: **chosen a priori.** Seven days passes any weekend plus a
#: holiday cluster; beyond it the series has a hole (the BTC archive's missing
#: November is the estate's own precedent, caught at 30 days).
MAX_CALENDAR_GAP_DAYS = 7

#: The remedy branch, verbatim from the spec, named on every not-ready.
REMEDY_ROUTES = (
    "1 pool the family rule across more instruments (width instead of length)",
    "2 source more history (a costed feasibility task)",
    "3 change bar size — treated as a NEW hypothesis, costs rise",
    "4 park; record shortfall; budget goes elsewhere",
)


class DataGateMisuse(Exception):
    """The gate was asked to pass judgement it cannot honestly pass."""


@dataclass(frozen=True)
class Check:
    """One requirement's verdict, with its consequence stated either way."""

    name: str
    met: bool
    measured: str
    consequence: str
    #: True where failing is a waiver rather than a kill.
    waiver: bool = False


@dataclass(frozen=True)
class RegimeCell:
    """One regime label's sample, and whether it can be tested at all."""

    label: str
    bars: int
    estimated_trades: float
    can_test: bool
    reason: str = ""


@dataclass(frozen=True)
class GateVerdict:
    """Per-instrument: ready or not, with every reason on the record."""

    instrument: str
    ready: bool
    checks: tuple
    cells: tuple
    #: The remedy routes, present exactly when not ready.
    remedy_routes: tuple = ()

    @property
    def waivers(self) -> tuple:
        return tuple(c for c in self.checks if not c.met and c.waiver)

    @property
    def untestable_cells(self) -> tuple:
        return tuple(c for c in self.cells if not c.can_test)


def evaluate(*, instrument: str,
             dated_closes: Mapping,
             fields_present: Sequence[str],
             bar_size: str,
             provenance: str,
             tradeable: Optional[bool],
             regime_labels: Mapping,
             family_trips_per_bar: float,
             minimum_trades_per_cell: int,
             minimum_trades_provenance: str) -> GateVerdict:
    """The gate, for one instrument against one family's turnover.

    `tradeable` is the eligibility answer, resolved by the CALLER against
    `compliance/eligibility_registry` (absence of a record is None, and None
    is NOT eligible — M5's design). `provenance` declares how the series was
    assembled; blank is refused, not defaulted.
    """
    if not (provenance or "").strip():
        raise DataGateMisuse(
            f"{instrument}: no provenance declaration. Point-in-time and "
            "survivorship are properties of how the data was ASSEMBLED — no "
            "computation over the series can prove their absence, and the "
            "estate's own reconstruction once reintroduced survivorship "
            "through its parser. Declared, or not admitted.")
    if not (minimum_trades_provenance or "").strip():
        raise DataGateMisuse(
            "the per-cell minimum trade count is on the unmeasured list; "
            "using one without provenance measures it silently (R1)")
    if not (bar_size or "").strip():
        raise DataGateMisuse(
            f"{instrument}: no bar size. One bar size per strategy is "
            "R-BV-1's whole lesson; a gate that admitted an unsized series "
            "would let _d and _4h mix again.")

    checks = []
    dates = sorted(dated_closes)
    n = len(dates)

    # history floor — HARD.
    checks.append(Check(
        name="history_length", met=n >= MIN_HISTORY_BARS,
        measured=f"{n} bars",
        consequence=(f"below {MIN_HISTORY_BARS} no regime cell can hold a "
                     "testable sample; the finer checks would fail less "
                     "informatively")))

    # interior gaps — WAIVER with the largest gap named.
    worst_gap = 0
    if n >= 2:
        try:
            from datetime import date as _date
            parsed = [_date.fromisoformat(str(d)[:10]) for d in dates]
            worst_gap = max((b - a).days for a, b in zip(parsed, parsed[1:]))
        except ValueError:
            worst_gap = -1
    checks.append(Check(
        name="interior_gaps",
        met=0 <= worst_gap <= MAX_CALENDAR_GAP_DAYS,
        measured=(f"largest interior gap {worst_gap} days" if worst_gap >= 0
                  else "dates unparseable; gap check not run"),
        consequence=("a hole in the series silently thins every window that "
                     "spans it — the BTC archive's missing November is the "
                     "precedent"),
        waiver=True))

    # OHLC completeness — WAIVER (the estate's panels are close-only today).
    have = {f.lower() for f in fields_present}
    full = {"open", "high", "low", "close"}
    checks.append(Check(
        name="ohlc_fields", met=full <= have,
        measured=f"fields present: {sorted(have)}",
        consequence=("range-based volatility (Yang-Zhang, Rogers-Satchell) "
                     "is unavailable; estimation falls back to close-to-close. "
                     "Remedy is data sourcing (route 2), not code."),
        waiver=True))

    # point-in-time — DECLARED. The declaration is the check.
    pit_ok = "survivor" not in provenance.lower() or "survivorship-free" in provenance.lower()
    checks.append(Check(
        name="point_in_time_declaration", met=pit_ok,
        measured=f"declared: {provenance[:120]}",
        consequence="a declared PIT defect is not admissible at any length"))

    # splice seam — WAIVER, added 2026-09-02. The prospecting sentinel's
    # first live tick found four .CC series carrying ticker-collision
    # splices (ARB's +-8.0 log-return seam; VET's 2018 VEN->VET swap) that
    # nothing at this gate could see — the checks read length, gaps, fields
    # and declarations, never discontinuity scale. Recorded as a waiver,
    # not a kill: hardening `ready` would silently change verdicts on
    # series the creation loop has already ruled on, which is §46.3's
    # repair route, not this act's. The seam is on the record either way;
    # the fabric's own L0 probe hard-fails it upstream
    # (prospecting/sentinel.SPLICE_LOG_RETURN, same 3.0 bound, a priori).
    worst_jump = 0.0
    closes_in_order = [float(dated_closes[d]) for d in dates]
    if len(closes_in_order) >= 2:
        try:
            import math as _math
            worst_jump = max(
                abs(_math.log(b / a))
                for a, b in zip(closes_in_order, closes_in_order[1:])
                if a > 0 and b > 0)
        except ValueError:
            worst_jump = 0.0
    checks.append(Check(
        name="splice_seam", met=worst_jump <= 3.0,
        measured=f"largest single-bar |log return| {worst_jump:.2f}",
        consequence=("a >e^3 (~20x) single-bar move is a data error — a "
                     "series splice or ticker collision, not a market "
                     "event; every statistic over the seam is false"),
        waiver=True))

    # tradeable — HARD, and None is NOT eligible (M5).
    checks.append(Check(
        name="tradeable", met=bool(tradeable),
        measured={True: "eligible", False: "ineligible",
                  None: "no eligibility record (absence is not eligibility)"}[tradeable],
        consequence="an untradeable instrument's backtest is a report about "
                    "nothing the estate could ever hold"))

    # regime cells — per-cell cannot-test, FILTERED labels only.
    cells = []
    if regime_labels:
        counts: dict = {}
        for ts in sorted(regime_labels):
            value = regime_labels[ts]
            if not (isinstance(value, tuple) and len(value) == 2
                    and value[1] == "FILTERED"):
                raise DataGateMisuse(
                    f"{instrument}: label at {ts} is not marked FILTERED. "
                    "Coverage established with hindsight labels claims "
                    "breadth the live loop will not have.")
            counts[value[0]] = counts.get(value[0], 0) + 1
        if family_trips_per_bar < 0:
            raise DataGateMisuse("a negative turnover is not a turnover")
        for label, bars in sorted(counts.items()):
            estimated = bars * family_trips_per_bar
            ok = estimated >= minimum_trades_per_cell
            cells.append(RegimeCell(
                label=label, bars=bars, estimated_trades=round(estimated, 1),
                can_test=ok,
                reason="" if ok else (
                    f"~{estimated:.0f} estimated trades (bars x a-priori "
                    f"turnover) against a minimum of "
                    f"{minimum_trades_per_cell} "
                    f"({minimum_trades_provenance}); the cell is CANNOT-TEST, "
                    "not thinly tested — and the estimate is verified by the "
                    "pilot, never here")))

    hard_failures = [c for c in checks if not c.met and not c.waiver]
    ready = not hard_failures
    return GateVerdict(
        instrument=instrument, ready=ready,
        checks=tuple(checks), cells=tuple(cells),
        remedy_routes=REMEDY_ROUTES if not ready else ())


# ---------------------------------------------------------------------------
# READ-ONLY ESTIMATE MODE — the prospecting fabric's availability probe.
# Same module, two callers, no fourth copy (spec `availability_probe`,
# ratified build order addendum 163, stage 3). Added 2026-09-02.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AvailabilityEstimate:
    """What the fabric learns about a patch candidate WITHOUT ingesting it:
    the same checks the hard gate runs (minus regime cells, which need a
    fitted regime map the probe deliberately does not have), plus the
    whole-series trade estimate and the fetch cost the caller supplies.
    The hard gate still runs unchanged when the creation loop ingests —
    this estimate never substitutes for it, and says so on every result."""

    instrument: str
    would_be_ready: bool
    bars_available: int
    estimated_trades: float
    fetch_cost: float
    checks: tuple
    caveat: str = ("ESTIMATE ONLY: the hard gate runs unchanged at "
                   "ingestion; regime cells were not evaluated (no fitted "
                   "map at probe time)")


def estimate(*, instrument: str,
             dated_closes: Mapping,
             fields_present: Sequence[str],
             bar_size: str,
             provenance: str,
             tradeable: Optional[bool],
             family_trips_per_bar: float,
             fetch_cost: float) -> AvailabilityEstimate:
    """The probe: `evaluate` with no regime labels, wrapped read-only.
    Trade count estimated as bars x family turnover per R-CL-22's in-force
    wording ('the data gate ESTIMATES trades as bars x family turnover
    because no rule is bound at that station')."""
    verdict = evaluate(
        instrument=instrument, dated_closes=dated_closes,
        fields_present=fields_present, bar_size=bar_size,
        provenance=provenance, tradeable=tradeable,
        regime_labels={}, family_trips_per_bar=family_trips_per_bar,
        minimum_trades_per_cell=1,
        minimum_trades_provenance=(
            "probe: cells not evaluated; the minimum is the hard gate's "
            "question, asked at ingestion"))
    n = len(dated_closes)
    return AvailabilityEstimate(
        instrument=instrument, would_be_ready=verdict.ready,
        bars_available=n,
        estimated_trades=round(n * family_trips_per_bar, 1),
        fetch_cost=float(fetch_cost),
        checks=verdict.checks)
