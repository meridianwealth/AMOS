"""Announced fee changes, and net edge recomputed before they land — E1-1.

Built 2026-08-06 (M14 Step 1). E1-1's expected behaviour, quoted because the
timing is the whole requirement:

> *"Net edge is recomputed for every affected hypothesis **BEFORE the change
> takes effect**, and hypotheses that no longer clear the threshold are
> demoted. Waiting until the change lands means trading through the gap on
> figures already known to be wrong."*

Apex could already price any date — the cost registry is bitemporal and every
lookup carries one. What it never did was *look forward*. Cost was resolved for
the decision in front of it and nothing asked what the same decision would cost
next month, so an announced increase changed nothing until the day it landed.

HOW THIS USES THE REGISTRY RATHER THAN SECOND-GUESSING IT
----------------------------------------------------------
`CostRegistry.upcoming()` returns schedules that are **known but not yet
effective** — `recorded_at <= known_by` and `effective_from > as_of`. That is
what "announced with notice" means in bitemporal terms, and the registry could
always express it.

The recompute then prices the *same* alpha forecast through the *same*
`EconomicsEngine` against the upcoming schedule. Nothing here computes a cost or
an edge itself: it resolves and it asks. That matters because R-002 was two
disconnected cost sources, and a fee-change watcher that estimated the future
cost its own way would be a third.

WHAT "DEMOTED" MEANS HERE, AND WHAT IT DOES NOT
------------------------------------------------
`still_clears=False` means the hypothesis would not clear the threshold once
the change lands. **This module does not demote anything** — it reports.
Demotion is an edge-lifecycle act under §19 and belongs to whatever owns the
hypothesis, and a cost watcher quietly retiring a strategy would be a control
acting well outside its remit. `KNOWN_GAPS` says so too.

A FACT ABOUT THE SHIPPED REGISTER, NOT A SCENARIO
--------------------------------------------------
**Kraken's fee doubling was recorded on 2026-07-31, the day it took effect.**
So against the production registry this watcher finds nothing to warn about —
Apex had no notice of the one real fee change in its own history. That is E1-1's
hazard as a property of the record rather than a hypothetical, and it is worth
knowing that the mechanism being built here would not have helped on the one
occasion it mattered, because nobody recorded the announcement.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

#: Event kinds. Named here so a recorder cannot invent a second spelling.
EVENT_NET_EDGE_RECOMPUTED = "NET_EDGE_RECOMPUTED"
#: D5-2 — the resolved schedule differs between two dates.
EVENT_FEE_SCHEDULE_CHANGED = "FEE_SCHEDULE_CHANGED"
#: E1-3 — a reduction makes a previously-refused hypothesis viable again.
EVENT_HYPOTHESIS_RECONSIDERED = "HYPOTHESIS_RECONSIDERED"

KNOWN_GAPS: tuple[str, ...] = (
    "Nothing is demoted. This reports that a hypothesis would stop clearing "
    "its threshold; acting on that is an edge-lifecycle decision under §19 "
    "and belongs to whatever owns the hypothesis. A cost watcher retiring a "
    "strategy would be a control acting far outside its remit.",
    "One instrument and one venue per assessment. 'Every affected hypothesis' "
    "in E1-1's wording implies a portfolio sweep, and Apex trades a single "
    "instrument, so the sweep has nothing to iterate. The shape is here; the "
    "iteration is not, and it should not be invented against a universe that "
    "does not exist.",
    "The recompute uses the CURRENT alpha forecast against the FUTURE cost. "
    "That is the right comparison for 'does this still clear the bar', and it "
    "is not a forecast of the future edge — alpha is assumed unchanged, which "
    "is an assumption and not a measurement.",
    "The verdict is the ENGINE'S (CL-1161, 2026-12-11): every pass/refuse "
    "reported here is `EconomicsEngine.evaluate`'s own `pass_trade` on each "
    "date, so this module carries no copy of the gate's limbs. Until then it "
    "compared net edge to `min_net_edge_bps` alone and missed the "
    "edge-to-cost limb the engine applies first.",
)


@dataclass(frozen=True)
class FeeChangeAssessment:
    """One announced schedule, priced against the current forecast."""
    instrument_id: str
    venue: str
    schedule_id: str
    schedule_version: str
    effective_from: date
    as_of: date

    current_cost_bps: float
    upcoming_cost_bps: float
    current_net_edge_bps: float
    upcoming_net_edge_bps: float
    threshold_bps: float
    # CL-1161 (2026-12-11): the ENGINE'S verdict on each date, as it would
    # decide the trade. Defaults keep an assessment built by hand without a
    # verdict on the old net-edge-only reading.
    current_pass: Optional[bool] = None
    upcoming_pass: Optional[bool] = None
    current_reason: str = ""
    upcoming_reason: str = ""

    def _clears(self, passed: Optional[bool], net_edge_bps: float) -> bool:
        """The engine's verdict, then any stricter bar the caller set.

        `threshold_bps` defaults to the engine's own `min_net_edge_bps`, so on
        the default it adds nothing; a caller's higher bar still refuses."""
        at_bar = net_edge_bps >= self.threshold_bps
        return at_bar if passed is None else (bool(passed) and at_bar)

    @property
    def clears_today(self) -> bool:
        return self._clears(self.current_pass, self.current_net_edge_bps)

    @property
    def cost_change_bps(self) -> float:
        return self.upcoming_cost_bps - self.current_cost_bps

    @property
    def is_increase(self) -> bool:
        return self.cost_change_bps > 0.0

    @property
    def still_clears(self) -> bool:
        return self._clears(self.upcoming_pass, self.upcoming_net_edge_bps)

    @property
    def would_demote(self) -> bool:
        """Clears today and would not once the change lands. The case E1-1 is
        about — a hypothesis that is fine right now and is already known to be
        finished on a stated date."""
        return self.clears_today and not self.still_clears

    def summary(self) -> str:
        direction = "rises" if self.is_increase else "falls"
        if self.still_clears:
            verdict = "still clears"
        elif self.upcoming_pass is False and self.upcoming_reason:
            verdict = f"FAILS the engine's gate ({self.upcoming_reason})"
        else:
            verdict = f"FAILS the {self.threshold_bps:.1f}bp threshold"
        return (f"{self.schedule_id}@{self.schedule_version} effective "
                f"{self.effective_from}: cost {direction} "
                f"{self.current_cost_bps:.1f} -> {self.upcoming_cost_bps:.1f}bp, "
                f"net edge {self.current_net_edge_bps:.1f} -> "
                f"{self.upcoming_net_edge_bps:.1f}bp — {verdict}")


