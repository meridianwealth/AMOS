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

import math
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


#: F254 / CL-937 (R-CL895-1 option C, built PROVISIONALLY under Hussain's
#: direction of ledger 0766b79b): the families' turnover tables
#: (`loop_background.TURNOVER` and its kin) count POSITION FLIPS per bar, and
#: the minimum a cell is held to counts COMPLETED round trips (R-CL-22; the
#: CFTC's "round turn", a purchase and its liquidating sale). A long-or-flat
#: rule makes two flips per completed trip, so the gate's prior is the flips
#: figure divided by this factor, here and nowhere else.
#: R1 — BASIS: **derived from data**: F198's cells (artifacts/f198_wiring/
#: run1.json), flips over completed round trips, median 2.00 over 237 cells,
#: every family 2.00 to 2.05; exact arithmetic for a long-or-flat rule, which
#: tests/test_cl937_gate_round_trip_prior.py holds every TURNOVER family to.
FLIPS_PER_COMPLETED_TRIP = 2.0
FLIPS_PER_COMPLETED_TRIP_BASIS = (
    "derived from data: flips per completed round trip measured at a median "
    "2.00 on F198's 237 cells (every family 2.00 to 2.05), exact for a "
    "long-or-flat rule; R-CL895-1 option C")


def completed_trips_prior(flips_per_bar: float) -> float:
    """The gate's a-priori turnover in COMPLETED round trips per bar, from a
    table measured in position flips per bar: the ONE conversion the loop,
    the drill and every caller of `evaluate` use (F254 / CL-937)."""
    if flips_per_bar < 0:
        raise DataGateMisuse("a negative turnover is not a turnover")
    return flips_per_bar / FLIPS_PER_COMPLETED_TRIP


def turnover_basis(bar_size: str) -> str:
    """What the gate's prior IS, for a record at `bar_size`: in completed
    round trips, the cross-family minimum, measured on DAILY bars. At any
    other bar size the record says plainly that it is NOT the conservative
    reading: R-CL895-1 step 4, clause E1 (measured on F198's ten instruments'
    1h files) found calendar-defined families (`dead_cat`, `martingale_dca`)
    complete up to 30 times fewer trips per bar at 1h than this figure, on 7
    of 10 instruments. A per-bar-size figure is a new table and is not built
    here (named as the open limit)."""
    # F258 / CL-949 (R-CL949-1, PROVISIONAL): ~~"the most demanding family's
    # turnover ... halved"~~ and ~~"; can_test is the conservative reading
    # across families"~~ described ONE cross-family minimum, which marked every
    # daily cell under ~25,000 bars cannot-test (R-CL949 F2). The reading is
    # now per family (`family_cell_reading`); this says what it is.
    # F260 / CL-965 (2026-12-04): ~~"the six run-start entries (CL-965) get
    # no reading"~~, true until R-CL955-1 re-measured the six in flips.
    head = ("per family, in completed round trips per bar: each family's own "
            "a-priori turnover (flips per bar) halved, the unit ratio "
            "measured at 2.00 on F198's cells; a family is marked can-test "
            "or cannot-test only at the bar size its turnover was measured "
            "on (daily for all but intraday_momentum 15m and "
            "abnormal_day_momentum 8h), an entry whose stated unit is not "
            "flips gets no reading (CL-965; every entry is flips since "
            "R-CL955-1); untestable_cells are the cells no read family "
            "can test; an a-priori estimate the pilot verifies, it gates "
            "nothing")
    if bar_size == "1d":
        return head
    return (head + f"; at bar size {bar_size} a daily-measured figure is NOT "
            "conservative: calendar-defined families complete up to 30x "
            "fewer trips per bar at 1h (R-CL895-1 E1, 7 of 10 instruments), "
            "so a daily family's estimate is written here but marks no cell")


#: F258 / CL-949: the reading a family gets when it is marked at all.
CAN_TEST_READING = "can-test reading"


