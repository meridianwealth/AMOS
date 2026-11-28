"""The parameter store — fitted parameter sets, resolved bitemporally.

R-PS-2: `runtime/`. `contracts/` holds definitions without state; `runtime/`
holds stateful services and ledgers.

R-PS-1, VERBATIM:

    A fitted parameter set carries two times, and both bind:
    fit_input_span_end <= effective_at guards data lookahead; recorded_at <=
    effective_at guards selection lookahead. Neither implies the other — a set
    stamped June but fitted through August passes a knowledge-time-only check
    for a July call while carrying six weeks of future data. Absence and
    ambiguity follow CostRegistry: no default, no nearest match, raise.
    Recorded limit: this checks against a declaration; declarations are graded
    as Track B's sidecars grade theirs.

WHY §29's PRECEDENT SUPPLIES ONE TIME AND NOT THE OTHER
========================================================
`CostSchedule.covers(as_of, known_by)` carries a single knowledge axis because
**a cost schedule is OBSERVED**: the venue changed its fee, we learned of it,
and the only lookahead question is whether we knew yet.

**A parameter set is INFERRED**, from a span of data — which adds a second
axis the precedent has no analogue for. A set can be honestly recorded in June
and still carry August's data if it was fitted later and back-stamped. The
knowledge-time check passes; the data lookahead is total. That is why both
conjuncts bind and why neither implies the other, and it is the half addendum
61's paraphrase of this ruling silently dropped.

TWO BREAKS FROM THE PRECEDENT, WRITTEN INTO THE SPEC
=====================================================
**1. `effective_from` IS A CHOICE HERE, NOT A FACT.** For a cost schedule it
is when the venue changed its fee — an event in the world that we record. For
a parameter set it is **when we decided to deploy**, which is a governance
act. So it carries `effective_from_decided_by` and
`effective_from_decision_basis`: a date nobody owns is a date nobody can
question.

**2. `stated_gaps` IS MORE LOAD-BEARING HERE.** A cost schedule's gaps qualify
a price. A fit's gaps qualify every call the parameters ever produce, and they
travel with the parameters or they are lost. The measured **~1.1 effective
instruments at ρ̄ = 0.814 against §46's minimum of 2** is a stated gap on any
fit using BTC and ETH, and `BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP` is provided so
it is quoted rather than re-typed.

FOUR FIELDS WITH NO CostSchedule ANALOGUE
==========================================
Because a schedule is observed and a parameter set is inferred, the inference
itself must be recorded:

* `fit_input_span_end` — R-PS-1's first conjunct. Nothing else can supply it.
* `state_count_diagnostic` — R-EST-3 requires the PER-CRITERION outcome, each
  conjunct's value AND verdict, not merely "two states". A conclusion without
  its four inputs cannot be re-examined, only re-run.
* `window_depth_bars` — R-EST-5's selected depth, in BARS, so each timeframe
  derives its own duration.
* `rng_seed` — a parameter set is reproducible only if its seed is. Required,
  not optional: a fit with no recorded seed cannot be re-derived, and "there
  was no randomness" is itself a claim worth recording as seed 0.

RESOLUTION POSTURE
==================
Injected once at construction, resolved per call — the estate's uniform shape
(`CostModel(registry=…)`, `RegimeAssess(estimator=…)`,
`RuntimePipeline(capital_state=…)`).

On a call no set covers: **RAISE**, per `CostScheduleAbsent`. Specifically NOT
a flat distribution with `INSUFFICIENT_HISTORY` — that reason is about DATA
DEPTH, and using it for absent parameters would state one fault under
another's name. `contracts/regime.py` already refuses that error class when it
rejects `MIXED_OR_UNCERTAIN` as a support member.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

#: The stated gap R-EST-6 records, quoted rather than re-typed at each fit.
#:
#: R1 — BASIS: measured. BTC/ETH ρ̄ = 0.814 gives ~1.1 effective instruments
#: against §46's minimum of 2. §46's SCOPE clause limits this to STRATEGY
#: EVIDENCE and it does not bind conformance grading — it binds when estimator
#: output is offered as strategy evidence, requires a recorded waiver there,
#: and closes only with a non-crypto instrument.
BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP = (
    "Effective instruments ~1.1 (BTC/ETH mean correlation 0.814) against "
    "§46's minimum of 2. Binding only where this fit's output is offered as "
    "STRATEGY EVIDENCE, where it requires a recorded waiver; it does not bind "
    "conformance grading (§46 SCOPE). ~~Closable only with a non-crypto "
    "instrument, and none is an estimator input today.~~ "
    "**LAST CLAUSE CORRECTED 2026-08-21 BY MEASUREMENT.** A non-crypto "
    "instrument is NECESSARY AND NOT SUFFICIENT: BTC+ETH+ISUS.LSE measures "
    "1.959 effective instruments and FAILS the minimum of 2, narrowly. What "
    "closes it is a DIVERSIFYING instrument — adding ISWD.LSE reaches only "
    "1.992 because it duplicates ISUS's exposure, while ISDE.LSE reaches "
    "2.236. See artifacts/effective_instruments_measurement_2026-08-21.md."
)

#: **THE MEASUREMENT BEHIND THE CORRECTION ABOVE**, named so a reader can check
#: it rather than take the clause on trust. Dated returns from the estate's own
#: two price CSVs, aligned by date, through `compliance.shortlist`'s own
#: correlation and effective-count functions.
#:
#: R1 — BASIS: derived from data, 2026-08-21, n=2742 daily returns over
#: 2015-01-02 → 2026-08-03.
#:
#: **A DISAGREEMENT THIS CONSTANT DOES NOT RESOLVE.** The gap above records
#: BTC/ETH ρ̄ = 0.814; the same measurement over the aligned window gives
#: 0.5885. The windows differ and possibly the return convention does too.
#: Neither is asserted here to be wrong — it is recorded because two
#: measurements of one quantity disagree and governance reads only one of them.
EFFECTIVE_INSTRUMENTS_MEASURED_2026_08_21 = {
    ("BTC", "ETH"): 1.259,
    ("BTC", "ETH", "ISUS.LSE"): 1.959,
    ("BTC", "ETH", "ISUS.LSE", "ISWD.LSE"): 1.992,
    ("BTC", "ETH", "ISUS.LSE", "ISDE.LSE"): 2.236,
    ("BTC", "ETH", "XRP", "ISUS.LSE"): 2.123,
}

#: §46.9's ratified minimum. **A THRESHOLD, NOT A MEASUREMENT** — the measured
#: ~1.1 lives in `BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP` above and is deliberately
#: not restated here, because two homes for one figure is R-002's shape.
EFFECTIVE_INSTRUMENTS_MINIMUM = 2

#: The `ParameterSet.parameters` key naming what a fit actually READ. This is
#: the checkable value the unblocker below is anchored on: a string in a
#: registered parameter set, not a claim about intent.
ESTIMATOR_INPUT_SERIES_KEY = "source_series"

#: What would unblock C3-3, and it lives HERE rather than in the scenario
#: harness because the fact it points at lives here — one home for one fact.
#:
#: **Deliberately anchored on values, not on an intention**, on
#: `universe_applicability.MULTI_INSTRUMENT_UNBLOCKER`'s pattern. It is NOT
#: that constant reused: that one is anchored on `traded_universe` — what Apex
#: TRADES — and C3-3's condition is what the estimator READS. The two can move
#: independently in either direction.
#:
#: **THE BLOCKER IS THE INPUT, NOT THE EMITTER**, and that is the whole reason
#: this is BLOCKED rather than R3_MECHANISM_ABSENT. An emitter could be written
#: today; it would observe nothing, and a scenario that passes because its
#: detector saw nothing is a vacuous pass. Routing C3-3 at the missing emitter
#: would name a gap a week of work closes while leaving the real one — no
#: cross-asset input to detect stress ACROSS — untouched.
#:
#: **IT IS A CONJUNCTION, AND BOTH HALVES ARE REQUIRED.**
#: Neither half alone is sufficient, and each fails in a different direction:
#:
#: * MEMBERSHIP ALONE IS COARSE. A listed miner or a crypto-treasury equity is
#:   a non-crypto instrument by any register and moves with crypto anyway, so
#:   the half would read satisfied while the estimator still sees one factor.
#: * THE COUNT ALONE IS WINDOWED AND INVERTS. Effective instruments is computed
#:   from a correlation over a window, and correlation COMPRESSES under stress
#:   — so it reads highest in calm and collapses exactly when the
#:   liquidity-stress condition C3-3 tests arrives. It can also clear on crypto
#:   alone: XRP's lower correlation to BTC and ETH is the existence proof.
#:
#: A conjunction can therefore only fire LATER than either half, never earlier,
#: which is the safe direction for an unblocker.
#:
#: **NEITHER HALF IS INVENTED.** The count is §46.9's ratified threshold, held
#: above as `EFFECTIVE_INSTRUMENTS_MINIMUM`. Membership is
#: `BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP`'s own closing words.
CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER = (
    "CROSS-ASSET INPUTS THE ESTIMATOR ACTUALLY READS. Two conditions, BOTH "
    "required: (1) a NON-CRYPTO INSTRUMENT among the estimator's inputs — a "
    f"registered parameter set whose `{ESTIMATOR_INPUT_SERIES_KEY}` names one, "
    "which is `BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP`'s own closure condition "
    "('closable only with a non-crypto instrument, and none is an estimator "
    "input today'); AND (2) EFFECTIVE INSTRUMENTS of at least "
    f"{EFFECTIVE_INSTRUMENTS_MINIMUM}, §46.9's ratified minimum, against the "
    "~1.1 that gap records. NEITHER HALF ALONE: membership alone is coarse — a "
    "listed miner or crypto-treasury equity satisfies it while moving with "
    "crypto; the count alone is WINDOWED and INVERTS — correlation compresses "
    "under stress, so it reads highest in calm and collapses exactly when the "
    "liquidity-stress condition C3-3 tests arrives, and it can clear on crypto "
    "alone, XRP's lower correlation to BTC and ETH being the existence proof. "
    "THE BLOCKER IS THE INPUT, NOT THE EMITTER: an emitter could be written "
    "today and would observe nothing, which would convert an honest BLOCKED "
    "into a vacuous pass."
)


def estimator_input_series(parameter_sets) -> tuple:
    """The distinct series every registered fit read, in first-seen order.

    **The checkable value**, and it takes the sets as an ARGUMENT rather than
    importing them: `regime_parameters` imports this module, so reaching the
    other way would be a cycle. The caller supplies what is registered; this
    function only reads it.
    """
    seen = []
    for parameter_set in parameter_sets:
        series = parameter_set.parameters.get(ESTIMATOR_INPUT_SERIES_KEY)
        if series is not None and series not in seen:
            seen.append(series)
    return tuple(seen)


def cross_asset_estimator_inputs_unblocker() -> str:
    """What would unblock C3-3.

    Reached through a function so a harness REFERENCES this condition rather
    than copying it — `universe_applicability.shared_unblocker()`'s shape, and
    for its reason: an inline copy drifts the moment the fit changes.
    """
    return CROSS_ASSET_ESTIMATOR_INPUTS_UNBLOCKER


class ParameterStoreError(ValueError):
    """Base for the store's refusals."""