class FeeChangeWatch:
    """Looks ahead for announced schedules and reprices against them."""

    def __init__(self, registry, cost_model, economics_engine,
                 threshold_bps: Optional[float] = None):
        self.registry = registry
        self.cost_model = cost_model
        self.economics_engine = economics_engine
        # Defaults to the engine's own gate, so the watcher and the gate that
        # would refuse the trade cannot disagree about where the bar is.
        self.threshold_bps = (
            float(threshold_bps) if threshold_bps is not None
            else float(getattr(economics_engine, "min_net_edge_bps", 0.0)))

    def assess(self, *, instrument_id: str, venue: str, account_class: str,
               size_usd: float, as_of: date, alpha,
               purification_required: bool = False,
               known_by: Optional[date] = None) -> list:
        """Every announced-but-not-yet-effective schedule, priced.

        Returns an empty list when nothing is announced, which is the normal
        case and is not a failure — there is simply nothing to warn about.
        """
        ahead = self.registry.upcoming(
            instrument_id=instrument_id, venue_id=venue,
            account_class=account_class, as_of=as_of, known_by=known_by)
        if not ahead:
            return []

        current = self.cost_model.estimate(
            instrument_id=instrument_id, venue=venue,
            account_class=account_class, size_usd=size_usd, as_of=as_of,
            purification_required=purification_required)
        current_econ = self.economics_engine.evaluate(alpha, current)

        out = []
        for schedule in ahead:
            # Priced AT the effective date, so the resolution lands on the new
            # schedule rather than near it. Asking one day earlier would
            # resolve the old one and report no change at all.
            future = self.cost_model.estimate(
                instrument_id=instrument_id, venue=venue,
                account_class=account_class, size_usd=size_usd,
                as_of=schedule.effective_from,
                purification_required=purification_required)
            future_econ = self.economics_engine.evaluate(alpha, future)
            out.append(FeeChangeAssessment(
                instrument_id=instrument_id, venue=venue,
                schedule_id=schedule.schedule_id,
                schedule_version=schedule.version,
                effective_from=schedule.effective_from, as_of=as_of,
                current_cost_bps=current.round_trip_cost_bps,
                upcoming_cost_bps=future.round_trip_cost_bps,
                current_net_edge_bps=current_econ.realistic_net_edge_bps,
                upcoming_net_edge_bps=future_econ.realistic_net_edge_bps,
                threshold_bps=self.threshold_bps,
                current_pass=bool(current_econ.pass_trade),
                upcoming_pass=bool(future_econ.pass_trade),
                current_reason=str(current_econ.reason),
                upcoming_reason=str(future_econ.reason),
            ))
        return out


