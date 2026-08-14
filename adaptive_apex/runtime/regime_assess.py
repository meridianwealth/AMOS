"""SVC-024 RegimeAssess — computes and emits the §35 regime object.

BUILT FRESH FROM THE SPEC, NOT FROM `TrendRegimeModel`
------------------------------------------------------
Ruled 2026-08-13. `alpha/trend_breakout_v1.TrendRegimeModel` is a
strategy-local filter; **it is not SVC-024 and not its ancestor.** Its shape
(a boolean plus a scalar), its vocabulary (free-text reasons, none of which is
a member of §21's closed set) and its evidence base (it lives inside
`trend_breakout_v1`, ruled INVALID under R-BV-1) are each independently
disqualifying. Wrapping it would promote a disqualified shape into the
service; this is built from §21 and §35 instead.

WHAT THIS SERVICE OWNS, AND WHAT IT DOES NOT
---------------------------------------------
§32's row gives RegimeAssess three duties — drift, regime state, model
authority. **Only REGIME STATE is built here.** Drift and model authority are
not discharged by this module and are not silently folded into it.

THE ESTIMATOR IS A PLACEHOLDER, AND SAYS SO
--------------------------------------------
The estimation model is UNRULED. `PlaceholderEstimator` below is a
deterministic mapping from fields the market event already carries. It is not
a fitted model, there is no HMM, and nothing here is calibrated against
anything. Where it lacks a basis to distinguish states it emits
INSUFFICIENT_HISTORY and a flat distribution — **that is the honest answer,
not a defect**: §21's closed set exists precisely so that "I do not know" can
be stated in a form that routes to a response.

Replacing this estimator changes no invariant below. That is the point of
separating them: the invariants are ruled, the estimator is not.

DETERMINISM
-----------
`computed_at` is threaded as a parameter and never read from a clock. A
service that timestamps itself cannot be replayed, and a regime call that
cannot be replayed cannot be checked against the decision it informed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

from adaptive_apex.contracts.regime import (
    MAX_SUPPORT_STATES,
    MIXED_OR_UNCERTAIN,
    require_support_state,
    require_uncertainty_reason,
)


class RegimeCallInvalid(ValueError):
    """A call was offered that §21 or §35 does not permit."""


#: Tolerance on the sum-to-one check. Chosen a priori: float addition of three
#: terms cannot drift further than this, and a looser bound would admit a
#: distribution that is genuinely unnormalised.
_SUM_TOLERANCE = 1e-9


@dataclass(frozen=True)
class RegimeCall:
    """The §35 regime object. Every invariant below is enforced at construction.

    Constructed rather than assembled: a call that could be built invalid and
    corrected afterwards would have an invalid state that something could read.
    """

    distribution: Mapping[str, float]
    computed_at: str
    effective_at: str
    #: FILTERED or SMOOTHED. A FIELD OF THE OBJECT, not of its consumer —
    #: §35's spec, and the point of the unmarked-bar precedent it cites.
    information_set: str = "FILTERED"
    uncertainty_reason: Optional[str] = None
    #: Envelope, on §29's CostSchedule model per §35 line 77.
    model_version: str = "PLACEHOLDER-1"
    provenance: str = ""
    supersedes: Optional[str] = None

    def __post_init__(self) -> None:
        d = dict(self.distribution)
        if not d:
            raise RegimeCallInvalid("a regime call with no states is not a call")
        if len(d) > MAX_SUPPORT_STATES:
            raise RegimeCallInvalid(
                f"{len(d)} states; §21 permits at most {MAX_SUPPORT_STATES}. "
                "Admitting a fourth is a §51 amendment with evidence of "
                "persistence, not a wider dict here.")
        for state, p in d.items():
            require_support_state(state)
            if p < 0.0 or p > 1.0:
                raise RegimeCallInvalid(
                    f"{state}={p} is not a probability")
        total = math.fsum(d.values())
        if abs(total - 1.0) > _SUM_TOLERANCE:
            raise RegimeCallInvalid(
                f"distribution sums to {total!r}, not 1.0. An unnormalised "
                "distribution is not a distribution, and every derived value "
                "below would be computed against a denominator nobody stated.")
        if self.information_set not in ("FILTERED", "SMOOTHED"):
            raise RegimeCallInvalid(
                f"information_set {self.information_set!r} is neither FILTERED "
                "nor SMOOTHED; §21 admits no third condition")

        # BOUNDARY CONSISTENCY, enforced rather than asserted. §21 ties the
        # flag and the score to one quantity: conviction is zero exactly where
        # no state dominates. A reason recorded against a dominant distribution
        # is a defect rather than extra information, and a dominant
        # distribution with no reason where one is required is the same defect
        # inverted.
        if self.uncertainty_reason is not None:
            require_uncertainty_reason(self.uncertainty_reason)
            if not self.is_uncertain:
                raise RegimeCallInvalid(
                    f"uncertainty_reason {self.uncertainty_reason!r} recorded "
                    f"against a distribution whose conviction is "
                    f"{self.conviction:.6f}: a state dominates, so there is no "
                    "uncertainty to give a reason for.")
        elif self.is_uncertain:
            raise RegimeCallInvalid(
                "no state dominates, so this call is MIXED_OR_UNCERTAIN and "
                "§21 requires the reason stated from the closed set: an "
                "uncertainty declared without a reason cannot be acted on and "
                "cannot be improved.")

    # ------------------------------------------------------ derived values

    @property
    def concentration(self) -> float:
        """`1 - H(p)/ln(k)`; 1.0 for a single state, by construction."""
        p = [x for x in self.distribution.values() if x > 0.0]
        k = len(self.distribution)
        if k <= 1:
            return 1.0
        h = -math.fsum(x * math.log(x) for x in p)
        return max(0.0, min(1.0, 1.0 - h / math.log(k)))

    @property
    def margin(self) -> float:
        """`p(1) - p(2)`; the dominance measure §21's uncertainty test uses."""
        ordered = sorted(self.distribution.values(), reverse=True)
        if len(ordered) == 1:
            return 1.0
        return max(0.0, ordered[0] - ordered[1])

    @property
    def conviction(self) -> float:
        """The RATIFIED composite: `sqrt(concentration x margin)`.

        DERIVED AND NEVER SETTABLE — a property, not a field, so there is no
        way to write one that disagrees with the distribution it summarises.
        No input external to the call enters it.
        """
        return math.sqrt(self.concentration * self.margin)

    @property
    def is_uncertain(self) -> bool:
        """True where no state dominates. Conviction zero is exactly this."""
        return self.conviction <= 0.0

    @property
    def declared_regime(self) -> str:
        """OBJ-RUN's scalar, as a projection. Never written directly."""
        if self.is_uncertain:
            return MIXED_OR_UNCERTAIN
        return max(self.distribution.items(), key=lambda kv: kv[1])[0]

    @property
    def regime_confidence(self) -> float:
        """OBJ-RUN's scalar. IS the conviction score; no independent value."""
        return self.conviction

    def projection(self) -> dict:
        """OBJ-RUN's three regime scalars, derived and non-settable."""
        return {
            "regime_declared": self.declared_regime,
            "regime_confidence": self.regime_confidence,
            "regime_uncertainty_reason": self.uncertainty_reason,
        }