def family_cell_reading(regime_labels: Mapping, *, bar_size: str,
                        family_turnover: Mapping,
                        measured_on: Mapping,
                        withheld: Mapping,
                        minimum_trades_per_cell: int) -> dict:
    """The per-cell can-test reading PER FAMILY (F258 / CL-949, R-CL949-1
    PF-S in PF-D's form, PROVISIONAL).

    `evaluate` reads one instrument against ONE family's turnover; the loop
    handed it the cross-family minimum, so the reading was constant on daily
    bars (R-CL949 F2: 0 of 2,136 fresh daily rows read testable). Here each
    family is read on its own prior, through the one conversion
    (`completed_trips_prior`), with R-CL-22's arithmetic unchanged (bars x
    prior >= minimum).

    * `family_turnover`: flips per bar per family (the loop's `TURNOVER`).
    * `measured_on`: the bar size each figure was measured on. A family is
      MARKED only at that bar size; elsewhere its estimate and bars needed
      are written, with no mark (S4 of the note: a planning value comes from
      evidence about the design planned; F5: daily priors are false-testable
      on 58% of untestable 1h rows).
    * `withheld`: {family: reason}: no reading at all, never a guessed
      conversion (~~the six run-start entries while CL-965 holds the unit~~;
      F260 / CL-965, 2026-12-04: any entry whose `TurnoverBasis.unit` is not
      flips, `turnover_basis.withheld`; none since R-CL955-1).

    `untestable_cells` is the cells NO marked family can test, and None when
    no family is marked: "no reading" must not read as "every cell testable".
    Recorded; it gates nothing.
    """
    counts: dict = {}
    for ts in sorted(regime_labels):
        value = regime_labels[ts]
        if not (isinstance(value, tuple) and len(value) == 2
                and value[1] == "FILTERED"):
            raise DataGateMisuse(
                f"label at {ts} is not marked FILTERED. Coverage established "
                "with hindsight labels claims breadth the live loop will not "
                "have.")
        counts[value[0]] = counts.get(value[0], 0) + 1
    families: dict = {}
    marked: list = []
    for fam in sorted(family_turnover):
        if fam in withheld:
            families[fam] = {"trips_per_bar": None, "bars_needed": None,
                             "reading": str(withheld[fam])}
            continue
        prior = completed_trips_prior(float(family_turnover[fam]))
        needed = (math.ceil(minimum_trades_per_cell / prior - 1e-9)
                  if prior > 0 else None)
        own = measured_on.get(fam)
        if own == bar_size:
            reading = CAN_TEST_READING
            marked.append((fam, prior))
        else:
            reading = (f"measured on {own or 'an unstated'} bars: not a "
                       "can-test reading at this bar size")
        families[fam] = {"trips_per_bar": round(prior, 6),
                         "bars_needed": needed, "reading": reading}
    cells: dict = {}
    for label, bars in sorted(counts.items(), key=lambda kv: str(kv[0])):
        can = [f for f, p in marked if bars * p >= minimum_trades_per_cell]
        cannot = [f for f, p in marked if bars * p < minimum_trades_per_cell]
        cells[str(label)] = {"bars": bars, "can_test": can, "cannot_test": cannot}
    untestable = ([lab for lab, c in cells.items() if not c["can_test"]]
                  if marked else None)
    return {"families": families, "cells": cells,
            "untestable_cells": untestable,
            "families_marked": len(marked),
            "basis": turnover_basis(bar_size)}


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
                    # F254 / CL-937: ~~"estimated trades (bars x a-priori
                    # turnover)"~~ claimed trades while callers handed flips
                    f"~{estimated:.0f} estimated completed round trips (bars "
                    f"x a-priori turnover in completed round trips) against "
                    f"a minimum of "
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


# ---------------------------------------------------------------------------
# F03 `DATA-GATE-GATES-NOTHING` (CL-39, CL-40, CL-41, CL-54; ledger addendum
# 665's rulings, built 2026-10-12). Station 1 now DECIDES. Everything above is
# unchanged: `evaluate` stays the record the fabric's hand-off rows and the
# feasibility feedback read; `decide` below is the gate the creation loop
# obeys, and it refuses only through a check whose authority
# (`research/gate_authority.py`, `config/data_gate_checks.yaml`) carries the
# three pieces of evidence sub-ruling 1 requires. A SHADOW check's verdict is
# written as `would_refuse` beside the decision, never acted on.
# ---------------------------------------------------------------------------

