"""PREDICTION: which regime at t+k, and why persistence is the bar to beat.

THE MEASURED OUTCOME — READ THIS BEFORE THE DESIGN BELOW (dated 2026-10-07)
============================================================================
*Added by the F11 fold (fault CL-05: "the file does not say it failed").
Nothing below this block was deleted; where it is contradicted, this block
says so and the older text stays as written.*

**`RegimeForecaster` as ruled (FORECAST-2, R-EST-16 haircut 0.5) LOSES to the
right baseline, in every world measured.** `scripts/mc_f11_regime_modules.py`
re-measured it from this file's own code (seed 7; byte-identical on re-run;
artifact `artifacts/mc_f11_regime_modules.json`), 40/20/40 calendar split,
Brier skill against `HorizonClimatology` — the state-conditional climatology,
P(state at t+H | state at t) counted on the fit window:

    world (held-out bars)               ruled default   0.5 toward own base
    cross-asset calls       (677)          -8.7%            -36.5%
    9 ETFs, filtered labels (24,669)      -48.1%             -2.4%
    11 US stocks, untouched (39,522)      -53.4%             -1.1%

Each is outside its paired block-bootstrap 95% interval. Under the default
`DEFAULT_BASE_RATE = 0.5` the ruled forecast is worse than even the POINT
MASS on the two single-asset worlds (-20.8%, -28.4%): shrinking a calm
state's 6% exit rate toward 50% inflates the exit mass it was meant to tame.

**WHY THE RECORD SAID THE OPPOSITE.** Addendum 82 scored against a point mass
on the current state, and a point mass is the weakest probabilistic reference
there is: `HorizonClimatology`, which knows nothing about the bar in front of
it, beats it by 16-36% in every world. The "17.6% better than persistence"
below is reproduced IN KIND (+16.5%, own base, 9 ETFs) and is entirely the
climatology's gain, not the monitor's. The reference a probabilistic score
needs is climatology (Murphy 1973; Wilks, ch. 9); `score_probabilistic`
below now refuses to report a skill without one. Addendum 82's research
script was never committed, so its own figures cannot be re-run; addendum
88's -3.41% came from a third, also uncommitted, script.

**THE MONITOR IS NOT THE PROBLEM — THE COMPOSITION IS.** `regime_exit`
discriminates in every world (AUC 0.57-0.81 on its fitted states — weakest
on the volatile-advance state, 0.57-0.58 — and ~0.5 when its covariates are
shuffled). The ruled composition feeds P(regime ENDS
WITHIN H) into a slot that means P(state DIFFERS AT H); labels that flicker
and return make the two far apart. `AlignedForecaster` below fits the same
monitor on the forecaster's own target and beats `HorizonClimatology` in all
three worlds (+3.3%, +1.4%, and +4.8% on the untouched holdout — the
pre-registered criterion, intervals clear of zero). It is a CANDIDATE, wired
to no consumer: adopting it in place of the ruled composition is a question
about R-EST-16, which is Hussain's (ledger, F11 addendum).

**The 96.4% in the next section is ONE-BAR persistence** on the cross-asset
detector. This forecaster answers at five bars, where persistence measured
57.9% (cross-asset calls), 88.7% (9 ETFs) and 91.6% (11 stocks).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Detection says what regime this is;
the decay monitor says whether it is about to end. Neither says WHAT COMES
NEXT, and a sizing rule that wants to pre-position needs the successor, not
just the exit.

**What Apex does in its absence:** nothing forecasts at all.

WHY THE BAR IS 96.4% AND NOT 50%
=================================
Measured on the cross-asset detector: regimes persist across 96.4% of
consecutive bars. **So "tomorrow is today" is already a 96.4%-accurate
forecast**, and any model that cannot beat it has cost effort to be worse than
a constant. That baseline is not a rhetorical device here — `PersistenceOnly`
below IMPLEMENTS it, and `score` reports both, so a forecaster is always read
against the thing it has to beat rather than against zero.

**Which is why the useful question is the TURN, not the state.** Persistence
is wrong on exactly the 3.6% of bars where the regime changes, and that is the
whole of the available edge. A forecaster earns its place on those bars or not
at all.

THREE COMPONENTS, USABLE SEPARATELY — THE POINT OF THE SEAMS
=============================================================
  * detector alone      -> "what regime is this?"
  * monitor alone       -> "how fragile is it?"           (`regime_exit`)
  * forecaster alone    -> degrades to persistence, honestly and by default
  * forecaster + monitor-> exit probability splits mass off the current state
  * all three           -> the full path

`RegimeForecaster` takes its inputs as ARGUMENTS, not as constructor-wired
collaborators, so a caller holding only a state string can use it and a caller
holding the whole stack can too. **A monitor is optional and its absence is
recorded on the result**, never silently treated as zero exit probability.

THE TRANSITION MATRIX IS COUNTED, NOT ASSUMED
==============================================
Where a regime does end, the successor distribution is the empirical one from
the fit window — counted transitions, normalised per origin state. A uniform
prior over the other states would be a claim nobody measured, and the
transitions are strikingly non-uniform: dislocation resolves to risk-off far
more often than to calm.

DETERMINISM
===========
No clock, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

from adaptive_apex.runtime.parameter_store import ParameterSet, ParameterStore
from adaptive_apex.runtime.regime_exit import ExitAssessment, ExitMonitorError

FAMILY = "regime.forecast.transition"
#: **BUMPED FROM FORECAST-1 ON 2026-08-25** when the haircut below was
#: ratified. A behaviour change under an unchanged version string would make
#: two different models indistinguishable in the record, which is the whole
#: reason the field exists.
MODEL_VERSION = "FORECAST-2"

#: **R-EST-16 — THE CALIBRATION HAIRCUT. Ruled by Hussain, 2026-08-25.** (Titled R-EST-9 in
#: ledger addendum 82; the register's R-EST-9 is the 2026-08-14 oracle ruling.)
#:
#: The exit monitor's probability is shrunk toward the base rate before it is
#: allowed to move the forecast:
#:
#:     p_adj = base + HAIRCUT * (p_raw - base)
#:
#: R1 — BASIS: **derived from data.** Fitted on 23 instruments of daily closes
#: (BTC-USD and 22 ETFs, 1,500+ bars each), on a three-way split: the monitor
#: fitted on the first 40%, the haircut CHOSEN on the next 20%, and both
#: scored on the untouched final 40%. Validation chose 0.5; the best value on
#: the test slice was 0.4, and the two score identically to four decimals — an
#: overfit gap of 0.0000.
#:
#: WHY A HAIRCUT AND NOT A BETTER MODEL
#: =====================================
#: The monitor's problem was never DISCRIMINATION. It ranks fragile regimes
#: above stable ones with AUC 0.814, above 0.55 on 23 of 23 instruments. Its
#: problem is CALIBRATION, and only at the loud end:
#:
#:     it says  0-10%  ->  5.2% happen   (right)
#:     it says 40-50%  -> 44.8% happen   (right)
#:     it says 70-80%  -> 48.4% happen   (+26.6pp over-confident)
#:     it says 90-100% -> 52.7% happen   (+42.3pp over-confident)
#:
#: A model that is right about the ORDER and wrong about the LEVEL is the
#: textbook case for shrinkage — Platt (1999) for the parametric form,
#: Zadrozny & Elkan (2001) for the non-parametric. Refitting would have thrown
#: away a working ranker to fix a scaling error.
#:
#: WHAT IT BOUGHT, MEASURED ON THE HELD-OUT 40%
#: =============================================
#:     Brier, persistence point mass   0.2858
#:     Brier, raw monitor              0.2732   accuracy -6.02% vs persistence
#:     Brier, haircut at 0.5           0.2354   accuracy +0.00% vs persistence
#:
#: 17.6% better than persistence, 13.8% better than the raw monitor, and the
#: accuracy penalty is gone.
#:
#: **ACCURACY CANNOT SEE THIS, AND THAT IS THE POINT.** Accuracy reads only
#: the argmax, which does not move at all for any haircut at or below 0.5 —
#: it is flat at +0.00% across that whole range. The gain is entirely in the
#: DISTRIBUTION being honest rather than the label being different. Any
#: consumer that reads `most_likely` and discards the distribution receives
#: exactly none of this benefit; see the note on `Forecast.distribution`.
HAIRCUT = 0.5

#: The value the haircut shrinks toward when a caller supplies no base rate.
#: R1 — BASIS: **chosen a priori.** A caller that knows its own regime's exit
#: rate should pass it; this is the neutral fallback for one that does not,
#: and it is deliberately NOT a fitted number — a fitted global base rate
#: would be wrong for every individual state it was applied to.
DEFAULT_BASE_RATE = 0.5


@dataclass(frozen=True)
class Forecast:
    """A distribution over states at `horizon_bars` ahead."""

    #: **READ THIS, NOT `most_likely`, WHERE YOU CAN** (R-EST-16, 2026-08-25).
    #: The entire measured value of this forecaster lives in the distribution.
    #: On the held-out 40% of 23 instruments the distribution beats persistence
    #: by 17.6% on Brier score, while the argmax beats it by exactly 0.00% —
    #: the label does not move at all under the ratified haircut. A consumer
    #: that collapses this to `most_likely` receives none of the benefit and
    #: would be right to conclude the forecaster is worthless, because to that
    #: consumer it is.
    #:
    #: *Dated note, 2026-10-07 (F11, CL-05) — the paragraph above stands as
    #: written and is CONTRADICTED by measurement:* the 17.6% is skill against
    #: a point mass, and the state-conditional climatology (`HorizonClimatology`)
    #: beats that point mass by more, while beating this forecaster in all three
    #: measured worlds. Reading the distribution is still right; this
    #: forecaster's distribution is not yet worth reading. See the module's
    #: first block and `scripts/mc_f11_regime_modules.py`.
    distribution: Mapping[str, float]
    from_state: str
    horizon_bars: int
    #: PERSISTENCE_ONLY or EXIT_WEIGHTED. **A field, not a convention**: a
    #: caller must be able to tell a forecast that used a fragility estimate
    #: from one that could not.
    basis: str
    #: P(exit) that produced it, or None where no monitor was supplied.
    exit_probability: Optional[float] = None
    #: Why no monitor contributed, where none did.
    note: str = ""

    @property
    def most_likely(self) -> str:
        return max(self.distribution, key=self.distribution.get)


def count_transitions(states: Sequence[str]) -> dict:
    """Empirical successor distribution per origin state.

    **Counts CHANGES, not bars.** A state that persists 300 bars and then
    moves once contributes ONE transition, not 300 self-loops — otherwise
    every row would be dominated by self-transition and the matrix would
    restate persistence rather than describe what follows an exit.
    """
    counts = {}
    for a, b in zip(states, states[1:]):
        if a == b:
            continue
        counts.setdefault(a, {})
        counts[a][b] = counts[a].get(b, 0) + 1
    return {a: {b: n / sum(row.values()) for b, n in sorted(row.items())}
            for a, row in sorted(counts.items())}


def fit(states_by_date: Mapping, *, fit_input_span_end: str,
        recorded_at: str, effective_from: str, horizon_bars: int = 5,
        decided_by: str = "", decision_basis: str = "") -> ParameterSet:
    """Count transitions and persistence on rows at or before the span end."""
    dates = sorted(d for d in states_by_date if str(d) <= fit_input_span_end)
    if len(dates) < 250:
        raise ExitMonitorError(
            f"{len(dates)} labelled bars to {fit_input_span_end} against "
            "R-EST-5's floor of 250")
    seq = [states_by_date[d] for d in dates]
    same = sum(1 for a, b in zip(seq, seq[1:]) if a == b)
    return ParameterSet(
        family=FAMILY, instance_id=f"{FAMILY}@{fit_input_span_end}",
        model_version=MODEL_VERSION, recorded_at=recorded_at,
        fit_input_span_end=fit_input_span_end, effective_from=effective_from,
        effective_from_decided_by=decided_by,
        effective_from_decision_basis=decision_basis,
        window_depth_bars=len(dates), rng_seed=0,
        parameters={
            "transitions": count_transitions(seq),
            "persistence": same / max(len(seq) - 1, 1),
            "horizon_bars": horizon_bars,
        },
        stated_gaps=(
            "Transitions are FIRST-ORDER: the successor depends on the "
            "current state alone, not on the path that reached it.",
            "The matrix is counted on the fit window; a state that never "
            "exited in it has no row and the forecaster falls back to "
            "persistence for it, which is recorded on the result.",
        ))


class PersistenceOnly:
    """**The baseline, implemented rather than described.**

    Forecasts that the current state continues. 96.4% accurate on the
    measured window, which is the number any forecaster must beat.
    """

    model_version = "PERSISTENCE-0"

    def forecast(self, *, state: str, horizon_bars: int = 5) -> Forecast:
        return Forecast(distribution={state: 1.0}, from_state=state,
                        horizon_bars=horizon_bars, basis="PERSISTENCE_ONLY",
                        note="baseline: the current state continues")


class RegimeForecaster:
    """Composes detection, decay and transitions — each optional."""

    def __init__(self, store: ParameterStore):
        self._store = store
        self._resolved: Optional[ParameterSet] = None

    @property
    def model_version(self) -> str:
        if self._resolved is None:
            return MODEL_VERSION
        return (f"{MODEL_VERSION}@{self._resolved.instance_id}"
                f"/known={self._resolved.recorded_at}")

    def forecast(self, *, state: str, computed_at: str,
                 exit_assessment: Optional[ExitAssessment] = None,
                 base_rate: Optional[float] = None,
                 haircut: float = HAIRCUT) -> Forecast:
        """The state distribution `horizon_bars` ahead.

        **`exit_assessment=None` DEGRADES TO PERSISTENCE AND SAYS SO.** It is
        not treated as "no chance of exit", which would be a confident claim
        made out of an absence.

        **THE HAIRCUT IS APPLIED HERE, NOT IN THE MONITOR** (R-EST-16, ruled
        2026-08-25). The monitor's job is to report what it believes; shrinking
        its output at the source would destroy the raw probability that
        `ExitAssessment.probability` is supposed to carry, and would silently
        recalibrate every other consumer of the monitor at the same time. The
        correction belongs where the probability is USED to move a forecast.

        `base_rate` is what the probability is shrunk toward. Pass the state's
        own observed exit rate where it is known; `DEFAULT_BASE_RATE` is the
        neutral fallback and is not a fitted figure.

        `haircut=1.0` recovers the pre-ruling behaviour exactly, which is what
        makes the ruling's effect measurable rather than merely asserted.
        """
        self._resolved = self._store.resolve(effective_at=computed_at,
                                             family=FAMILY)
        horizon = self._resolved.parameters["horizon_bars"]
        successors = self._resolved.parameters["transitions"].get(state)

        if exit_assessment is None or exit_assessment.probability is None:
            return Forecast(
                distribution={state: 1.0}, from_state=state,
                horizon_bars=horizon, basis="PERSISTENCE_ONLY",
                note=("no exit probability supplied; forecasting persistence "
                      "rather than assuming the regime cannot end"))
        if not successors:
            return Forecast(
                distribution={state: 1.0}, from_state=state,
                horizon_bars=horizon, basis="PERSISTENCE_ONLY",
                exit_probability=exit_assessment.probability,
                note=(f"{state} never exited in the fit window, so no "
                      "successor distribution exists to spread mass over"))

        raw = max(0.0, min(1.0, exit_assessment.probability))
        base = DEFAULT_BASE_RATE if base_rate is None else max(0.0, min(1.0,
                                                                       base_rate))
        p_exit = max(0.0, min(1.0, base + haircut * (raw - base)))
        dist = {state: 1.0 - p_exit}
        for successor, share in successors.items():
            dist[successor] = dist.get(successor, 0.0) + p_exit * share
        total = sum(dist.values())
        return Forecast(
            distribution={k: v / total for k, v in dist.items()},
            from_state=state, horizon_bars=horizon, basis="EXIT_WEIGHTED",
            # **THE HAIRCUT PROBABILITY, WHICH IS THE ONE THAT ACTED.**
            # Reporting the raw figure here would describe a forecast nobody
            # made. The raw value is recoverable from the note.
            exit_probability=p_exit,
            note=(f"R-EST-16 haircut {haircut} applied: raw {raw:.4f} shrunk "
                  f"toward base {base:.4f} giving {p_exit:.4f}. The monitor "
                  "discriminates (AUC 0.814) but overstates loud alarms by up "
                  "to 42pp; the haircut corrects the level, not the ranking."
                  if haircut != 1.0 else
                  f"R-EST-16 haircut DISABLED (1.0); raw probability {raw:.4f} "
                  "used unshrunk. This is the pre-ruling behaviour and loses "
                  "6.02% accuracy against persistence."))


def score(forecasts: Mapping, actuals: Mapping) -> dict:
    """Forecast accuracy **against the persistence baseline, always.**

    `forecasts` — {ts: Forecast}. `actuals` — {ts: state at ts+horizon}.

    Reports the baseline beside the result and the TURN accuracy separately,
    because the aggregate is dominated by bars where nothing happened and a
    forecaster can look excellent while being wrong on every change.
    """
    shared = sorted(set(forecasts) & set(actuals))
    if not shared:
        return {"n": 0, "accuracy": None, "persistence_baseline": None,
                "turn_accuracy": None, "turns": 0}

    hits = base_hits = 0
    turns = turn_hits = 0
    for ts in shared:
        f, truth = forecasts[ts], actuals[ts]
        if f.most_likely == truth:
            hits += 1
        if f.from_state == truth:
            base_hits += 1
        else:
            turns += 1
            if f.most_likely == truth:
                turn_hits += 1
    return {
        "n": len(shared),
        "accuracy": hits / len(shared),
        "persistence_baseline": base_hits / len(shared),
        "lift_over_persistence": (hits - base_hits) / len(shared),
        # **The only bars where a forecaster can add anything.**
        "turns": turns,
        "turn_accuracy": (turn_hits / turns) if turns else None,
    }


# =========================================================================
# ADDED 2026-10-07 (F11, CL-05): the baseline a probabilistic forecast must
# beat, a composition that beats it, and a scorer that cannot omit it.
# =========================================================================

CLIMATOLOGY_FAMILY = "regime.forecast.horizon_climatology"
CLIMATOLOGY_VERSION = "CLIMATOLOGY-H1"
ALIGNED_VERSION = "FORECAST-H1"


def count_horizon_transitions(sequences: Sequence[Sequence[str]],
                              horizon_bars: int) -> dict:
    """P(state at t+H | state at t), counted over every bar of every sequence.

    **Counts BARS, not changes — the opposite of `count_transitions`, and
    deliberately.** That function describes what follows an exit; this one
    is the climatology a forecast at horizon H is scored against, so it must
    include the bars where nothing changed and the regimes that left and
    came back within H. Sequences are counted separately and pooled, so no
    pair spans two instruments.
    """
    counts: dict = {}
    for seq in sequences:
        for a, b in zip(seq, seq[horizon_bars:]):
            row = counts.setdefault(a, {})
            row[b] = row.get(b, 0) + 1
    return {a: {b: n / sum(row.values()) for b, n in sorted(row.items())}
            for a, row in sorted(counts.items())}


def fit_climatology(states_by_unit: Mapping[str, Mapping], *,
                    fit_input_span_end: str, recorded_at: str,
                    effective_from: str, horizon_bars: int = 5,
                    decided_by: str = "",
                    decision_basis: str = "") -> ParameterSet:
    """The H-step state climatology, on rows at or before the span end.

    `states_by_unit` is {unit: {date: state}} — one unit for a single series.
    """
    seqs = []
    for unit in sorted(states_by_unit):
        series = states_by_unit[unit]
        seqs.append([series[d] for d in sorted(series)
                     if str(d) <= fit_input_span_end])
    n = sum(len(s) for s in seqs)
    if n < 250:
        raise ExitMonitorError(
            f"{n} labelled bars to {fit_input_span_end} against R-EST-5's "
            "floor of 250")
    return ParameterSet(
        family=CLIMATOLOGY_FAMILY,
        instance_id=f"{CLIMATOLOGY_FAMILY}@{fit_input_span_end}",
        model_version=CLIMATOLOGY_VERSION, recorded_at=recorded_at,
        fit_input_span_end=fit_input_span_end, effective_from=effective_from,
        effective_from_decided_by=decided_by,
        effective_from_decision_basis=decision_basis,
        window_depth_bars=n, rng_seed=0,
        parameters={"matrix": count_horizon_transitions(seqs, horizon_bars),
                    "horizon_bars": horizon_bars, "units": len(seqs)},
        stated_gaps=(
            "Unconditional on everything but the current state: it is the "
            "baseline, and a forecaster that cannot beat it has not used its "
            "covariates.",
            "A state absent from the fit window has no row; the baseline "
            "then forecasts persistence for it and says so in the note."))


class HorizonClimatology:
    """**The baseline a probabilistic forecast must beat** — implemented, the
    way `PersistenceOnly` is, so it is always scored beside a forecast.

    `PersistenceOnly` is the right bar for ACCURACY. For a DISTRIBUTION it is
    the weakest reference there is: a point-mass forecast scores a Brier of
    twice the share of horizons on which the state changes, so any forecast
    that moves mass off the current state at the historical rate beats it
    without knowing anything about the bar in front of it. Gneiting & Raftery
    (2007, JASA): *"The reference forecast is typically a climatological
    forecast."* Measured 2026-10-07, this object beats the point mass by
    16-36% Brier in each of three worlds while using no covariate at all —
    which is how addendum 82's "17.6% better than persistence" was earned by
    the climatology, not by the monitor.
    """

    def __init__(self, store: ParameterStore):
        self._store = store
        self._resolved: Optional[ParameterSet] = None

    @property
    def model_version(self) -> str:
        if self._resolved is None:
            return CLIMATOLOGY_VERSION
        return (f"{CLIMATOLOGY_VERSION}@{self._resolved.instance_id}"
                f"/known={self._resolved.recorded_at}")

    def forecast(self, *, state: str, computed_at: str) -> Forecast:
        self._resolved = self._store.resolve(effective_at=computed_at,
                                             family=CLIMATOLOGY_FAMILY)
        horizon = self._resolved.parameters["horizon_bars"]
        row = self._resolved.parameters["matrix"].get(state)
        if not row:
            return Forecast(distribution={state: 1.0}, from_state=state,
                            horizon_bars=horizon, basis="PERSISTENCE_ONLY",
                            note=(f"{state} absent from the climatology's fit "
                                  "window; persistence forecast instead"))
        return Forecast(distribution=dict(row), from_state=state,
                        horizon_bars=horizon, basis="CLIMATOLOGY",
                        note="state-conditional H-step climatology")


class AlignedForecaster:
    """**A CANDIDATE, wired to no consumer.** The exit monitor, asked the
    question this forecast needs answered.

    `RegimeForecaster` feeds the monitor's P(regime ENDS WITHIN H) into the
    slot for P(state DIFFERS AT H). Where labels flicker and return, the two
    are far apart, and the composition loses to `HorizonClimatology` in every
    world measured. Here the monitor is fitted on the target itself —
    `regime_exit.fit` over `regime_exit.aligned(observations)` — and the
    probability spreads over the climatology's off-diagonal, i.e. over where
    the state actually IS H bars later when it is not here.

    MEASURED (2026-10-07, `scripts/mc_f11_regime_modules.py`, seed 7), Brier
    skill against `HorizonClimatology`, untuned (no haircut):

        cross-asset calls       +3.3%   95% interval clear of zero
        9 ETFs                  +1.4%   clear of zero
        11 US stocks, untouched +4.8%   clear of zero — the pre-registered
                                        criterion, set before that run

    The design came AFTER the first two worlds' test slices were read, so
    only the third is a clean test of it; one design, counted as one trial.

    **NO HAIRCUT, AND THAT IS WHY IT IS NOT THE DEFAULT.** R-EST-16 rules that
    the exit monitor's probability is shrunk by 0.5 before it moves a
    forecast. This monitor answers a different question, and validation chose
    three different haircuts in three worlds (0.5, 0.4, 1.0). A haircut is a
    linear pool with climatology, which Ranjan & Gneiting (2010, JRSS-B) show
    is uncalibrated unless the raw forecast is over-confident — so a fixed
    shrink is not a safe default either. Adopting this composition would
    re-open a ratified ruling, which is not engineering's act.
    """

    model_version = ALIGNED_VERSION

    def __init__(self, climatology: HorizonClimatology):
        self._climatology = climatology

    def forecast(self, *, state: str, computed_at: str,
                 exit_assessment: Optional[ExitAssessment] = None) -> Forecast:
        """`exit_assessment` must come from a monitor fitted on ALIGNED
        labels. Absent, the climatology is returned and says so — never
        persistence, which this composition was built to stop reading as a
        baseline."""
        base = self._climatology.forecast(state=state, computed_at=computed_at)
        p = None if exit_assessment is None else exit_assessment.probability
        off = {s: q for s, q in base.distribution.items() if s != state}
        total = sum(off.values())
        if p is None or base.basis != "CLIMATOLOGY" or total <= 0:
            return Forecast(
                distribution=base.distribution, from_state=state,
                horizon_bars=base.horizon_bars, basis=base.basis,
                note=("no aligned exit probability, or no observed successor "
                      "at this horizon; the climatology stands"))
        p = max(0.0, min(1.0, p))
        dist = {state: 1.0 - p}
        for s, q in off.items():
            dist[s] = dist.get(s, 0.0) + p * q / total
        return Forecast(distribution=dist, from_state=state,
                        horizon_bars=base.horizon_bars, basis="ALIGNED_EXIT",
                        exit_probability=p,
                        note=("monitor fitted on P(state differs at H); mass "
                              "spread over the climatology's off-diagonal; "
                              "no R-EST-16 haircut — a candidate, not the "
                              "ruled forecaster"))


def score_probabilistic(forecasts: Mapping, actuals: Mapping, *,
                        references: Mapping[str, Mapping]) -> dict:
    """Brier and log score, with SKILL against each reference.

    **REFUSES WITHOUT A CLIMATOLOGY REFERENCE.** `references` maps a name to
    {ts: Forecast}; one name must be "climatology". A probabilistic skill
    reported against persistence alone is the exact reading that made a
    losing forecaster look 17.6% better than its baseline (addendum 82).

    Scored on the timestamps every input shares, so no reference is scored on
    an easier subset than the forecast. The scorers are the estate's own
    (`research.cell_prediction`), imported here rather than at module load so
    the runtime layer does not pull the research layer in to be imported.
    """
    from adaptive_apex.research.cell_prediction import brier, log_score

    if "climatology" not in references:
        raise ValueError(
            "no 'climatology' reference: a probabilistic skill against a "
            "point mass alone is not a skill. Pass HorizonClimatology's "
            "forecasts as references['climatology'].")
    shared = set(forecasts) & set(actuals)
    for ref in references.values():
        shared &= set(ref)
    shared = sorted(shared)
    if not shared:
        return {"n": 0}
    states = sorted({actuals[t] for t in shared}
                    | {s for t in shared for s in forecasts[t].distribution}
                    | {s for r in references.values() for t in shared
                       for s in r[t].distribution})

    def mean_scores(fc):
        b = sum(brier(fc[t].distribution, actuals[t], states)
                for t in shared) / len(shared)
        lg = sum(log_score(fc[t].distribution, actuals[t])
                 for t in shared) / len(shared)
        return b, lg

    b, lg = mean_scores(forecasts)
    out = {"n": len(shared), "brier": b, "log_score": lg, "skill": {}}
    for name, ref in sorted(references.items()):
        rb, rl = mean_scores(ref)
        out["skill"][name] = {
            "reference_brier": rb, "reference_log_score": rl,
            "brier_skill": (1 - b / rb) if rb > 0 else None}
    return out


# =========================================================================
# ADDED 2026-12-10 (F11 / CL-1370, CL-04; session A1; Hussain, 2026-12-10:
# "can we make sure by the end of it we have on module where those two
# components are folded in as thats what makes it the regime predictor").
# =========================================================================
#
# THE GAP, NAMED BEFORE THE BUILD (R3). Three components exist — the causal
# estimator (`regime_estimator.filtered_labels`, or the cross-asset
# `CrossAssetEstimator`), the decay monitor (`regime_exit.ExitMonitor`) and
# the forecasters above — and a caller had to compose them by hand. Only
# `scripts/cross_asset_loop.py` did, as a recorder, in its own
# `fragility_fields`. No consumer could ask ONE object for the regime, its
# fragility and what comes next, each with where it came from.
#
# WHAT THIS DOES THAT NO CHECK REQUIRES. It answers all three in one call and
# DEGRADES OPENLY: a missing component is named on the answer with its
# reason, never read as "no exit" or "no regime". It carries every
# component's model version, so a reader of a stored answer can tell which
# labeller, which monitor set and which forecaster produced it. It reports the
# monitor's RAW probability beside the R-EST-16-haircut one and says which
# acted, so the ruling's effect stays measurable.
#
# WHAT IT DELIBERATELY DOES NOT DO. It sizes nothing and states no fragility
# threshold: a sizing response keyed on fragility is the 2026-08-19 sizing
# ruling's unruled half (`ExitAssessment.is_fragile` refuses for that
# reason), and R-CL04-1 stands at option A (constant size). Wiring this to a
# sizing consumer waits on Hussain's ruling.
#
# DETERMINISM. No clock, no randomness: `computed_at` is threaded in.

PREDICTOR_VERSION = "PREDICTOR-1"

#: The three component slots, in the order a reader asks the questions.
COMPONENTS = ("detector", "monitor", "forecaster")


@dataclass(frozen=True)
class Detection:
    """What a detector says the regime is at the window's last bar."""

    state: Optional[str]
    margin: float = 0.0
    #: Consecutive bars the state has held before this one, where the
    #: detector can count it; None where it cannot (the caller then passes it).
    age: Optional[int] = None
    model_version: str = ""
    note: str = ""
    #: The §35 information set the state was declared under, where the
    #: detector says (`FilteredLabelDetector`: "FILTERED"). Added F11 /
    #: CL-1370 2026-12-10 so `scripts/regime_loop.py` records it from the
    #: predictor's answer rather than restating it. None where not said.
    information_set: Optional[str] = None