class PlaceholderEstimator:
    """A deterministic mapping from event fields to a distribution.

    **PLACEHOLDER.** Not fitted, not calibrated, not an HMM. It exists so
    SVC-024 can emit a well-formed call while the estimation model is unruled,
    and it is named PLACEHOLDER in the code, the report and the ledger so that
    nobody mistakes its output for a measurement.

    Where it cannot distinguish states it says so, via INSUFFICIENT_HISTORY.
    """

    model_version = "PLACEHOLDER-1"

    def estimate(self, window: Sequence[Mapping], *,
                 computed_at: str) -> tuple[dict, Optional[str]]:
        """A WINDOW of market events, and the moment of the call.

        **The signature is the ruled seam, not this estimator's requirement.**
        R-EST-1: a fitted approach — Hamilton's regime-switching filter,
        Rabiner's forward algorithm — needs prefix access that a single-event
        seam cannot provide, and the seam is cheapest to widen while SVC-024
        has no callers. R-EST-2: a stateful estimator cannot stamp, order or
        replay its own transitions without knowing the moment of the call it
        updates on.

        **This placeholder ignores both.** It is stateless and reads only the
        latest event, which R-EST-1 anticipates: an estimator may ignore depth
        it does not use. Widening the seam is not licence to improve it — the
        model class is unruled.
        """
        latest = window[-1] if window else {}
        trend = latest.get("trend_up_d")
        strength = latest.get("trend_strength_d")
        if trend is None or strength is None:
            # No basis to distinguish. A flat two-state distribution and the
            # reason that says why — not a confident guess.
            return ({"RISK_ON_TREND": 0.5, "RISK_OFF_TREND": 0.5},
                    "INSUFFICIENT_HISTORY")
        s = max(0.0, min(1.0, float(strength)))
        lead = 0.5 + 0.5 * s
        dominant = "RISK_ON_TREND" if trend else "RISK_OFF_TREND"
        other = "RISK_OFF_TREND" if trend else "RISK_ON_TREND"
        dist = {dominant: lead, other: 1.0 - lead}
        reason = "CONFLICTING_INDICATORS" if lead <= 0.5 else None
        return dist, reason