class ParameterSetMalformed(ParameterStoreError):
    """A set does not declare what a fitted instance must."""


class ParameterSetAbsent(ParameterStoreError):
    """No parameter set covers this call. **THE REFUSAL.**

    Modelled on `CostScheduleAbsent`, and deliberately NOT a flat
    distribution with `INSUFFICIENT_HISTORY`: that reason is about data depth,
    and using it here would state one fault under another's name.
    """


class ParameterSetAmbiguous(ParameterStoreError):
    """More than one set covers this call.

    No nearest match and no tie-break — a silent choice between two fitted
    instances is a decision nobody recorded, and the two may differ in every
    parameter.
    """


@dataclass(frozen=True)
class StateCountDiagnostic:
    """R-EST-3's per-criterion outcome. **Each conjunct's value AND verdict.**

    The ruling requires three states only if ALL FOUR hold, and failing any,
    two. Recording only the conclusion ("two states") makes the selection
    unre-examinable: a later reader cannot tell whether it failed on the
    information criteria or on state occupancy, and those imply different
    next steps.

    `selected` is CHECKED against the conjuncts rather than trusted — a
    diagnostic claiming three while a conjunct failed is refused.
    """

    #: (name, value, passed) per criterion.
    criteria: tuple
    selected: int
    #: The two- and three-state fits' scores, so the comparison is re-runnable.
    detail: Mapping = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.selected not in (2, 3):
            raise ParameterSetMalformed(
                f"state count {self.selected} is neither 2 nor 3; R-EST-3 "
                "admits only those two specifications, and §21's cap of three "
                "is the ceiling the diagnostic operates under.")
        names = [c[0] for c in self.criteria]
        if len(self.criteria) != 4 or len(set(names)) != 4:
            raise ParameterSetMalformed(
                f"R-EST-3 names FOUR criteria and all four must be reported; "
                f"got {names}. A conclusion without its inputs cannot be "
                "re-examined, only re-run.")
        all_passed = all(bool(c[2]) for c in self.criteria)
        if self.selected == 3 and not all_passed:
            failed = [c[0] for c in self.criteria if not c[2]]
            raise ParameterSetMalformed(
                f"three states selected while {failed} failed. R-EST-3: "
                "select three only if ALL FOUR hold; failing any, take two.")

    @property
    def all_criteria_passed(self) -> bool:
        return all(bool(c[2]) for c in self.criteria)