class FilteredLabelDetector:
    """The single-asset CAUSAL estimator, `regime_estimator.filtered_labels`.

    A window is `[{"ts", "close"}, ...]`, oldest first. The state is the
    filtered label of the window's last bar; the age is the run length of that
    label inside the window. Measured limits, carried so nobody has to
    re-find them (audit depth pass 2026-12-10, R02 item 3.8): median lag 11
    bars, 13.8% of entries still unflagged at 60 bars, 10 switches per 100 bars
    on a world with no regimes.
    """

    def __init__(self, **kwargs):
        self._kwargs = kwargs

    @property
    def model_version(self) -> str:
        from adaptive_apex.runtime import regime_estimator as RE
        return f"{RE.MODEL_VERSION}/{RE.LABELLER_VERSION}"

    def detect(self, window: Sequence[Mapping], *, computed_at: str) -> Detection:
        from adaptive_apex.runtime import regime_estimator as RE
        labels = RE.filtered_labels(window, **self._kwargs)
        bars = [str(ev.get("ts", "")) for ev in window
                if str(ev.get("ts", "")) <= computed_at]
        labelled = [b for b in bars if b in labels]
        if not labelled or labelled[-1] != (bars[-1] if bars else None):
            return Detection(state=None, model_version=self.model_version,
                             note=("the window's last bar carries no causal "
                                   "label (too little history, or an "
                                   "unreadable close)"))
        state = labels[labelled[-1]][0]
        age = 0
        for b in reversed(labelled[:-1]):
            if labels[b][0] != state:
                break
            age += 1
        return Detection(state=state, age=age, model_version=self.model_version,
                         note="filtered (causal) label of the last bar",
                         information_set=labels[labelled[-1]][1])


