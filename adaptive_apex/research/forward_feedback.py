"""Phase 6's receiving half — the router and the ledger that forward evidence
lands in, built before the evidence exists.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Phase 6's INPUTS are blocked — live
cost, delay, regime-lag and drawdown telemetry come from a venue adapter the
deployment spec has not built, and forward trades have not happened. But its
RECEIVING STRUCTURES are ruled in full by this spec, and building them the day
live money arrives would mean designing under pressure exactly when mistakes
are dearest. So the pipeline is built and smoke-tested now; the lanes connect
later.

**Nothing here manufactures forward evidence.** The router is a pure function
over a telemetry record the caller supplies; the ledger's only
evidence-independent write is F25's initialisation, which the spec defines as
`running score starts equal to the creation score` — a statement about the
CREATION record, needing no forward trade. Every other write path demands a
telemetry or trade record and stores its provenance.

THE ATTRIBUTION ROUTER (R-CL-12)
=================================
*"first dial crossed names the cause; routes the lesson, never edits the
recipe."* The routes are the spec's own `failure_attribution` table, verbatim:

    cost crossed        -> execution gates / feasibility grade
    delay crossed       -> execution pipeline latency review
    parameter crossed   -> family_conventions re-validation
    regime lag crossed  -> regime_detect health
    regime edge faded   -> edge_map re-estimation (forward data only)
    bad luck only       -> no action (drawdown INSIDE the resampled envelope)
    none crossed, score fell -> genuine decay; retire; fade rate to g5 priors

**The bad-luck dial is not a cause like the other four, and the first draft of
this router got that wrong** — it routed a breached bad-luck dial to "no
action", conflating two states the spec's `monte_carlo_learning` table
separates: drawdown INSIDE the envelope is luck and no action; outside it with
another dial crossed attributes to that dial; outside with NOTHING else
crossed is genuine decay. The pipeline check caught the conflation on its
first run, which is what the check was for.

**"First" is resolved by the ORDER OF THE DIALS IN F28, not by timestamp**,
because a single review compares one telemetry snapshot against five dials at
once — there is no time axis between them — and a stable order is what makes
two reviewers route the same snapshot the same way. The order is the spec's
own listing: cost, delay, parameter, regime lag, bad luck.

**A dial the profile never measured cannot be crossed.** F28 values of None
(the calibration rows carry several — the cost dial is unmeasurable while the
registry is empty) mean that dial is skipped with a note, never treated as
crossed or as safe. And where NO dial was measured at all, the router refuses:
attribution over an empty profile would route every fade to "genuine decay"
and retire strategies on missing instrumentation.

THE RUNNING-SCORE LEDGER (F25)
===============================
The fifth `CandidateLedger` wrapper, as addendum 99 recorded it should be —
`BackfillLedger`, `EvidenceLedger`, `PredictionLedger` and `capital_state`
established the pattern, and the stated reason applies unchanged: every value
goes through offer/supersede, so there is exactly one place a value can enter
the record and exactly one supersession rule. F25's shape fits exactly: each
update is an offer for the cell `(strategy, "running_score")` at an effective
time, bitemporal and non-destructive, so the score's whole history stays
readable at its own knowledge time.

* `initialise()` — F25 = creation score, from the creation record. The one
  evidence-free write, because the spec defines it so.
* `update_from_forward()` — requires the trade evidence reference and an
  exchange rate carrying provenance. **The exchange rates are `unruled` until
  first forward data (R-CL-18: paper < live, both a ruling)** — so this path
  REFUSES a rate without a ruling reference, which today means it refuses
  everything. That is correct: the pipe exists, the tap is governance.

DETERMINISM
===========
Pure routing and ledger appends; no clock, no randomness, no I/O of its own.

Dated note, 2026-10-13 (F68 / CL-208): THE COST DIAL IS COMPARED IN ONE UNIT
===========================================================================
F28's cost dial is the strategy's gross capture PER ROUND TRIP — its
break-even round-trip cost (`creation_feedback.f28_block`: "the cost at which
net capture is zero"; the term and its round-trip unit are Grundy & Martin
2001's and Frazzini, Israel & Moskowitz's). Both writers of
`observed_cost_bps` record a mean PER FILL, one-way (`testing/forward_intake`
explicit + implicit over filled trades; `connectors/venue_telemetry` a fill's
fee), and the router compared the two as one unit, so a cost channel read
uncrossed until the per-fill cost reached the whole round-trip capture.
Each side now carries its unit — `Telemetry.observed_cost_unit` (default
"per_fill", what both writers produce) and `F28Profile.cost_dial_unit`
(default "round_trip", what F28 records) — and the comparison is made in
round trips: a per-fill mean x 2 (one entry fill and one exit fill; the
legs' asymmetry is the registry's sell-side regulatory fee, under 0.1 bps).
A caller holding a round-trip observation declares it
(`scripts/mc_cl65_sesoi_v2.py`, decision 3's break-test, always did pass one).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from adaptive_apex.runtime.candidate_values import CandidateLedger

#: The dial order that resolves "first". R1 — BASIS: primary source cited —
#: the spec's own F28 listing and failure_attribution table order.
DIAL_ORDER = ("cost", "delay", "parameter", "regime_lag")
#: The bad-luck dial is deliberately absent from the causal order: it is an
#: ENVELOPE, handled by the monte_carlo_learning three-way in `attribute`.

#: The spec's failure_attribution table, verbatim as routes.
ROUTES = {
    "cost": "execution gates / feasibility grade for the instrument",
    "delay": "execution pipeline latency review",
    "parameter": "family_conventions re-validation",
    "regime_lag": "regime_detect health",
}
ROUTE_NO_ACTION = ("no action — drawdown inside the resampled envelope is "
                   "expected")
ROUTE_REGIME_EDGE = "edge_map — regime weights re-estimated from forward data only"
ROUTE_DECAY = ("genuine edge decay — retire; fade rate written back to g5 "
               "priors for the edge class")


#: F68: the units a cost may be stated in, and the factor to a round trip.
COST_UNITS = {"per_fill": 2.0, "round_trip": 1.0}


class ForwardFeedbackRefused(Exception):
    """The receiving half was asked to act on evidence it does not have."""


@dataclass(frozen=True)
class Telemetry:
    """One live snapshot against the F28 profile. Fields None where unmeasured."""

    strategy_id: str
    observed_cost_bps: Optional[float] = None
    observed_delay_bars: Optional[float] = None
    observed_parameter_drift_steps: Optional[float] = None
    observed_regime_lag_bars: Optional[float] = None
    observed_drawdown: Optional[float] = None
    #: None = UNMEASURED (F50 / CL-1242): no producer read it. Never "not faded".
    regime_edge_faded: Optional[bool] = False
    running_score_fell: bool = False
    #: F68 / CL-208: both writers record a per-fill (one-way) mean.
    observed_cost_unit: str = "per_fill"


@dataclass(frozen=True)
class F28Profile:
    """The dials as recorded at creation. None = never measured, not safe."""

    cost_dial_bps: Optional[float] = None
    delay_dial_bars: Optional[float] = None
    parameter_dial_steps: Optional[float] = None
    regime_lag_dial_bars: Optional[float] = None
    bad_luck_dial_drawdown: Optional[float] = None
    #: F68 / CL-208: F28 records gross capture per round trip.
    cost_dial_unit: str = "round_trip"


@dataclass(frozen=True)
class Attribution:
    """Where the lesson goes. Never an edit to the recipe."""

    strategy_id: str
    cause: str
    route: str
    #: Dials that could not be compared, each with why — unmeasured is not safe.
    skipped_dials: tuple
    note: str = ""
    #: F50 / CL-1242 (2026-12-25): competing explanations this attribution did
    #: NOT exclude because nothing measured them. A decay attribution reached
    #: with the regime-edge reading unmeasured names it here, so the record
    #: says "decay, regime fade not excluded" rather than "decay" (Falck, Rej &
    #: Thesmar 2022 report untested proxies beside the attribution).
    untested_alternatives: tuple = ()


def attribute(telemetry: Telemetry, profile: F28Profile) -> Attribution:
    """R-CL-12: the first dial crossed names the cause and routes the lesson."""
    for u in (telemetry.observed_cost_unit, profile.cost_dial_unit):
        if u not in COST_UNITS:
            raise ForwardFeedbackRefused(
                f"{telemetry.strategy_id}: cost unit {u!r} is not one of "
                f"{sorted(COST_UNITS)} — a cost with no unit cannot be compared")

    def _rt(v, unit):
        return None if v is None else float(v) * COST_UNITS[unit]
    pairs = {
        "cost": (_rt(telemetry.observed_cost_bps, telemetry.observed_cost_unit),
                 _rt(profile.cost_dial_bps, profile.cost_dial_unit)),
        "delay": (telemetry.observed_delay_bars, profile.delay_dial_bars),
        "parameter": (telemetry.observed_parameter_drift_steps,
                      profile.parameter_dial_steps),
        "regime_lag": (telemetry.observed_regime_lag_bars,
                       profile.regime_lag_dial_bars),
    }
    skipped = []
    measured_any = False
    for dial in DIAL_ORDER:
        observed, limit = pairs[dial]
        if limit is None:
            skipped.append((dial, "dial never measured at creation"))
            continue
        if observed is None:
            skipped.append((dial, "no telemetry for this dial"))
            continue
        measured_any = True
        if observed >= limit:
            return Attribution(
                strategy_id=telemetry.strategy_id, cause=f"{dial} crossed",
                route=ROUTES[dial], skipped_dials=tuple(skipped),
                note=(f"observed {observed} against dial {limit}"
                      + (" (both per round trip)" if dial == "cost" else "")
                      + "; the lesson routes, the recipe is never edited"))
    # The envelope three-way (monte_carlo_learning): inside -> luck, no
    # action; outside with a causal dial crossed -> attributed above; outside
    # with nothing crossed -> genuine decay.
    envelope_breached = None
    if profile.bad_luck_dial_drawdown is None:
        skipped.append(("bad_luck", "dial never measured at creation"))
    elif telemetry.observed_drawdown is None:
        skipped.append(("bad_luck", "no telemetry for this dial"))
    else:
        measured_any = True
        envelope_breached = (telemetry.observed_drawdown
                             >= profile.bad_luck_dial_drawdown)

    if not measured_any:
        raise ForwardFeedbackRefused(
            f"{telemetry.strategy_id}: no dial could be compared — every one "
            "was unmeasured at creation or carried no telemetry. Attribution "
            "over an empty profile would route every fade to 'genuine decay' "
            "and retire strategies on missing instrumentation.")
    if telemetry.regime_edge_faded:
        return Attribution(strategy_id=telemetry.strategy_id,
                           cause="regime edge faded", route=ROUTE_REGIME_EDGE,
                           skipped_dials=tuple(skipped))
    untested: tuple = ()
    if telemetry.regime_edge_faded is None:
        # F50 / CL-1242: unmeasured is skipped BY NAME, as every dial is, and a
        # decay reached past it is decay by default, not by exclusion.
        skipped.append(("regime_edge", "no producer measured it: the regime "
                                       "alternative is not excluded"))
        untested = ("regime edge faded",)
    if envelope_breached:
        return Attribution(
            strategy_id=telemetry.strategy_id,
            cause="drawdown outside envelope, no dial crossed",
            route=ROUTE_DECAY, skipped_dials=tuple(skipped),
            untested_alternatives=untested,
            note=(f"drawdown {telemetry.observed_drawdown} beyond the p95 "
                  f"envelope {profile.bad_luck_dial_drawdown} with no causal "
                  "dial crossed — falsified, not unlucky"))
    if telemetry.running_score_fell:
        return Attribution(strategy_id=telemetry.strategy_id,
                           cause="none crossed, score fell", route=ROUTE_DECAY,
                           skipped_dials=tuple(skipped),
                           untested_alternatives=untested,
                           note=("the regime alternative was not measured: "
                                 "decay by default, not by exclusion"
                                 if untested else ""))
    return Attribution(strategy_id=telemetry.strategy_id, cause="bad luck only",
                       route=ROUTE_NO_ACTION, skipped_dials=tuple(skipped),
                       note="no dial crossed and the score holds")


class RunningScoreLedger:
    """F25, as the fifth CandidateLedger wrapper (addendum 99's recorded route)."""

    QUANTITY = "running_score"

    def __init__(self) -> None:
        self.ledger = CandidateLedger()

    def initialise(self, *, strategy_id: str, creation_score: float,
                   judged_on: str, recorded_at: str) -> None:
        """F25 starts equal to the creation score — the spec's own definition,
        a statement about the creation record needing no forward trade."""
        self.ledger.offer(
            instrument=strategy_id, quantity=self.QUANTITY,
            effective_at=judged_on, value=creation_score,
            source="creation_score", recorded_at=recorded_at)

    def update_from_forward(self, *, strategy_id: str, new_score: float,
                            effective_at: str, recorded_at: str,
                            trade_evidence_ref: str,
                            exchange_rate_ruling: str) -> None:
        """The forward path — REFUSES until the exchange rates are ruled.

        R-CL-18: paper weighs less than live and BOTH rates are a ruling
        after first forward data. A rate without a ruling reference is a
        weighting nobody governed, so this refuses it — the pipe exists, the
        tap is governance.
        """
        if not (trade_evidence_ref or "").strip():
            raise ForwardFeedbackRefused(
                f"{strategy_id}: a running-score update without its trade "
                "evidence reference is forward evidence manufactured here")
        if not (exchange_rate_ruling or "").strip():
            raise ForwardFeedbackRefused(
                f"{strategy_id}: the paper/live exchange rates are UNRULED "
                "until first forward data (R-CL-18). An update without the "
                "ruling's reference applies a weighting nobody governed.")
        self.ledger.offer(
            instrument=strategy_id, quantity=self.QUANTITY,
            effective_at=effective_at, value=new_score,
            source=f"forward:{trade_evidence_ref}|{exchange_rate_ruling}",
            recorded_at=recorded_at)

    def current(self, strategy_id: str) -> Optional[float]:
        offers = [o for o in self.ledger._offers
                  if o.instrument == strategy_id and o.quantity == self.QUANTITY]
        if not offers:
            return None
        return sorted(offers, key=lambda o: (o.effective_at, o.recorded_at))[-1].value
