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
MODEL_VERSION = "FORECAST-1"


@dataclass(frozen=True)
class Forecast:
    """A distribution over states at `horizon_bars` ahead."""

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
                 exit_assessment: Optional[ExitAssessment] = None) -> Forecast:
        """The state distribution `horizon_bars` ahead.

        **`exit_assessment=None` DEGRADES TO PERSISTENCE AND SAYS SO.** It is
        not treated as "no chance of exit", which would be a confident claim
        made out of an absence.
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

        p_exit = max(0.0, min(1.0, exit_assessment.probability))
        dist = {state: 1.0 - p_exit}
        for successor, share in successors.items():
            dist[successor] = dist.get(successor, 0.0) + p_exit * share
        total = sum(dist.values())
        return Forecast(
            distribution={k: v / total for k, v in dist.items()},
            from_state=state, horizon_bars=horizon, basis="EXIT_WEIGHTED",
            exit_probability=p_exit)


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