class CrossAssetDetector:
    """The cross-asset estimator (`cross_asset_regime.CrossAssetEstimator`).
    The state is the argmax of its distribution; the margin is top minus
    second, as `scripts/cross_asset_loop.py` records it. Age is not knowable
    from one window's distribution and is left to the caller."""

    def __init__(self, estimator):
        self._est = estimator

    def detect(self, window: Sequence[Mapping], *, computed_at: str) -> Detection:
        dist, note = self._est.estimate(window, computed_at=computed_at)
        ranked = sorted(dist.values())
        top = max(dist, key=dist.get)
        return Detection(state=top, margin=round(ranked[-1] - ranked[-2], 4)
                         if len(ranked) > 1 else 0.0,
                         model_version=self._est.model_version, note=note or "")


@dataclass(frozen=True)
class RegimePrediction:
    """The regime predictor's one answer: the state, its fragility and the
    forward distribution, each with its provenance, and what was missing."""

    computed_at: str
    state: Optional[str]
    #: P(the regime ends within the monitor's horizon) AS IT ACTED: the
    #: R-EST-16-haircut value where the monitor answered with a MODEL and
    #: the haircut is applied, else the raw answer. None where absent.
    fragility: Optional[float]
    #: The monitor's own answer, unshrunk. None where absent.
    fragility_raw: Optional[float]
    #: MODEL, BASE_RATE or ABSENT.
    fragility_basis: str
    forecast: Optional[Forecast]
    #: {component: model version} for every component that answered.
    provenance: Mapping[str, str]
    #: {component: why it did not answer}. Empty when all three answered.
    missing: Mapping[str, str]
    detection: Optional[Detection] = None
    assessment: Optional[ExitAssessment] = None
    version: str = PREDICTOR_VERSION

    @property
    def complete(self) -> bool:
        return not self.missing