class RegimeAssess:
    """SVC-024. Computes and emits the §35 regime object."""

    def __init__(self, estimator: Optional[PlaceholderEstimator] = None):
        self.estimator = estimator or PlaceholderEstimator()

    @staticmethod
    def _verify_observation_side_filtered(window: Sequence[Mapping],
                                          effective_at: str) -> None:
        """VERIFY the observation-side half of the FILTERED mark.

        **THE MARK IS HALF VERIFIED AND HALF ASSERTED. Do not read this method,
        or any comment near it, as making FILTERED checked.**

        A call is FILTERED when it used only information available at the
        moment it describes. Two things carry information into a call:

          1. THE OBSERVATIONS it was computed from — verified here. With a
             window of timestamped events and a known call moment, an element
             postdating `effective_at` is a lookahead this can see, and it is
             refused at construction like the fourteen existing invariants.
          2. THE PARAMETERS the estimator carries — **STILL ASSERTED, NOT
             VERIFIED.** A model fitted on data from after `effective_at`
             produces a call stamped FILTERED where the mark is false, and
             nothing here can tell. `RegimeCall.model_version` is a bare
             string: it identifies a model but carries no knowledge time, so
             there is nothing to compare against.

        Closing (2) needs four things it does not have — the parameter set's
        identity, its knowledge time, a resolution rule binding it to the
        call's `effective_at`, and a refusal on violation. §29's cost registry
        is the shape: `CostSchedule.covers(as_of, known_by)` with
        `CostRegistry.resolve` raising on absence and on ambiguity.

        **UPDATE 2026-08-14 (addendum 62): ALL FOUR NOW EXIST AS A MECHANISM,
        AND THE GAP IS STILL OPEN.** `runtime/parameter_store.py` (R-PS-1/2)
        supplies the identity (`ParameterSet.full_id`), the knowledge time
        (`recorded_at`), the resolution rule (`covers`, binding BOTH
        `recorded_at <= effective_at` and `fit_input_span_end <=
        effective_at`), and the refusal (`ParameterSetAbsent`,
        `ParameterSetAmbiguous`). **What is missing is the WIRING**: this
        service resolves no parameter set and `RegimeCall` carries no
        parameter identity, so nothing here can still tell whether the
        parameters postdate the call. The distinction matters — "the mechanism
        does not exist" and "the mechanism exists and is not connected" call
        for different next steps, and only the second is now true.

        An element with no readable `ts` is SKIPPED rather than refused: it
        cannot be shown to postdate anything, and refusing it would make this
        check reject windows it has no evidence against. That is a stated
        limit of the observation-side half, not a gap in it.
        """
        for i, event in enumerate(window):
            ts = event.get("ts")
            if ts is None:
                continue
            if str(ts) > str(effective_at):
                raise RegimeCallInvalid(
                    f"window element {i} is timestamped {ts!r}, after the "
                    f"moment this call describes ({effective_at!r}). A "
                    "FILTERED call may use only information available at the "
                    "moment it describes; this one was handed the future. "
                    "Pass a SMOOTHED-marked call, or trim the window.")

    def assess(self, window: Sequence[Mapping], *, computed_at: str,
               effective_at: Optional[str] = None) -> RegimeCall:
        """Emit a FILTERED call for `effective_at`, computed at `computed_at`.

        `computed_at` is required and has no default: a caller that has not
        decided what moment this call was made at has not decided whether it is
        replayable.

        FILTERED is set here and is not a parameter. SMOOTHED exists in the
        type because §35 requires the distinction to be expressible, and
        **nothing in this build produces one**.

        **The mark is HALF VERIFIED, HALF ASSERTED.** The observation side is
        now checked — `_verify_observation_side_filtered` refuses a window
        element postdating `effective_at`. The PARAMETER side is still
        asserted: a model fitted on later data would produce a call stamped
        FILTERED where the mark is false, and `model_version` carries no
        knowledge time to check against. See that method for what closing it
        would need.
        """
        effective = effective_at or computed_at
        self._verify_observation_side_filtered(window, effective)
        dist, reason = self.estimator.estimate(window, computed_at=computed_at)
        return RegimeCall(
            distribution=dist,
            computed_at=computed_at,
            effective_at=effective,
            information_set="FILTERED",
            uncertainty_reason=reason,
            model_version=self.estimator.model_version,
            provenance=f"SVC-024/{type(self.estimator).__name__}",
        )