#: The fields each family's OWN rule reads. A family absent here reads close
#: only — read from `scripts/run_specifications.py`: of the hunt's 16
#: families none reads anything else today; `volume_spike` (S257's 3x volume
#: rule) does, and enters the hunt under CL-11's ruling. Per-cell, never per
#: shape (the data-requirement key, addendum 665: requirements are set PER
#: CELL from "the fields read").
FAMILY_FIELDS = {"volume_spike": ("close", "volume")}


def fields_for(family: str) -> tuple:
    return FAMILY_FIELDS.get(family, ("close",))


@dataclass(frozen=True)
class Finding:
    """One check's reading under its authority."""

    check: str
    kind: str
    state: str            # GATING | SHADOW
    breach: Optional[bool]
    measured: str
    gap: str
    why_state: str = ""

    def as_dict(self) -> dict:
        return {"check": self.check, "kind": self.kind, "state": self.state,
                "breach": self.breach, "measured": self.measured[:200],
                "gap": self.gap,
                **({"why_state": self.why_state} if self.why_state else {})}


@dataclass(frozen=True)
class Decision:
    """The gate's answer for one series at one interval."""

    instrument: str
    interval: str
    refused_by: Optional[Finding]
    findings: tuple
    screening: Optional[dict]
    repair: Optional[dict]
    registry_sha1: str

    @property
    def refused(self) -> bool:
        return self.refused_by is not None

    @property
    def would_refuse(self) -> tuple:
        return tuple(f for f in self.findings
                     if f.breach and f.state != "GATING")

    def as_dict(self) -> dict:
        return {"refused_by": self.refused_by.as_dict() if self.refused_by else None,
                "would_refuse": [f.as_dict() for f in self.would_refuse],
                "findings": [f.as_dict() for f in self.findings],
                "screening": self.screening, "repair": self.repair,
                "registry_sha1": self.registry_sha1,
                "use": "F03: station 1 GATES through its GATING checks; "
                       "SHADOW checks record (addendum 665 sub-ruling 1)"}


def finding(registry, name: str, value: Optional[float], measured: str,
            interval: str) -> Finding:
    spec = registry.spec(name)
    state, why = spec.state_at(interval)
    return Finding(name, spec.kind, state, spec.breaches(value), measured,
                   spec.gap, why if state != "GATING" else "")


def decide(*, instrument: str, symbol: str, interval: str,
           dated_closes, window_bars: int, interval_seconds: int,
           registry, sidecar=None, reference_price=None, reference_note="",
           age_days: Optional[int] = None,
           screening=None, repair_result=None,
           policy=None, sibling=None, as_of=None) -> Decision:
    """The instrument-level gate, in a fixed order. The FIRST gating breach
    refuses; every reading, gating or shadow, is on the record either way.

    `repair_result` is CL-40's (`series/seam_repair.repair`) for a series that
    carried a seam: a REPAIRED series is judged on its repaired closes, so the
    caller passes those closes here and the seam check reads them; a REFUSED
    one carries its verdict into the seam finding.

    `sibling` is CL-415's reading (`series/sibling_identity.station_reading`,
    a `data_defects.Reading`): whether the file judged here and the same
    symbol's other file (daily against 1h) are one instrument. Absent, no
    finding is recorded, exactly as before."""
    from adaptive_apex.research import data_defects as dd
    found = []
    if screening is not None and screening.status == "FAIL":
        # Sub-ruling 2: FAIL is final at creation — not a data gap.
        found.append(Finding("screening", "SCREENING", "GATING", True,
                             f"screened FAIL ({screening.source}: "
                             f"{screening.detail[:120]})", "SCREENING"))
    closes = [float(p) for _, p in dated_closes]
    jump = dd.worst_jump(closes)
    seam_txt = jump.detail
    if repair_result is not None:
        seam_txt += (f"; repair {repair_result.verdict}"
                     + (f" ({', '.join(repair_result.used)})" if repair_result.used else "")
                     + (f": {'; '.join(repair_result.notes[:2])}"
                        if repair_result.notes else ""))
    found.append(finding(registry, "splice_seam", jump.value, seam_txt or jump.why,
                         interval))
    if age_days is not None:
        found.append(finding(registry, "stale_age_days", float(age_days),
                             f"last bar {dated_closes[-1][0]} is {age_days}d old "
                             "(dead/wrong-entity vendor data)", interval))
    ident = dd.identity(closes[-1] if closes else None, reference_price, reference_note)
    found.append(finding(registry, "identity", ident.value,
                         ident.detail or ident.why, interval))
    if sibling is not None:
        found.append(finding(registry, "sibling_identity", sibling.value,
                             sibling.detail or sibling.why, interval))
    # CL-807 (c): read at the judging day the caller threads (S8); absent,
    # at the sidecar's fetch day, exactly as before.
    st = dd.staleness(sidecar, as_of=as_of)
    found.append(finding(registry, "stale_missing_bars", st.value,
                         st.detail or st.why, interval))
    fr = dd.frozen(closes, window_bars)
    found.append(finding(registry, "frozen_feed", fr.value, fr.detail or fr.why,
                         interval))
    q = dd.quantised(closes, window_bars)
    found.append(finding(registry, "quantised", q.value, q.detail or q.why,
                         interval))
    dates = [d for d, _ in dated_closes]
    gp = dd.interior_gap(dates)
    found.append(finding(registry, "interior_gap", gp.value, gp.detail or gp.why,
                         interval))
    ph = dd.phase_consistency(dates, interval_seconds)
    found.append(finding(registry, "phase", ph.value, ph.detail or ph.why,
                         interval))
    if policy:
        if repair_result is not None:
            flags = repair_result.watch_flags
        else:
            from adaptive_apex.research.outlier_policy import scan_with_policy
            flags = [e.as_record() for e in scan_with_policy(closes, policy).exclusions]
        found.append(finding(registry, "bad_print", float(len(flags)),
                             f"{len(flags)} bar(s) the neighbour rule flags "
                             "(watch-only, sub-ruling 6)", interval))
    refused = next((f for f in found if f.breach and f.state == "GATING"), None)
    return Decision(instrument, interval, refused, tuple(found),
                    screening.as_dict() if screening is not None else None,
                    repair_result.as_dict() if repair_result is not None else None,
                    registry.sha1)