class RegimePredictor:
    """**THE ONE CALL.** Folds the estimator, the decay monitor and a
    forecaster behind `predict`. Every component is optional; each absence is
    named on the answer.

    `forecaster` is any of this module's forecasters: `RegimeForecaster` (the
    ruled FORECAST-2 composition, fed the haircut monitor), `AlignedForecaster`
    (the candidate, fed `aligned_monitor`, an `ExitMonitor` fitted on
    `regime_exit.aligned` labels) or `HorizonClimatology` (the baseline). The
    choice of forecaster is the caller's; which one is RULED is R-EST-16's
    question and is not decided here.

    `haircut` is R-EST-16's 0.5, applied to the reported `fragility` toward
    the state's own fitted base rate. `haircut=1.0` reports the raw answer as
    the acting one; the raw answer is always carried beside it.
    """

    def __init__(self, *, detector=None, monitor=None, forecaster=None,
                 aligned_monitor=None, haircut: float = HAIRCUT):
        self.detector = detector
        self.monitor = monitor
        self.forecaster = forecaster
        self.aligned_monitor = aligned_monitor
        self.haircut = haircut

    def _base_rate(self, state: str) -> Optional[float]:
        # The set the monitor resolved for THIS call (`ExitMonitor.assess`
        # resolves it first), so the base rate is the one that answered.
        ps = getattr(self.monitor, "_resolved", None)
        entry = (ps.parameters.get("per_state", {}).get(state)
                 if ps is not None else None)
        return None if entry is None else entry.get("base_rate")

    def predict(self, *, computed_at: str, window: Optional[Sequence[Mapping]] = None,
                state: Optional[str] = None, features: Optional[Mapping] = None,
                row: Optional[Mapping] = None, prior: Optional[Mapping] = None,
                margin: Optional[float] = None, age: Optional[int] = None
                ) -> RegimePrediction:
        """The state, its fragility and the forward distribution at `computed_at`.

        The STATE comes from `state` where the caller already holds the
        detector's answer (a loop that recorded it), else from the detector
        over `window`. The monitor's covariates come from `features`, or are
        built by `regime_exit.features_from(row, age, margin, prior)`.
        """
        from adaptive_apex.runtime import regime_exit as RX
        provenance, missing = {}, {}
        det = None
        if state is None:
            if self.detector is None:
                missing["detector"] = "no detector and no state supplied"
            elif window is None:
                missing["detector"] = "a detector but no window to read"
            else:
                det = self.detector.detect(window, computed_at=computed_at)
                state = det.state
                if state is None:
                    missing["detector"] = det.note or "the detector returned no state"
                provenance["detector"] = det.model_version
        else:
            det = Detection(state=state, margin=margin or 0.0, age=age,
                            model_version="supplied by caller",
                            note="state supplied by the caller")
            provenance["detector"] = (getattr(self.detector, "model_version", "")
                                      or "supplied by caller")
        if margin is None:
            margin = det.margin if det is not None else 0.0
        if age is None and det is not None:
            age = det.age

        if state is None:
            for c in ("monitor", "forecaster"):
                missing.setdefault(c, "no state to condition on")
            return RegimePrediction(computed_at=computed_at, state=None,
                                    fragility=None, fragility_raw=None,
                                    fragility_basis="ABSENT", forecast=None,
                                    provenance=provenance, missing=missing,
                                    detection=det)

        if features is None and row is not None:
            if age is None:
                missing["monitor"] = ("no age (run length) for the monitor's "
                                      "covariates: the detector cannot count "
                                      "it and the caller passed none")
            else:
                features = RX.features_from(row, age=age, margin=margin,
                                            prior=prior)
        ex = None
        if self.monitor is None:
            missing.setdefault("monitor", "no decay monitor supplied")
        elif features is None:
            missing.setdefault("monitor", "no covariates for the decay monitor")
        else:
            ex = self.monitor.assess(state=state, features=features,
                                     computed_at=computed_at)
            provenance["monitor"] = self.monitor.model_version
            if ex.probability is None:
                missing["monitor"] = ex.reason or "the monitor has no answer"
        raw = None if ex is None else ex.probability
        basis = "ABSENT" if raw is None else ex.basis
        acting = raw
        if raw is not None and basis == "MODEL" and self.haircut != 1.0:
            base = self._base_rate(state)
            base = DEFAULT_BASE_RATE if base is None else base
            acting = max(0.0, min(1.0, base + self.haircut * (raw - base)))

        fc = None
        if self.forecaster is None:
            missing["forecaster"] = "no forecaster supplied"
        else:
            if isinstance(self.forecaster, AlignedForecaster):
                al = None
                if self.aligned_monitor is not None and features is not None:
                    al = self.aligned_monitor.assess(
                        state=state, features=features, computed_at=computed_at)
                    provenance["aligned_monitor"] = self.aligned_monitor.model_version
                fc = self.forecaster.forecast(state=state, computed_at=computed_at,
                                              exit_assessment=al)
            elif isinstance(self.forecaster, RegimeForecaster):
                fc = self.forecaster.forecast(
                    state=state, computed_at=computed_at, exit_assessment=ex,
                    base_rate=self._base_rate(state), haircut=self.haircut)
            else:
                fc = self.forecaster.forecast(state=state, computed_at=computed_at)
            provenance["forecaster"] = getattr(self.forecaster, "model_version", "")
        return RegimePrediction(computed_at=computed_at, state=state,
                                fragility=acting, fragility_raw=raw,
                                fragility_basis=basis, forecast=fc,
                                provenance=provenance, missing=missing,
                                detection=det, assessment=ex)