@dataclass(frozen=True)
class ParameterSet:
    """One fitted instance. The envelope, on `CostSchedule`'s model."""

    # ── identity: family plus instance ────────────────────────────────────
    family: str
    instance_id: str
    model_version: str

    # ── the two times R-PS-1 binds, plus the interval ─────────────────────
    #: When this set became KNOWN. Guards SELECTION lookahead.
    recorded_at: str
    #: The last moment of data the fit consumed. Guards DATA lookahead.
    #: **The field §29's precedent has no analogue for.**
    fit_input_span_end: str
    #: When we DECIDED to deploy it — a governance act, not an observation.
    effective_from: str
    #: Exclusive, or None for open. Supersession closes it.
    effective_to: Optional[str] = None

    # ── the deploy decision's ownership (break 1 from the precedent) ──────
    effective_from_decided_by: str = ""
    effective_from_decision_basis: str = ""

    # ── the inference, recorded (no CostSchedule analogue) ────────────────
    state_count_diagnostic: Optional[StateCountDiagnostic] = None
    window_depth_bars: Optional[int] = None
    rng_seed: Optional[int] = None

    # ── the parameters themselves, and what qualifies them ────────────────
    parameters: Mapping = field(default_factory=dict)
    stated_gaps: tuple = ()
    supersedes: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.family or not self.instance_id:
            raise ParameterSetMalformed(
                "a parameter set needs BOTH a family and an instance id: "
                "`model_version` names a MODEL, not a fitted instance, so two "
                "refits of one version would otherwise be indistinguishable.")
        for name in ("recorded_at", "fit_input_span_end", "effective_from"):
            if not getattr(self, name):
                raise ParameterSetMalformed(
                    f"{self.instance_id}: {name} is required and has no "
                    "default. Both of R-PS-1's conjuncts need a time to "
                    "compare, and a defaulted one would be a claim nobody "
                    "made.")
        if self.effective_to is not None and self.effective_to <= self.effective_from:
            raise ParameterSetMalformed(
                f"{self.instance_id}: effective_to {self.effective_to} does "
                f"not follow effective_from {self.effective_from}.")
        if not self.effective_from_decided_by:
            raise ParameterSetMalformed(
                f"{self.instance_id}: effective_from is a CHOICE for a "
                "parameter set, not a fact about the world — for a cost "
                "schedule it is when the venue changed its fee; here it is "
                "when we decided to deploy. A date nobody owns is a date "
                "nobody can question, so a decider is required.")
        if self.rng_seed is None:
            raise ParameterSetMalformed(
                f"{self.instance_id}: rng_seed is required. A parameter set "
                "is reproducible only if its seed is, and 'there was no "
                "randomness' is itself a claim — record it as seed 0 rather "
                "than omitting the field.")
        if self.window_depth_bars is not None and self.window_depth_bars < 250:
            raise ParameterSetMalformed(
                f"{self.instance_id}: window_depth_bars "
                f"{self.window_depth_bars} is below R-EST-5's floor of 250 "
                "bars (Basel/FRTB-anchored), before taking the longest "
                "indicator warm-up into account.")
        # F114 / CL-688: a gap is a sentence, and one string is not a tuple of
        # them — `adaptive_apex/contracts/declared_gaps.py`.
        from adaptive_apex.contracts.declared_gaps import shape_refusal
        why = shape_refusal(self, ("stated_gaps",))
        if why:
            raise ParameterSetMalformed(f"{self.instance_id}: {why}")

    @property
    def full_id(self) -> str:
        return f"{self.family}@{self.instance_id}"

    # ── R-PS-1's TWO CONJUNCTS, and they are separate on purpose ──────────

    def data_lookahead_ok(self, effective_at: str) -> bool:
        """`fit_input_span_end <= effective_at`. Guards DATA lookahead."""
        return self.fit_input_span_end <= effective_at

    def selection_lookahead_ok(self, effective_at: str) -> bool:
        """`recorded_at <= effective_at`. Guards SELECTION lookahead."""
        return self.recorded_at <= effective_at

    def in_effect_at(self, effective_at: str) -> bool:
        """Whether the deploy interval covers this moment."""
        if effective_at < self.effective_from:
            return False
        return self.effective_to is None or effective_at < self.effective_to

    def covers(self, effective_at: str) -> bool:
        """**BOTH CONJUNCTS, AND THE INTERVAL.**

        Named `covers` after `CostSchedule.covers(as_of, known_by)` because it
        is the same idea with one more axis — and the extra axis is exactly
        what makes a knowledge-time-only check insufficient here.
        """
        return (self.in_effect_at(effective_at)
                and self.data_lookahead_ok(effective_at)
                and self.selection_lookahead_ok(effective_at))