def cell_findings(*, registry, interval: str, family: str,
                  fields_available: Sequence[str], depth=None,
                  already_tried: bool = False) -> tuple:
    """The per-CELL shortfalls: the fields this family's rule reads, the
    park line, and the variant cap (a re-ask of a cell already tried is not
    a new variant — addendum 643 counts its retries separately)."""
    from adaptive_apex.research.required_depth import PARK_SPAN_YEARS
    out = []
    need = fields_for(family)
    have = {f.lower() for f in fields_available}
    missing = [f for f in need if f not in have]
    out.append(finding(registry, "fields_required", float(len(missing)),
                       (f"{family} reads {list(need)}; missing {missing}"
                        if missing else f"{family} reads {list(need)}; all held"),
                       interval))
    if depth is not None:
        out.append(finding(registry, "depth_park", depth.power,
                           f"door power {depth.power:.3f} at Sharpe 1.5 over "
                           f"{depth.holdout_years:.2f} holdout years (span "
                           f"{depth.span_years:.2f}y; the line parks under "
                           f"{PARK_SPAN_YEARS:.2f}y)", interval))
        over = (0.0 if already_tried else
                float(max(0, depth.spent + 1 - depth.cap)))
        out.append(finding(registry, "variant_cap", over,
                           f"{depth.spent} variants spent on this instrument; "
                           f"MinBTL cap {depth.cap} on {depth.holdout_years:.2f} "
                           "holdout years" + ("; a re-ask, not a new variant"
                                              if already_tried else ""),
                           interval))
    return tuple(out)


def record_key(instrument: str, bar: str, records) -> Optional[str]:
    """The `bg_data_gate.json` key for an (instrument, bar), whatever the
    vendor: the store keys `SYM@interval@vendor` (CP-VENDOR-4), and the
    fabric's hand-off reader asked for `SYM` / `SYM@bar`, which matches
    nothing written since that change (1,289 of 2,980 hand-off rows read
    "gate: unmeasured", measured 2026-10-12). Exact legacy keys win; else the
    one vendor key for the pair; two vendors is ambiguous and returns None."""
    legacy = instrument if bar == "1d" else f"{instrument}@{bar}"
    if legacy in records:
        return legacy
    pref = f"{instrument}@{bar}@"
    hits = [k for k in records if k.startswith(pref)]
    return hits[0] if len(hits) == 1 else None
