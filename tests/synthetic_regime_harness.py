"""The synthetic ground-truth harness. **TEST-SIDE ONLY — never importable
from production.**

Not a `test_` module: pytest does not collect it. It is a library the tests in
`test_synthetic_regime_harness.py` drive.

WHAT THIS ESTABLISHES, IN THE RATIFIED VOCABULARY
==================================================
**IMPLEMENTATION VERIFICATION, NOT VALIDATION.** The register ceremony's scale
has two items — conceptual soundness and the rest — and this is a rung it does
not name: it asks whether the machinery does what it says on data whose answer
is known, not whether the model is adequate to markets.

Passing licenses: the forward filter recovers a planted chain; label handling
is sound; seed discipline holds; the parameter round-trip through `FittedHMM`
is lossless; and the seam's contract is honoured.

**It licenses NOTHING about real markets.** The ratified sentence applies and
is carried here verbatim because this is where a reader meets the harness:

    5a SATISFIES CONCEPTUAL SOUNDNESS ONLY; A SET STOPPING THERE MUST NOT BE
    REPRESENTED AS VALIDATING THE DETECTOR.

WHY THE GENERATOR IS HAND-ROLLED AND NOT `hmmlearn.sample()`
=============================================================
Practically, hmmlearn does not install on the 3.14 production environment.

**Substantively — and this is the real reason — a same-library generator asks
only whether this wiring can recover a Gaussian-HMM process that this wiring
generated.** That tests filtering correctness, label handling, seed discipline
and the parameter round-trip. It tests nothing about model adequacy, because
the generator and the estimator share every assumption.

**And it can plant what hmmlearn's sampler cannot.** HMM sojourn times are
GEOMETRIC by construction; a hand-rolled generator can plant NON-GEOMETRIC
durations. Whether the detector recovers regimes whose durations it does not
assume is a strictly more informative question than whether it recovers ones
it does — so `plant_regimes(duration="fixed")` is the sharper test and
`"geometric"` is the control.

THE THREE BREACHES THIS FILE MUST NOT PERMIT
=============================================
1. **The generator becoming importable from production.** Guarded by living
   in `tests/` — nothing under `adaptive_apex/` may import it, and
   `test_the_generator_is_not_importable_from_production` asserts it.
2. **Planted parameter sets landing in the production parameter store.** No
   equivalent guard existed. `SYNTHETIC_FAMILY` marks every planted set, and
   a test asserts the production store contains none.
3. **Synthetic calls landing in the production call store.** Same shape;
   `SYNTHETIC_CALL_PREFIX` marks them and a test asserts the same.

`decline_staleness.WATCHED` covers shape 1 by construction (it watches
`runtime` and `execution`, and this file is in neither). Shapes 2 and 3 are
guarded by the marker convention proposed here.

WHAT THE HARNESS DOES NOT TOUCH, AND WHY
=========================================
**The call store and the parameter store are BYPASSED, deliberately.**

* Grading against STORED calls is for REAL calls. This harness generates the
  data and the calls in one run, so there are no historical stored calls to
  compare against — writing then reading its own calls would test the store,
  which has its own tests.
* The parameter store's two conjuncts assume real timestamps that arrived in
  a real order. **On planted data you control both sides, so the check passes
  by construction and demonstrates nothing** — and a vacuous pass recorded
  beside real ones is indistinguishable from a meaningful one later.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Sequence

from adaptive_apex.runtime.regime_filter import FittedHMM, filtered_probabilities

#: Every planted parameter set carries this family. **The guard for breach 2.**
SYNTHETIC_FAMILY = "SYNTHETIC_HARNESS_DO_NOT_DEPLOY"

#: Every synthetic call id carries this prefix. **The guard for breach 3.**
SYNTHETIC_CALL_PREFIX = "synthetic-harness-"

#: Minimum separation a planted parameter set must show, as a ratio of the
#: largest to the smallest state standard deviation on the leading feature.
#:
#: R1 — BASIS: **chosen a priori, and it is a GENERATOR CONSTRAINT rather than
#: a scoring choice.** Label matching is the reason. Naive
#: parameter-ordering makes a working detector look broken when two states
#: have near-identical variance; best-matching assignment flatters, because it
#: optimises over permutations and so hands a detector that assigns states
#: arbitrarily its best available permutation. **Well-separated plants make
#: the matching non-load-bearing**, and the separation is REPORTED so a reader
#: can verify that rather than take it on trust.
#:
#: 3.0 is well above the 1.5 R-EST-11 ratifies for a REAL fit, and
#: deliberately: a real fit must merely be usable, a planted one must be
#: unambiguous.
MIN_PLANT_SEPARATION = 3.0

#: Mean separation between adjacent states, in units of the calm state's
#: standard deviation. **A SECOND DIAL, AND THE FIRST RUN PROVED IT NEEDED.**
#:
#: R1 — BASIS: found by measurement, not anticipated. At the initial plant the
#: states sat ~8.3 sigma apart and the filter scored Brier **0.00000** with
#: every call in the top conviction bucket. **A harness that always scores
#: perfectly cannot detect a broken filter**, so a perfect score is a finding
#: about the harness rather than a result about the detector.
#:
#: `MIN_PLANT_SEPARATION` is a LOWER bound on the sd-ratio, for label
#: matching. This is a separate quantity — mean overlap — and it needs an
#: UPPER bound for informativeness. 1.5 sigma is chosen a priori as the point
#: where adjacent states overlap substantially (~45% of a normal's mass lies
#: within 1.5 sigma of a neighbouring mean) so the filter must actually use
#: the transition structure rather than reading each observation off alone.
HARD_SEPARATION_SIGMA = 1.5

#: The easy operating point, kept as the VERIFICATION case: at this
#: separation a correct filter must score near-perfectly, so a poor score is
#: unambiguous evidence of a defect rather than of a hard problem.
EASY_SEPARATION_SIGMA = 8.0


@dataclass(frozen=True)
class PlantedRun:
    """A generated series and the truth behind it."""

    observations: tuple
    true_states: tuple
    model: FittedHMM
    duration_law: str
    seed: int
    separation_sigma: float = EASY_SEPARATION_SIGMA

    @property
    def n_states(self) -> int:
        return self.model.n_states

    def separation(self) -> float:
        """Largest/smallest leading-feature standard deviation."""
        sds = [math.sqrt(self.model.covars[i][0][0])
               for i in range(self.n_states)]
        return max(sds) / min(sds)

    def state_occupancy(self) -> list:
        return [sum(1 for s in self.true_states if s == i) / len(self.true_states)
                for i in range(self.n_states)]


def plant_regimes(n: int = 1200, *, seed: int = 20260814,
                  duration: str = "fixed",
                  mean_duration: int = 25,
                  separation_sigma: float = EASY_SEPARATION_SIGMA) -> PlantedRun:
    """Generate a two-feature series with a KNOWN state at every step.

    `duration="fixed"` plants runs of exactly `mean_duration` — a law the HMM
    **cannot represent**, since its sojourn times are geometric. That is the
    point: it asks whether the detector recovers regimes whose durations it
    does not assume.

    `duration="geometric"` is the control, matching the model's own
    assumption.

    The emission means and covariances are chosen to clear
    `MIN_PLANT_SEPARATION` so that label matching cannot decide the result.
    """
    if duration not in ("fixed", "geometric"):
        raise ValueError(
            f"duration law {duration!r} is neither 'fixed' nor 'geometric'; "
            "an unnamed law would make the finding unattributable")

    rng = random.Random(seed)

    # Three states on two features (level, spread). The SD ratio is fixed at
    # 4.0 — above MIN_PLANT_SEPARATION, so label matching is not
    # load-bearing — while `separation_sigma` moves the MEANS apart, which is
    # what makes the task easy or hard.
    base_sd = 0.30
    gap = separation_sigma * base_sd
    means = ((0.0, 0.0), (0.0, gap), (gap, 0.0))
    sds = ((base_sd, base_sd), (4.0 * base_sd, base_sd), (base_sd, base_sd))

    states, observations = [], []
    current = 0
    remaining = 0
    for _ in range(n):
        if remaining <= 0:
            if states:                      # never leave to the same state
                choices = [s for s in range(3) if s != current]
                current = rng.choice(choices)
            remaining = (mean_duration if duration == "fixed"
                         else max(1, int(rng.expovariate(1.0 / mean_duration))))
        remaining -= 1
        states.append(current)
        observations.append(tuple(
            rng.gauss(means[current][j], sds[current][j]) for j in range(2)))

    # The TRUE transition matrix implied by the planted runs, so the filter is
    # given the generator's own parameters rather than fitted approximations —
    # this is implementation verification, not a fitting test.
    counts = [[0] * 3 for _ in range(3)]
    for a, b in zip(states, states[1:]):
        counts[a][b] += 1
    transmat = []
    for row in counts:
        total = sum(row)
        transmat.append(tuple(v / total for v in row) if total
                        else tuple(1 / 3 for _ in range(3)))

    startprob = [0.0, 0.0, 0.0]
    startprob[states[0]] = 1.0

    model = FittedHMM(
        startprob=tuple(startprob),
        transmat=tuple(transmat),
        means=means,
        covars=tuple(((sds[i][0] ** 2, 0.0), (0.0, sds[i][1] ** 2))
                     for i in range(3)))

    return PlantedRun(observations=tuple(observations),
                      true_states=tuple(states), model=model,
                      duration_law=duration, seed=seed,
                      separation_sigma=separation_sigma)


def break_model(model: FittedHMM, *, how: str = "means") -> FittedHMM:
    """A deliberately wrong model, for the harness's own negative control.

    **WITHOUT THIS THE HARNESS IS UNFALSIFIED.** A grade of 0.00000 means
    nothing unless a broken filter scores worse, and the first run of this
    harness scored perfectly at every operating point — which is exactly the
    state in which a silent defect is invisible.
    """
    if how == "means":                       # states 0 and 2 swapped
        m = list(model.means)
        m[0], m[2] = m[2], m[0]
        return FittedHMM(startprob=model.startprob, transmat=model.transmat,
                         means=tuple(m), covars=model.covars)
    if how == "transmat":                    # memoryless: structure discarded
        k = model.n_states
        return FittedHMM(startprob=model.startprob,
                         transmat=tuple(tuple(1 / k for _ in range(k))
                                        for _ in range(k)),
                         means=model.means, covars=model.covars)
    raise ValueError(f"unknown break {how!r}")


# ═══════════════════════════ grading: PROPER SCORING RULES


def brier_score(distributions: Sequence[Sequence[float]],
                truth: Sequence[int]) -> float:
    """Multiclass Brier score. Lower is better; **bounded in [0, 2]**.

    R1 — WHY BRIER AND NOT ARGMAX ACCURACY: argmax scores a 0.34/0.33/0.33
    call identically to a 0.99/0.005/0.005 one, which is precisely the
    dressing-up-noise case this harness exists to detect. A proper rule
    rewards honest probabilities and cannot be gamed by confident guessing.

    R1 — WHY BRIER AS THE HEADLINE AND LOG-LOSS BESIDE IT: both are proper.
    Brier is BOUNDED, so a single catastrophic call cannot dominate the
    average, and a bounded score can be compared across runs of different
    length without a reader asking how many near-zero probabilities it
    contains. Log-loss is reported too because it punishes confident errors
    far more sharply, and the two disagreeing is itself informative.
    """
    total = 0.0
    for row, actual in zip(distributions, truth):
        for i, p in enumerate(row):
            total += (p - (1.0 if i == actual else 0.0)) ** 2
    return total / len(truth)


def log_loss(distributions: Sequence[Sequence[float]],
             truth: Sequence[int], *, floor: float = 1e-15) -> float:
    """Mean negative log probability of the true state. Lower is better.

    `floor` prevents an infinite score from a single zero probability. R1 —
    BASIS: 1e-15 is chosen a priori just above double-precision resolution, so
    it changes no honest score and only bounds the pathological one. A
    LOG-LOSS THAT RETURNS INFINITY IS UNUSABLE FOR COMPARISON, and reporting
    infinity would hide whether the rest of the run was good.
    """
    total = 0.0
    for row, actual in zip(distributions, truth):
        total -= math.log(max(row[actual], floor))
    return total / len(truth)


def calibration_buckets(distributions: Sequence[Sequence[float]],
                        truth: Sequence[int], *, edges=(0.4, 0.6, 0.8, 0.95)):
    """Conviction calibration: bin by confidence, report accuracy per bin.

    **CONVICTION IS NOT SCORED SEPARATELY, DELIBERATELY.** A separate scalar
    double-counts what a proper rule already captures. The bucket check asks
    the different question: are higher-conviction calls actually more often
    right? That distinguishes RIGHT-BUT-NEVER-CONFIDENT from
    CONFIDENT-AND-WRONG, which no single number does.

    **REPORTED, NOT GATED.** Gating would need a threshold, and that would be
    a new R1 figure nothing here supplies.
    """
    bounds = (0.0,) + tuple(edges) + (1.0001,)
    buckets = []
    for lo, hi in zip(bounds, bounds[1:]):
        hits = [(row, actual) for row, actual in zip(distributions, truth)
                if lo <= max(row) < hi]
        if not hits:
            buckets.append({"range": (lo, min(hi, 1.0)), "n": 0,
                            "accuracy": None, "mean_conviction": None})
            continue
        correct = sum(1 for row, actual in hits
                      if max(range(len(row)), key=lambda i: row[i]) == actual)
        buckets.append({
            "range": (lo, min(hi, 1.0)),
            "n": len(hits),
            "accuracy": correct / len(hits),
            "mean_conviction": sum(max(r) for r, _ in hits) / len(hits),
        })
    return buckets


def error_directions(distributions: Sequence[Sequence[float]],
                     truth: Sequence[int], *, volatile_state: int) -> dict:
    """The two error directions, **SEPARATE AND UNCOMBINED**.

    R1 — WHY NOT A WEIGHTED SCORE: the cited asymmetry (arXiv:2104.03667 —
    classifying a volatile regime as calm is the costlier error, because the
    investor fails to hedge tail risk and the loss side of the
    volatility–return relationship is more convex) establishes **direction and
    reason, not an exchange rate**. Weighting them into one number would
    require a cost ratio the source does not supply, so both are reported and
    a reader applies their own.
    """
    volatile_as_calm = calm_as_volatile = volatile_total = calm_total = 0
    for row, actual in zip(distributions, truth):
        predicted = max(range(len(row)), key=lambda i: row[i])
        if actual == volatile_state:
            volatile_total += 1
            if predicted != volatile_state:
                volatile_as_calm += 1
        else:
            calm_total += 1
            if predicted == volatile_state:
                calm_as_volatile += 1
    return {
        "volatile_as_calm": volatile_as_calm,
        "volatile_total": volatile_total,
        "volatile_as_calm_rate": (volatile_as_calm / volatile_total
                                  if volatile_total else None),
        "calm_as_volatile": calm_as_volatile,
        "calm_total": calm_total,
        "calm_as_volatile_rate": (calm_as_volatile / calm_total
                                  if calm_total else None),
        "asymmetry_note": "volatile-as-calm is the costlier direction "
                          "(arXiv:2104.03667); reported separately because "
                          "the source gives direction, not an exchange rate",
    }


def grade(planted: PlantedRun, model: FittedHMM | None = None) -> dict:
    """Run the filter over a planted series and grade it. The whole harness.

    `model` defaults to the generator's own parameters — implementation
    verification, not a fitting test. Pass a broken one to check the harness
    discriminates.
    """
    model = model or planted.model
    rows = filtered_probabilities(model, planted.observations)
    truth = list(planted.true_states)
    volatile = max(range(planted.n_states),
                   key=lambda i: planted.model.covars[i][0][0])
    return {
        "duration_law": planted.duration_law,
        "separation_sigma": planted.separation_sigma,
        "seed": planted.seed,
        "n": len(truth),
        "separation": planted.separation(),
        "state_occupancy": planted.state_occupancy(),
        "brier": brier_score(rows, truth),
        "log_loss": log_loss(rows, truth),
        "argmax_accuracy": sum(
            1 for row, actual in zip(rows, truth)
            if max(range(len(row)), key=lambda i: row[i]) == actual) / len(truth),
        "calibration": calibration_buckets(rows, truth),
        "errors": error_directions(rows, truth, volatile_state=volatile),
    }