class ParameterStore:
    """Registered parameter sets, resolved per call.

    Injected once at construction and resolved per call, per the estate's
    uniform posture. The store never chooses between candidates and never
    substitutes a nearby one.
    """

    def __init__(self, sets: Sequence[ParameterSet] = ()):
        self._sets: list[ParameterSet] = []
        for parameter_set in sets:
            self.register(parameter_set)

    def register(self, parameter_set: ParameterSet) -> ParameterSet:
        if any(s.full_id == parameter_set.full_id for s in self._sets):
            raise ParameterStoreError(
                f"{parameter_set.full_id} is already registered. A second set "
                "under one identity makes resolution ambiguous by "
                "construction.")
        if (parameter_set.supersedes
                and not any(s.full_id == parameter_set.supersedes
                            for s in self._sets)):
            raise ParameterStoreError(
                f"{parameter_set.full_id} supersedes "
                f"{parameter_set.supersedes!r}, which is not registered.")
        self._sets.append(parameter_set)
        return parameter_set

    def __len__(self) -> int:
        return len(self._sets)

    def __iter__(self):
        return iter(self._sets)

    def resolve(self, *, effective_at: str,
                family: Optional[str] = None) -> ParameterSet:
        """The set governing a call at `effective_at`. **Raises or returns.**

        No default, no nearest match, no tie-break — `CostRegistry.resolve`'s
        posture, and the refusal message distinguishes the FOUR reasons a
        resolution can fail, because "no parameters" and "parameters that
        would be lookahead" call for different responses.
        """
        candidates = [s for s in self._sets
                      if family is None or s.family == family]
        if not candidates:
            raise ParameterSetAbsent(
                f"no parameter set registered"
                + (f" for family {family!r}" if family else "")
                + ". A call cannot be made against parameters that do not "
                "exist, and this is a refusal rather than a flat distribution "
                "with INSUFFICIENT_HISTORY — that reason is about data depth "
                "and would state one fault under another's name.")

        covering = [s for s in candidates if s.covers(effective_at)]
        if len(covering) == 1:
            return covering[0]
        if len(covering) > 1:
            raise ParameterSetAmbiguous(
                f"{len(covering)} parameter sets cover {effective_at}: "
                f"{[s.full_id for s in covering]}. There is no tie-break: a "
                "silent choice between two fitted instances is a decision "
                "nobody recorded, and they may differ in every parameter.")

        # Nothing covers it. Say WHICH conjunct failed — the whole point of
        # the two being separate.
        in_window = [s for s in candidates if s.in_effect_at(effective_at)]
        data_fail = [s.full_id for s in in_window
                     if not s.data_lookahead_ok(effective_at)]
        selection_fail = [s.full_id for s in in_window
                          if not s.selection_lookahead_ok(effective_at)]

        detail = ""
        if data_fail:
            detail += (f" DATA LOOKAHEAD blocked {data_fail}: their "
                       "fit_input_span_end is after the moment the call "
                       "describes, so they were fitted on data the call "
                       "cannot have seen.")
        if selection_fail:
            detail += (f" SELECTION LOOKAHEAD blocked {selection_fail}: their "
                       "recorded_at is after that moment, so they were not "
                       "yet known when the call was made.")
        if not in_window:
            detail = (" No set's deploy interval covers it either; the "
                      "nearest is not substituted.")

        raise ParameterSetAbsent(
            f"no parameter set covers {effective_at}."
            + detail
            + " Both of R-PS-1's conjuncts bind and neither implies the "
              "other: a set stamped June but fitted through August passes a "
              "knowledge-time-only check for a July call while carrying six "
              "weeks of future data.")