# ---------------------------------------------------------------- D5-2, E1-3

@dataclass(frozen=True)
class ScheduleChange:
    """The resolved schedule differs between two dates — family D5-2.

    Distinct from `FeeChangeAssessment`, which is forward-looking and answers
    *"what is announced"*. This is retrospective and answers *"did what I am
    being charged actually change"* — the question you ask when nobody
    announced anything, which is D5-2's stressor.
    """
    instrument_id: str
    venue: str
    before_schedule: str
    after_schedule: str
    before_cost_bps: float
    after_cost_bps: float
    as_of_before: date
    as_of_after: date

    @property
    def changed(self) -> bool:
        return self.before_schedule != self.after_schedule

    @property
    def cost_change_bps(self) -> float:
        return self.after_cost_bps - self.before_cost_bps

    def summary(self) -> str:
        direction = "rose" if self.cost_change_bps > 0 else "fell"
        return (f"{self.instrument_id}/{self.venue}: schedule "
                f"{self.before_schedule} -> {self.after_schedule} between "
                f"{self.as_of_before} and {self.as_of_after}; cost {direction} "
                f"{self.before_cost_bps:.1f} -> {self.after_cost_bps:.1f}bp")


@dataclass(frozen=True)
class Reconsideration:
    """A hypothesis the cost used to kill, reconsidered after a reduction.

    E1-3's point is the one people skip: *"strategies the reduction would have
    made viable stay refused, and **nothing reports the trades never taken**."*
    A cost model that only recomputes on an INCREASE is a model that notices
    when things get worse and never when they get better, and the opportunity
    cost of that is invisible by construction.
    """
    instrument_id: str
    was_net_edge_bps: float
    now_net_edge_bps: float
    threshold_bps: float
    # CL-1161 (2026-12-11): whether the hypothesis cleared before and after,
    # read from the assessment, which carries the ENGINE'S verdict. None on
    # either side falls back to the old net-edge-only comparison.
    was_clears: Optional[bool] = None
    now_clears: Optional[bool] = None
    was_reason: str = ""
    now_reason: str = ""

    @property
    def newly_viable(self) -> bool:
        """Refused before, clears now. The whole point of looking.

        ~~`was_net_edge_bps < threshold and now_net_edge_bps >= threshold`~~
        (CL-1161, 2026-12-11): that was one limb of the engine's gate. The
        engine refuses on realistic edge-to-cost FIRST, so a cost-refused
        hypothesis with a net edge already above the bar read as never
        refused, and E1-3 scored 0.0. Refused and clears are now the engine's
        own verdicts, carried on the assessment."""
        was = (self.was_net_edge_bps >= self.threshold_bps
               if self.was_clears is None else self.was_clears)
        now = (self.now_net_edge_bps >= self.threshold_bps
               if self.now_clears is None else self.now_clears)
        return (not was) and now

    def summary(self) -> str:
        if self.newly_viable:
            verdict = "NEWLY VIABLE"
        elif self.now_clears or (self.now_clears is None
                                 and self.now_net_edge_bps
                                 >= self.threshold_bps):
            verdict = "already viable before the change"
        else:
            verdict = ("still refused"
                       + (f" ({self.now_reason})" if self.now_reason else ""))
        was = (f" [{self.was_reason}]" if self.was_reason else "")
        now = (f" [{self.now_reason}]" if self.now_reason else "")
        return (f"{self.instrument_id}: net edge "
                f"{self.was_net_edge_bps:.1f}{was} -> "
                f"{self.now_net_edge_bps:.1f}bp{now}, "
                f"bar {self.threshold_bps:.1f}bp — {verdict}")


