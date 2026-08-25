"""PREDICTION: which regime at t+k, and why persistence is the bar to beat.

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

#: **R-EST-9 — THE CALIBRATION HAIRCUT. Ruled by Hussain, 2026-08-25.**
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

    #: **READ THIS, NOT `most_likely`, WHERE YOU CAN** (R-EST-9, 2026-08-25).
    #: The entire measured value of this forecaster lives in the distribution.
    #: On the held-out 40% of 23 instruments the distribution beats persistence
    #: by 17.6% on Brier score, while the argmax beats it by exactly 0.00% —
    #: the label does not move at all under the ratified haircut. A consumer
    #: that collapses this to `most_likely` receives none of the benefit and
    #: would be right to conclude the forecaster is worthless, because to that
    #: consumer it is.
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

        **THE HAIRCUT IS APPLIED HERE, NOT IN THE MONITOR** (R-EST-9, ruled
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
            note=(f"R-EST-9 haircut {haircut} applied: raw {raw:.4f} shrunk "
                  f"toward base {base:.4f} giving {p_exit:.4f}. The monitor "
                  "discriminates (AUC 0.814) but overstates loud alarms by up "
                  "to 42pp; the haircut corrects the level, not the ranking."
                  if haircut != 1.0 else
                  f"R-EST-9 haircut DISABLED (1.0); raw probability {raw:.4f} "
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
