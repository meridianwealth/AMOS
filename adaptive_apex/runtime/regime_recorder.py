"""R-WIRE-1 stage one — SVC-024 wired to RECORD, not to be consumed.

**NO DECISION READS ANYTHING THIS PRODUCES.** By construction no verdict can
move, which is why stage one needs no prediction: stage two — consumption —
comes after an enumeration of which scenarios would change verdict across
domains A, B, D, G, H and J, predicted and recorded beforehand, per the
addendum-43 pattern.

THE TWO THINGS THE SEAM NEEDED, AND WHAT THIS DOES ABOUT THEM
==============================================================

**1. THE WINDOW.** `assess()` takes a window; `process_market_event` takes one
event. Something must accumulate.

**IT ACCUMULATES HERE, not in the pipeline.** The pipeline holds per-symbol
state already (`data_integrity`, `capital_state`), so precedent allows either
— but the window is the ESTIMATOR'S input, not the pipeline's, and its depth
is a property of the fitted model (R-EST-5 fixes it to the model version and
makes changing it a refit). Putting it in the pipeline would split one fact
across two owners: the parameter set would say 1236 bars and the pipeline
would decide how many it actually kept.

**2. `detect()`'s PRIOR.** It takes the previous call as a parameter and
nothing holds it — the call store is append-only and WRITE-ONLY from the
estimator's side (R-PS-3), so it cannot be read back to supply one.

**THIS IS THE ONLY NEW STATE THIS WIRING INTRODUCES, AND IT IS STATED RATHER
THAN DISCOVERED:** one previous call per symbol, held here, replaced on every
successful assessment. Nothing else persists across invocations.

WHY A SEPARATE OBJECT AND NOT PIPELINE FIELDS
==============================================
The established collaborator pattern: an optional object on
`RuntimePipeline.__init__` defaulting `None`, guarded by
`if self.X is not None`. `capital_state`, `spread_monitor`,
`corporate_actions` and the ambiguity ledger all take this shape. A recorder
that lived as loose pipeline attributes would be the first regime consumer to
break it, and would make "is the regime wired?" unanswerable from the
constructor.

WHAT IS DELIBERATELY ABSENT
============================
**No refusal on research-only parameters.** R-EST-14 puts live-eligibility at
the DECISION BOUNDARY — not at parameter resolution, not at call construction.
**Stage one has no decision boundary**, so the refusal has nowhere to live
yet; it belongs in the kernel's permission step when stage two lands.

Consequence, recorded: `default_store()` still registers the univariate set
whose diagonals are 0.752/0.642. Derived eligibility marks it research-only
**with no edit to the set** — the marking is computed from
`StateCountDiagnostic.criteria`, so a set never has to be rewritten to change
status.
"""

from __future__ import annotations

from typing import Mapping, Optional

from adaptive_apex.runtime.regime_filter import FittedHMM, filtered_probabilities

#: How many recent feature vectors the recorder keeps per symbol.
#:
#: R1 — BASIS: **the fitted model's own warm-up plus its longest lookback**,
#: not a number chosen here. `regime_features` needs 60 bars before it can
#: emit a vector at all, and the filter's recursion is Markov — it needs only
#: the previous posterior, not the whole history. So the window exists to warm
#: the FEATURES, and 120 is twice that warm-up: enough that a restart
#: re-converges on a full-length feature history, small enough that the
#: per-bar cost is bounded.
WINDOW_BARS = 120


def live_eligible(parameter_set) -> bool:
    """R-EST-14: eligibility is DERIVED from the diagnostic, never stored.

    A stored flag is a second copy of a fact the criteria already carry, and
    the two would drift — R-002's shape at the governance layer. Deriving it
    means a set never has to be REWRITTEN to change status, which matters
    because parameter sets are superseded, not edited.
    """
    diagnostic = getattr(parameter_set, "state_count_diagnostic", None)
    if diagnostic is None:
        return False
    return bool(diagnostic.all_criteria_passed)


class RegimeRecorder:
    """Accumulates a window, produces a call, and holds the previous one.

    **Write-only in effect**: it returns its call to the pipeline for the
    RESULT, and nothing in the decision path reads it back.
    """

    def __init__(self, model: FittedHMM, *, state_names,
                 window_bars: int = WINDOW_BARS,
                 parameter_set=None):
        self.model = model
        self.state_names = tuple(state_names)
        if len(self.state_names) != model.n_states:
            raise ValueError(
                f"{len(self.state_names)} names for {model.n_states} states — "
                "a call cannot be labelled from a mismatched vocabulary")
        self.window_bars = int(window_bars)
        self.parameter_set = parameter_set

        #: symbol -> recent feature vectors. THE WINDOW.
        self._windows: dict = {}
        #: symbol -> the previous call's distribution. **THE ONLY NEW STATE.**
        self._previous: dict = {}

    @property
    def live_eligible(self) -> bool:
        """Derived, not stored. False when no parameter set is attached."""
        return live_eligible(self.parameter_set) if self.parameter_set else False

    def observe(self, symbol: str, features) -> Optional[dict]:
        """Append one feature vector and return the resulting call, or None.

        `None` means the window is not yet deep enough to filter — which is a
        state, not an error, and the pipeline records nothing rather than
        recording a call it did not make.
        """
        if features is None:
            return None
        window = self._windows.setdefault(symbol, [])
        window.append(tuple(float(v) for v in features))
        if len(window) > self.window_bars:
            del window[:-self.window_bars]
        if len(window) < 2:
            return None

        rows = filtered_probabilities(self.model, window)
        distribution = {self.state_names[i]: p for i, p in enumerate(rows[-1])}

        previous = self._previous.get(symbol)
        self._previous[symbol] = distribution

        dominant = max(distribution, key=distribution.get)
        return {
            "regime_distribution": distribution,
            "regime_declared": dominant,
            "regime_confidence": distribution[dominant],
            "regime_previous": previous,
            "regime_window_bars": len(window),
            "regime_live_eligible": self.live_eligible,
            # §21.34's mark, carried onto the record rather than left on
            # `RegimeCall` alone. **A STATED FACT, NOT A DEFAULT**: the
            # distribution above comes from `filtered_probabilities`, whose
            # own docstring is the warrant — *"P(S_t = i | x_1..x_t) …
            # Observation t+1 appears nowhere in α_t"*, proven by
            # perturbation in `test_the_filter_never_looks_forward`. This
            # recorder cannot emit a smoothed call, so the literal is
            # accurate here and is not a placeholder for one.
            #
            # Nothing reads it yet. It exists so that the stage-two consumer
            # has a mark to check at the decision boundary (R-EST-14) rather
            # than discovering there is none.
            "information_set": "FILTERED",
        }

    def previous(self, symbol: str) -> Optional[Mapping]:
        """The prior call `detect()` needs. Held here because nothing else
        can: the call store is append-only and write-only from the estimator's
        side, so it cannot be read back to supply one."""
        return self._previous.get(symbol)


