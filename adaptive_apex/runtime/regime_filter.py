"""R-EST-8 — Apex owns the filter. The forward recursion, from fitted parameters.

WHY THIS IS OURS AND NOT A LIBRARY CALL
========================================
**Necessity first.** hmmlearn provides the multivariate emissions the
literature requires, and it has **no filtered output at all** — probed against
its 0.3.3 source, where the string "filtered" does not occur in `base.py` or
`hmm.py`. `score_samples` returns posteriors computed from BOTH the forward
and backward lattices, which is SMOOTHED. The forward lattice is a local
variable inside `_score_log`. So the required quantity is not merely
inconvenient to reach; it is absent from the public API.

**And posture, which would apply even if it were available.** This is the
estate's established treatment of gate-critical computation:
`gate_scorer.py` hand-rolls ICC, effective-N and the cluster bootstrap on
numpy where scipy ships equivalents. **Filtering IS the gate-critical
computation** — it produces the call that informs a decision — so the FILTERED
guarantee rests on pinned code here rather than on a library's attribute
naming or a private method's continued existence.

**No private methods.** `_do_forward_pass` and every other underscore-prefixed
entry point is off limits: a guarantee resting on an internal is a guarantee
that a minor version bump can remove.

WHAT MAKES THE OUTPUT FILTERED
===============================
At each step the recursion uses observations 1..t and NOTHING after t. The
backward pass — which is what turns filtered into smoothed — is simply not
implemented here, so smoothing is not something a caller can reach by passing
a flag. `test_the_filter_never_looks_forward` asserts it by PERTURBATION: a
change to observation t+1 must not move the filtered probability at t.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


class FilterInputInvalid(ValueError):
    """The fitted parameters or observations are not usable as given."""


@dataclass(frozen=True)
class FittedHMM:
    """The fitted parameters, named as hmmlearn names them (R-EST-8).

    Deliberately a plain record rather than a wrapper around a library object:
    the filter must run from PARAMETERS, so that a fit produced anywhere —
    hmmlearn today, something else later, a stored parameter set after a
    restart — filters identically.
    """

    #: Initial state distribution, length k.
    startprob: tuple
    #: Row-stochastic transition matrix, k x k. `transmat[i][j]` = P(j | i).
    transmat: tuple
    #: Per-state mean vectors, k x d.
    means: tuple
    #: Per-state FULL covariance matrices, k x d x d.
    covars: tuple

    def __post_init__(self) -> None:
        k = len(self.startprob)
        if k < 1:
            raise FilterInputInvalid("a model with no states is not a model")
        if abs(math.fsum(self.startprob) - 1.0) > 1e-8:
            raise FilterInputInvalid(
                f"startprob sums to {math.fsum(self.startprob)}, not 1.0")
        if len(self.transmat) != k or any(len(row) != k for row in self.transmat):
            raise FilterInputInvalid(
                f"transmat is not {k}x{k}; a filter cannot silently reshape it")
        for i, row in enumerate(self.transmat):
            if abs(math.fsum(row) - 1.0) > 1e-8:
                raise FilterInputInvalid(
                    f"transmat row {i} sums to {math.fsum(row)}, not 1.0")
        if len(self.means) != k or len(self.covars) != k:
            raise FilterInputInvalid("means/covars do not match the state count")
        d = len(self.means[0])
        for i, cov in enumerate(self.covars):
            if len(cov) != d or any(len(r) != d for r in cov):
                raise FilterInputInvalid(f"covars[{i}] is not {d}x{d}")

    @property
    def n_states(self) -> int:
        return len(self.startprob)

    @property
    def n_features(self) -> int:
        return len(self.means[0])


def _cholesky(matrix) -> list:
    """Lower-triangular Cholesky factor. Raises on a non-PD matrix.

    Hand-rolled rather than imported for the reason the module docstring
    gives, and because it is twelve lines. A non-positive-definite covariance
    RAISES rather than being nudged: a nudged covariance is a different model,
    and silently fitting one is how a singular fit becomes an invisible one.
    """
    n = len(matrix)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            total = sum(L[i][m] * L[j][m] for m in range(j))
            if i == j:
                radicand = matrix[i][i] - total
                if radicand <= 0.0:
                    raise FilterInputInvalid(
                        f"covariance is not positive definite at index {i} "
                        f"(radicand {radicand!r}). Refused rather than "
                        "regularised: a nudged covariance is a different "
                        "model from the one that was fitted.")
                L[i][j] = math.sqrt(radicand)
            else:
                L[i][j] = (matrix[i][j] - total) / L[j][j]
    return L


def _log_gaussian_density(x, mean, chol) -> float:
    """log N(x | mean, LL^T), from the Cholesky factor.

    Solved by forward substitution rather than by inverting the covariance —
    an explicit inverse is both slower and less stable, and the quadratic form
    only ever needs L^-1 (x - mu).
    """
    d = len(x)
    diff = [x[i] - mean[i] for i in range(d)]
    # Forward substitution: solve L z = diff.
    z = [0.0] * d
    for i in range(d):
        z[i] = (diff[i] - sum(chol[i][j] * z[j] for j in range(i))) / chol[i][i]
    quad = sum(v * v for v in z)
    log_det = 2.0 * sum(math.log(chol[i][i]) for i in range(d))
    return -0.5 * (d * math.log(2.0 * math.pi) + log_det + quad)


def filtered_probabilities(model: FittedHMM,
                           observations: Sequence[Sequence[float]]) -> tuple:
    """P(S_t = i | x_1..x_t) for every t. **THE FILTERED CALL.**

    The recursion, written out because it is the routine that makes FILTERED
    true and a reader should not have to reconstruct it:

        α_1(i) ∝ π_i · b_i(x_1)
        α_t(i) ∝ [ Σ_j α_{t-1}(j) · A[j][i] ] · b_i(x_t)

    with α normalised at every step. **Observation t+1 appears nowhere in
    α_t**, which is what the perturbation test asserts.

    Normalising each step (rather than accumulating raw likelihoods and
    scaling at the end) is what keeps this stable over 1000+ bars: unnormalised
    forward variables underflow to zero within a few hundred observations, and
    a filter that silently underflows returns a uniform posterior that looks
    like honest uncertainty.
    """
    if not observations:
        raise FilterInputInvalid(
            "no observations: a filtered call over an empty window is not a "
            "call, and returning the prior would state a belief nobody formed")

    k, d = model.n_states, model.n_features
    for t, x in enumerate(observations):
        if len(x) != d:
            raise FilterInputInvalid(
                f"observation {t} has {len(x)} features; the model was fitted "
                f"on {d}. A filter cannot pad or truncate an observation.")

    chols = [_cholesky(cov) for cov in model.covars]

    out = []
    previous = None
    for x in observations:
        log_b = [_log_gaussian_density(x, model.means[i], chols[i])
                 for i in range(k)]
        if previous is None:
            prior = list(model.startprob)
        else:
            prior = [math.fsum(previous[j] * model.transmat[j][i]
                               for j in range(k)) for i in range(k)]

        # Work in logs, then exponentiate against the max — the standard
        # log-sum-exp guard. Without it a state with a very small prior and a
        # very small density underflows to exactly zero and can never recover.
        log_alpha = []
        for i in range(k):
            p = prior[i]
            log_alpha.append(-math.inf if p <= 0.0
                             else math.log(p) + log_b[i])
        peak = max(log_alpha)
        if peak == -math.inf:
            raise FilterInputInvalid(
                "every state has zero probability at this observation — the "
                "model cannot have produced it. Refused rather than reset to "
                "uniform, which would report certainty-free confidence as a "
                "measurement.")
        weights = [math.exp(v - peak) for v in log_alpha]
        total = math.fsum(weights)
        current = [w / total for w in weights]
        out.append(tuple(current))
        previous = current

    return tuple(out)
