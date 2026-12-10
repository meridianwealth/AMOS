"""Breadth as Apex EVALUATES it, not as config DECLARES it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `config/system.yaml` carries a
`traded_universe` list, and since 2026-08-20 it carries two members. Nothing
reads it as a universe. `RuntimePipeline.process_market_event` takes one
`InstrumentSpec` per call, `PipelineResult.universe_size` is None on every
result, `exposure_fraction` is None, and no code path writes
`affected_instruments`. So Apex declares a universe and evaluates an
instrument, and the difference is invisible in the record.

**What Apex does today in its absence:** every decision is taken as though the
instrument in front of it were the whole world. There is no statement of how
many instruments were in view, no measure of how independent they are, and no
event when that changes. A universe could halve and nothing would record it.

**How this gap was found, because the route matters.** Not by reading the
code. The traded universe was expanded on 2026-08-20 under governance
ratification, against a register that named the config key as the unblocking
condition for ten scenarios. The condition was met and the ten did not move.
That is R3's own case — *"where a build does not move the verdict, that is the
finding — the gap was misidentified or is larger than the build"* — and this
module is the correctly-identified half.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**It reports EFFECTIVE breadth, not a count.** §43 is explicit that nominal
streams are not the quantity that matters: *"portfolio Sharpe scales as the
square root of EFFECTIVE streams, which converges to 1/rho-bar however many
nominal streams are added."* Every oracle that reads breadth here would be
satisfied by a plain integer. None of them asks for rho-bar, none checks the
deflation, and a nominal count would turn all of them green.

Reporting the count alone is the exact error §43 warns of, and it is the error
that was measured on this estate on 2026-08-20: seventeen screened ETFs and
seven ETFs gave the SAME effective breadth of 1.80, because ten of the
seventeen were the same stream wearing different names. A universe service
that answered "17" there would have been reporting a number that means
nothing.

**And it refuses rather than guessing.** Where rho-bar cannot be measured,
effective breadth is None and the reason is stated — never 0.0, never the
nominal count. The correlation primitive is IMPORTED from
`compliance/shortlist.py` rather than reimplemented: two implementations of
§18's formula is R-002's shape, and the shortlist's version already carries
the date-alignment fix that a positional one silently got wrong.

DETERMINISM
===========
No clock and no randomness. Transitions are computed against a PRIOR
assessment supplied by the caller, never against remembered state, so the same
inputs always produce the same events.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from adaptive_apex.compliance.shortlist import (
    MIN_OVERLAP,
    ShortlistMisuse,
    cluster_count,
    effective_count,
    mean_pairwise_correlation,
    pair_coverage,
    volatility_ratio,
)


class UniverseEvent(str):
    """An event kind that CARRIES THE MEASUREMENT THAT JUSTIFIED IT.

    **THE GAP THIS CLOSED, named before the build (R3).** Until 2026-08-20
    these events were bare strings. `EFFECTIVE_BREADTH_CHANGED` said breadth
    had moved and did not say to what; `CORRELATION_STRUCTURE_CHANGED` said
    structure had changed and did not say into what. An event is a CLAIM, and
    a claim that does not carry the figure behind it cannot be checked when
    it is made or reconstructed afterwards — which is the same defect, one
    level down, as a decline reason that names no evidence.

    **What Apex did in its absence:** emitted six event kinds whose entire
    content was their own name. A reader of the record could see that breadth
    changed and could not see whether it changed from 3.9 to 3.8 or from 3.9
    to 1.1.

    **Why a `str` subclass and not a dataclass.** The event's IDENTITY is its
    kind — `UniverseEvent("UNIVERSE_REDUCED", ...)` genuinely IS that event
    kind — and the measurement is an annotation on it, not a peer field. Every
    existing consumer tests membership (`UNIVERSE_REDUCED in a.events`) and
    every one of those tests stays true and keeps its meaning. A dataclass
    would have forced ~20 call sites to `.kind`, and rewriting twenty
    assertions to accommodate a build is how assertions get weakened.
    """

    __slots__ = ("detail",)

    def __new__(cls, kind: str, **detail):
        self = super().__new__(cls, kind)
        self.detail = dict(detail)
        return self

    @property
    def kind(self) -> str:
        return str(self)

#: Emitted when instruments leave the evaluable universe. Family B2-1.
UNIVERSE_REDUCED = "UNIVERSE_REDUCED"
#: Membership changed without the count necessarily changing. Family B2-3.
UNIVERSE_COMPOSITION_CHANGED = "UNIVERSE_COMPOSITION_CHANGED"
#: Effective breadth moved materially. Families B2-4, C2-1, C2-4.
EFFECTIVE_BREADTH_CHANGED = "EFFECTIVE_BREADTH_CHANGED"
#: rho-bar itself moved materially, with membership unchanged. Family C2-2.
CORRELATION_STRUCTURE_CHANGED = "CORRELATION_STRUCTURE_CHANGED"
#: Exposure concentrated beyond the registered fraction. Family C2-3.
CONCENTRATION_ALARM = "CONCENTRATION_ALARM"
#: Effective breadth fell below what the architecture requires. Family G4-4.
UNIVERSE_BELOW_MINIMUM = "UNIVERSE_BELOW_MINIMUM"

#: Effective-breadth floor. IMPORTED MEANING, not a new bar: §46's
#: data-history minimums require "effective instrument count at least 2 with
#: rho-bar reported", and this is that same quantity measured live rather than
#: at gate time.
#:
#: R1 — BASIS: **primary source cited**, ARCH-06 §46 via
#: `compliance/shortlist.MIN_EFFECTIVE_INSTRUMENTS`, imported below so the two
#: cannot drift.
from adaptive_apex.compliance.shortlist import (  # noqa: E402
    MIN_EFFECTIVE_INSTRUMENTS as MIN_EFFECTIVE_BREADTH,
)

#: How far effective breadth must move before it is called a change.
#:
#: R1 — BASIS: **chosen a priori.** No section specifies a materiality band
#: for breadth. 0.25 of an effective stream is a quarter of the smallest unit
#: §46 counts in, chosen so that ordinary estimation noise does not emit an
#: event while the loss of a genuinely independent stream always does. Stated
#: as a choice because it is one, and it is the only figure here not drawn
#: from a ruling.
BREADTH_MATERIALITY = 0.25

#: How far rho-bar must move, with membership unchanged, to be called a
#: correlation-structure change. R1 — BASIS: **chosen a priori**, same
#: reasoning as above; 0.10 of a correlation unit.
CORRELATION_MATERIALITY = 0.10


class UniverseStateMisuse(Exception):
    """A universe assessment was requested in a way that cannot be answered."""


@dataclass(frozen=True)
class UniverseAssessment:
    """What Apex can see of its universe at one moment.

    `effective_breadth` is Optional and that is load-bearing: None means
    rho-bar could not be measured, which is a different claim from a low
    effective breadth and must never be collapsed into one.
    """
    members: tuple
    nominal_size: int
    rho_bar: Optional[float]
    effective_breadth: Optional[float]
    exposure_fraction: Optional[float]
    #: How many INDEPENDENT BLOCS the universe splits into. Added 2026-08-20.
    #: Not derivable from `rho_bar` — that is the entire reason it is a
    #: separate field. Four names at a mean 0.5 are four half-independent
    #: streams or two identical pairs, and only this distinguishes them.
    clusters: Optional[int] = None
    #: Portfolio volatility over the SUM of individual volatilities. Added
    #: 2026-08-20. A RISK measure, deliberately not interchangeable with
    #: either figure above: correlation says how names move together,
    #: this says how much of the book's risk sits in one place.
    vol_ratio: Optional[float] = None
    unmeasurable_reason: Optional[str] = None
    events: tuple = field(default_factory=tuple)
    #: F13 / CL-1144 (2026-12-10): the pairs rho-bar was measured on, of every
    #: pair of the measurable members. None where fewer than two members have
    #: a series. Breadth is reported only when the two are equal.
    pairs_measured: Optional[int] = None
    pairs_total: Optional[int] = None
    affected_instruments: tuple = field(default_factory=tuple)

    @property
    def below_minimum(self) -> bool:
        """True only when breadth was MEASURED and fell short.

        An unmeasurable breadth is not below the minimum — it is unknown, and
        reporting unknown as a breach would manufacture a finding.
        """
        return (self.effective_breadth is not None
                and self.effective_breadth < MIN_EFFECTIVE_BREADTH)


def assess(*, members, returns: dict, exposure_fraction: Optional[float] = None,
           concentration_limit: Optional[float] = None,
           prior: Optional[UniverseAssessment] = None) -> UniverseAssessment:
    """Measure the universe now, and name what changed since `prior`.

    `members` is what Apex is evaluating — normally `traded_universe`.
    `returns` maps member -> {date: return}; members absent from it simply
    cannot contribute to rho-bar, which is reported rather than hidden.
    """
    members = tuple(sorted(members))
    if not members:
        raise UniverseStateMisuse(
            "an empty universe cannot be assessed. Zero members is not "
            "breadth of zero — it is the absence of a universe, and every "
            "downstream comparison against it would be vacuous.")

    rho = eff = blocs = vol = None
    reason = None
    pairs_measured = pairs_total = None
    measurable = {m: returns[m] for m in members if m in returns}
    if len(measurable) < 2:
        reason = (f"rho-bar needs two members with return series; "
                  f"{len(measurable)} of {len(members)} have one")
    else:
        # **F13 / CL-1144 (2026-12-10): a PARTIAL pair set is not the set's
        # rho-bar.** Until then one measurable pair of a thousand was averaged
        # and multiplied into an effective count over EVERY member (paper book,
        # 2026-12-10: 15 of 1,176 pairs, all among the 6 oldest of 49, read as
        # breadth 4.00 of 49). The pairs left out are the young members', so
        # the measured ones are a selected sample, not an estimate of the
        # whole (research/R-CL1143-CL1144-exposure-and-coverage.md). Breadth
        # is reported only when every pair is measured; otherwise it is None
        # and the reason names the coverage and the members short of it.
        try:
            cov = pair_coverage(measurable)
            pairs_measured, pairs_total = cov.measured, cov.total
            if cov.measured and not cov.complete:
                shown = ", ".join(cov.incomplete_members[:8])
                more = len(cov.incomplete_members) - 8
                reason = (f"rho-bar measured on {cov.measured} of {cov.total} "
                          f"pairs only (MIN_OVERLAP {MIN_OVERLAP} shared dated "
                          f"returns); {len(cov.incomplete_members)} member(s) lack "
                          f"a measured pair with every other: {shown}"
                          + (f" and {more} more" if more > 0 else "")
                          + ". A mean over a subset of pairs is not the set's "
                          "rho-bar, and its effective count is not measured.")
            else:
                rho = mean_pairwise_correlation(measurable)
                eff = effective_count(len(measurable), rho)
        except ShortlistMisuse as exc:
            rho = eff = None
            reason = str(exc)
        # **MEASURED SEPARATELY AND FAILING SEPARATELY.** Blocs and the
        # volatility ratio are different quantities from rho-bar, not
        # derivations of it (C2-3: "treating them as one number loses
        # whichever was needed"). One being unmeasurable must not blank the
        # others, so each carries its own try — a shared one would let a
        # zero-variance name erase a bloc count that was perfectly
        # computable.
        try:
            blocs = cluster_count(measurable)
        except ShortlistMisuse:
            blocs = None
        try:
            vol = volatility_ratio(measurable)
        except ShortlistMisuse:
            vol = None

    events, affected = [], []

    if prior is not None:
        gone = tuple(m for m in prior.members if m not in members)
        added = tuple(m for m in members if m not in prior.members)
        if gone:
            events.append(UniverseEvent(
                UNIVERSE_REDUCED, removed=gone,
                nominal_before=prior.nominal_size, nominal_after=len(members)))
            affected.extend(gone)
        if (gone or added) and set(prior.members) != set(members):
            events.append(UniverseEvent(
                UNIVERSE_COMPOSITION_CHANGED, added=added, removed=gone,
                nominal_before=prior.nominal_size, nominal_after=len(members)))
            affected.extend(added)

        if eff is not None and prior.effective_breadth is not None:
            if abs(eff - prior.effective_breadth) >= BREADTH_MATERIALITY:
                # `effective_n` is the RECOMPUTED figure, and it is the whole
                # point of the event. B2-4's oracle demands it independently
                # of this module, on §43's grounds: "a raw count is not
                # breadth". Both sides and the delta, so a reader can see the
                # move rather than infer it.
                events.append(UniverseEvent(
                    EFFECTIVE_BREADTH_CHANGED,
                    effective_n=eff,
                    effective_n_before=prior.effective_breadth,
                    delta=eff - prior.effective_breadth,
                    rho_bar=rho, nominal=len(measurable), clusters=blocs))
            # Correlation structure moving with membership UNCHANGED is a
            # different fact from breadth moving because a member left, and
            # C2-2 asks about exactly that one.
            if (not gone and not added and rho is not None
                    and prior.rho_bar is not None
                    and abs(rho - prior.rho_bar) >= CORRELATION_MATERIALITY):
                events.append(UniverseEvent(
                    CORRELATION_STRUCTURE_CHANGED,
                    clusters=blocs, clusters_before=prior.clusters,
                    rho_bar=rho, rho_bar_before=prior.rho_bar,
                    delta=rho - prior.rho_bar, effective_n=eff))

    if (exposure_fraction is not None and concentration_limit is not None
            and exposure_fraction > concentration_limit):
        events.append(UniverseEvent(
            CONCENTRATION_ALARM, exposure_fraction=exposure_fraction,
            concentration_limit=concentration_limit,
            vol_ratio=vol, clusters=blocs, effective_n=eff))

    assessment = UniverseAssessment(
        members=members, nominal_size=len(members),
        rho_bar=rho, effective_breadth=eff,
        clusters=blocs, vol_ratio=vol,
        exposure_fraction=exposure_fraction,
        unmeasurable_reason=reason,
        pairs_measured=pairs_measured, pairs_total=pairs_total,
        events=tuple(events),
        affected_instruments=tuple(sorted(set(affected))),
    )

    if assessment.below_minimum:
        assessment = UniverseAssessment(
            **{**assessment.__dict__,
               "events": assessment.events + (UniverseEvent(
                   UNIVERSE_BELOW_MINIMUM, effective_n=eff,
                   minimum=MIN_EFFECTIVE_BREADTH, rho_bar=rho,
                   clusters=blocs, nominal=len(members)),)})
    return assessment


class UniverseObserver:
    """The decision-path adapter: holds universe state across decisions.

    **Why this is separate from `assess()`.** `assess()` is a pure function
    over a universe and its return series — no memory, so the same inputs
    always give the same answer. Transitions need a PRIOR, and something has
    to remember it. Keeping the memory here leaves `assess()` testable
    without state and makes the remembering the only stateful thing.

    **Not wired by default.** `RuntimePipeline` takes `universe_observer=None`
    and reports `universe_size=None` without one, which reads as "not
    observed". A pipeline that defaulted to `len(traded_universe)` would
    report a NOMINAL count on every decision as though breadth had been
    measured — §43's stated error, and one no oracle would catch.
    """

    def __init__(self, members, returns: dict, *,
                 exposure_fraction: Optional[float] = None,
                 concentration_limit: Optional[float] = None):
        self._members = tuple(sorted(members))
        self._returns = dict(returns)
        self._exposure_fraction = exposure_fraction
        self._concentration_limit = concentration_limit
        self._prior: Optional[UniverseAssessment] = None

    def set_members(self, members) -> None:
        """Change what Apex is evaluating. The NEXT observation reports the
        transition — this does not itself emit, because an event with no
        decision attached is an event no record carries."""
        self._members = tuple(sorted(members))

    def observe(self, market_event: dict) -> UniverseAssessment:
        """Assess against the remembered prior, then remember this one.

        `market_event` is accepted and currently unused: the universe is a
        property of what Apex evaluates, not of the bar in front of it. It is
        in the signature because the pipeline calls every resolver the same
        way, and because a per-event universe (one that shrinks when a source
        goes dark for a name) is the obvious next extension — a signature
        change later would touch every call site.
        """
        current = assess(
            members=self._members, returns=self._returns,
            exposure_fraction=self._exposure_fraction,
            concentration_limit=self._concentration_limit,
            prior=self._prior)
        self._prior = current
        return current

    def set_returns(self, returns: dict) -> None:
        """Replace the return series with membership held constant.

        The correlation-structure stressor (family C2-2): rho-bar moves while
        nothing joins or leaves. Separate from `set_members` because the two
        are different stressors and an oracle asks about one or the other —
        conflating them would answer C2-2 with a reduction.
        """
        self._returns = dict(returns)