def fitted_recorder(window_bars: int = WINDOW_BARS) -> RegimeRecorder:
    """A recorder over the deployed multivariate fit and its §21 names."""
    from adaptive_apex.scenarios.family_regime_builders import (
        FITTED_STATE_VOCABULARY)
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS

    p = BTC_DAILY_MV_PARAMETERS.parameters
    model = FittedHMM(
        startprob=tuple(p["startprob"]),
        transmat=tuple(tuple(row) for row in p["transmat"]),
        means=tuple(tuple(m) for m in p["means"]),
        covars=tuple(tuple(tuple(v) for v in c) for c in p["covars"]))
    return RegimeRecorder(model, state_names=FITTED_STATE_VOCABULARY,
                          window_bars=window_bars,
                          parameter_set=BTC_DAILY_MV_PARAMETERS)


class FittedEstimator:
    """The seam's estimator, backed by the fitted model (R-WIRE-1).

    **THIS IS WHAT POINTS `RegimeAssess` AT THE FIT.** `PlaceholderEstimator`
    emits `INSUFFICIENT_HISTORY` by construction on every call, so any
    scenario scoring it scores the placeholder — which is why RG2-2 was
    blocked. This emits it only when the window genuinely is too thin.

    Signature matches `PlaceholderEstimator.estimate` exactly:
    `(window, *, computed_at) -> (distribution, uncertainty_reason)`.
    """

    def __init__(self, model: FittedHMM, *, state_names,
                 min_bars: int = 2, model_version: str = "HMM-GAUSSIAN-FULL-3STATE-1"):
        self.model = model
        self.state_names = tuple(state_names)
        #: Below this the filter has nothing to propagate. R1 — BASIS: the
        #: forward recursion needs a prior step to transition FROM, so two is
        #: the arithmetic minimum, not a chosen figure. The FEATURE warm-up
        #: (60 bars) is enforced upstream in `build_features`, which refuses
        #: rather than emitting a vector it cannot compute.
        self.min_bars = int(min_bars)
        self.model_version = model_version

    def estimate(self, window, *, computed_at: str):
        """A distribution, or a declared reason for not having one.

        **THE WINDOW IS MARKET EVENTS, NOT FEATURE VECTORS.** R-EST-1 fixed
        that contract and `_verify_observation_side_filtered` depends on it —
        it reads each element's `ts` to refuse a bar that postdates the moment
        the call describes. So features are read OFF the events under
        `regime_features`, computed upstream where the 60-bar warm-up lives.

        An event without them is skipped rather than defaulted: a zero-filled
        feature vector is an observation nobody made.
        """
        features = [tuple(float(v) for v in e["regime_features"])
                    for e in window
                    if isinstance(e, Mapping) and e.get("regime_features")]

        if len(features) < self.min_bars:
            flat = 1.0 / len(self.state_names)
            return ({name: flat for name in self.state_names},
                    "INSUFFICIENT_HISTORY")

        rows = filtered_probabilities(self.model, features)
        latest = rows[-1]

        # §21 caps a call at three states. Take the top three and renormalise
        # rather than truncating — a distribution that no longer sums to one
        # would be refused at construction, correctly.
        ranked = sorted(enumerate(latest), key=lambda kv: -kv[1])[:3]
        total = sum(p for _, p in ranked)
        return ({self.state_names[i]: p / total for i, p in ranked}, None)


def fitted_assessor(min_bars: int = 2):
    """A `RegimeAssess` pointed at the fitted model instead of the placeholder."""
    from adaptive_apex.runtime.regime_assess import RegimeAssess
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS
    from adaptive_apex.scenarios.family_regime_builders import (
        FITTED_STATE_VOCABULARY)

    p = BTC_DAILY_MV_PARAMETERS.parameters
    model = FittedHMM(
        startprob=tuple(p["startprob"]),
        transmat=tuple(tuple(row) for row in p["transmat"]),
        means=tuple(tuple(m) for m in p["means"]),
        covars=tuple(tuple(tuple(v) for v in c) for c in p["covars"]))
    return RegimeAssess(estimator=FittedEstimator(
        model, state_names=FITTED_STATE_VOCABULARY, min_bars=min_bars))