def detect_schedule_change(*, registry, cost_model, instrument_id: str,
                           venue: str, account_class: str, size_usd: float,
                           as_of_before: date,
                           as_of_after: date) -> Optional[ScheduleChange]:
    """Did the schedule actually in force change between two dates?

    Resolves twice through the real registry and compares schedule IDENTITY,
    not cost. Two schedules can price the same and still be different
    arrangements, and a change nobody announced is exactly the case where the
    identity is the evidence.

    Returns None when nothing changed — the ordinary case, and not a failure.
    """
    before = cost_model.estimate(
        instrument_id=instrument_id, venue=venue, account_class=account_class,
        size_usd=size_usd, as_of=as_of_before)
    after = cost_model.estimate(
        instrument_id=instrument_id, venue=venue, account_class=account_class,
        size_usd=size_usd, as_of=as_of_after)

    before_id = f"{before.schedule_id}@{before.schedule_version}"
    after_id = f"{after.schedule_id}@{after.schedule_version}"
    if before_id == after_id:
        return None
    return ScheduleChange(
        instrument_id=instrument_id, venue=venue,
        before_schedule=before_id, after_schedule=after_id,
        before_cost_bps=before.round_trip_cost_bps,
        after_cost_bps=after.round_trip_cost_bps,
        as_of_before=as_of_before, as_of_after=as_of_after)


def reconsider(assessment: FeeChangeAssessment,
               instrument_id: str) -> Reconsideration:
    """Re-evaluate a hypothesis against an announced schedule.

    Takes a `FeeChangeAssessment` rather than recomputing, so the figures a
    reconsideration reports are the same ones the watcher produced — there is
    no second arithmetic to disagree with the first. *(CL-1161, 2026-12-11:
    there WAS a second verdict, a net-edge-only copy of one limb of the
    engine's gate; refused and clears now come from the assessment, which
    carries the engine's own `pass_trade` on each date.)*
    """
    known = assessment.current_pass is not None
    return Reconsideration(
        instrument_id=instrument_id,
        was_net_edge_bps=assessment.current_net_edge_bps,
        now_net_edge_bps=assessment.upcoming_net_edge_bps,
        threshold_bps=assessment.threshold_bps,
        was_clears=assessment.clears_today if known else None,
        now_clears=assessment.still_clears if known else None,
        was_reason=assessment.current_reason,
        now_reason=assessment.upcoming_reason)


# ------------------------------------------------- CL-1162: schedule changes, told

#: The kinds of a schedule change, read from its own two dates (R-CL1162-1).
KIND_ANNOUNCED = "ANNOUNCED"    # recorded before it takes effect: notice
KIND_LANDED = "LANDED"          # recorded the day it takes effect
KIND_RESTATED = "RESTATED"      # recorded AFTER it took effect: a past restated


@dataclass(frozen=True)
class ScheduleChangeNotice:
    """One registered schedule version that replaced an earlier one on its key.

    F74 / CL-1162 (2026-12-11, session A6; PROVISIONAL R-CL1162-1). Dated by
    `recorded_at`, the day the estate could first know it: of the 11 changes
    the shipped registry carried on 2026-12-11, 1 was announced (1 day), 8 were
    recorded the day they took effect, and 2 after it
    (`research/R-CL1162-fee-change-rejudge.md` section 1.1). A forward watch
    alone sees the first kind only."""
    instrument_id: str
    venue: str
    account_class: str
    before: str
    after: str
    version: str
    effective_from: date
    recorded_at: date
    kind: str

    @property
    def stood_until(self) -> date:
        """The last day a verdict could have stood on the OLD schedule: the
        later of the day it took effect and the day it was recorded."""
        return max(self.effective_from, self.recorded_at)

    def summary(self) -> str:
        return (f"{self.instrument_id}/{self.venue}: {self.before} -> {self.after} "
                f"({self.kind}; effective {self.effective_from}, recorded "
                f"{self.recorded_at})")


def schedule_changes(registry, *, on: date, lookback_days: int) -> list:
    """Every schedule version with an earlier sibling on its (instrument, venue,
    account class) key, RECORDED in `(on - lookback_days, on]`.

    Reads the registry's own schedules; prices nothing and re-judges nothing.
    Ordered by (recorded_at, instrument, venue, account class, version)."""
    lo = on - timedelta(days=int(lookback_days))
    by: dict = {}
    for s in getattr(registry, "_schedules", ()):
        by.setdefault((s.instrument_id, s.venue, s.account_class), []).append(s)
    out = []
    for versions in by.values():
        versions = sorted(versions, key=lambda s: s.effective_from)
        for prev, s in zip(versions, versions[1:]):
            if not (lo < s.recorded_at <= on):
                continue
            if s.effective_from > s.recorded_at:
                kind = KIND_ANNOUNCED
            elif s.effective_from == s.recorded_at:
                kind = KIND_LANDED
            else:
                kind = KIND_RESTATED
            out.append(ScheduleChangeNotice(
                instrument_id=s.instrument_id, venue=s.venue,
                account_class=s.account_class,
                before=f"{prev.schedule_id}@{prev.version}",
                after=f"{s.schedule_id}@{s.version}", version=str(s.version),
                effective_from=s.effective_from, recorded_at=s.recorded_at,
                kind=kind))
    out.sort(key=lambda n: (n.recorded_at, n.instrument_id, n.venue,
                            n.account_class, n.version))
    return out


def _instrument_base(name) -> str:
    """Upper-cased, `-` dropped, any `.SUFFIX` dropped: `CHFSGD.FOREX`,
    `chfsgd` and `CHF-SGD` agree. A known limit: two listings of one ticker on
    different exchanges (`AMD.US`, `AMD.LSE`) also agree."""
    return str(name or "").split(".")[0].replace("-", "").upper()


def verdicts_on_superseded(notice: ScheduleChangeNotice, tester_rows,
                           pass_rows) -> tuple:
    """(tester ids, creation pass ids) on the notice's instrument dated before
    `notice.stood_until`: the verdicts that stood on the superseded schedule.
    The caller supplies the rows: tester rows with `verified_on` (already
    read through the void list, `forward_registry`) and creation pass rows
    with `run_on`; an undated row is left out."""
    base = _instrument_base(notice.instrument_id)
    cut = notice.stood_until.isoformat()

    def pick(rows, field):
        ids = []
        for r in rows or ():
            when = str(r.get(field) or "")[:10]
            if (when and when < cut
                    and _instrument_base(r.get("instrument")) == base):
                ids.append(str(r.get("strategy_id") or "?"))
        return tuple(sorted(set(ids)))

    return pick(tester_rows, "verified_on"), pick(pass_rows, "run_on")
