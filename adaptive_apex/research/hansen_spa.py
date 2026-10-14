"""Hansen's Superior Predictive Ability test — KC4's ruled method.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-KILL-1 ruled KC4's deflation
method to be Hansen's SPA (Hansen 2005) on 2026-08-20, and nothing implements
it. `research/deflated_sharpe.py` computes the Deflated Sharpe Ratio, which
R-KILL-1 explicitly rules OUT as KC4's method: KC1 is measured in
return-per-maxDD, every analytic deflation is defined over a Sharpe or a
t-statistic, and *"NO BRIDGE from return-per-maxDD to a Sharpe exists in §6,
in FIX4, or in the vault."*

**What the estate did in its absence, and it happened on 2026-08-21:** a DSR
of 0.968 was reported as though it were a KC4 verdict for S207. The runner's
own output said otherwise in the same breath — *"DSR is reported as a
PROBABILITY, not as a KC4 verdict"* — and was read past. A ruled method with
no implementation invites the nearest available number to stand in for it.

WHY A BOOTSTRAP, IN R-KILL-1'S OWN WORDS
=========================================
*"A bootstrap test recomputes WHATEVER statistic it is given on each
resample, so Hansen's SPA deflates return-per-maxDD directly."* That is the
property being bought. Note R-KILL-3's limit on it, which this module honours
rather than works around: SPA's statistic is a maximum of MEAN loss
differentials, and return-per-maxDD is a PATH FUNCTIONAL that does not fit
that form. **So SPA here runs on the per-period return series**, alongside
KC1 rather than in place of it — *"KC1 asks whether the pain is acceptable,
SPA asks whether the result is luck."*

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT RETURNS THREE p-VALUES, NOT ONE.** Hansen's lower, consistent and upper
bounds differ only in how much poor models in the pool are recentred. A
consistent p-value quoted alone hides how sensitive the verdict is to the
pool's tail — and the pool is exactly what R-KILL-2 leaves unruled. The
SPREAD between lower and upper is the honest measure of that sensitivity, and
nothing asks for it.

**IT REFUSES TO RENDER A VERDICT.** ~~R-KILL-2 leaves the significance level
unruled~~ — **R-KILL-4 ruled it at 0.05 on 2026-08-22**, and the refusal
stands anyway. R-KILL-2's basis is that *"a threshold chosen after seeing the
score is the exact defect KC4 exists to punish"*, and that argument does not
expire when a level is set: an embedded default would let a future caller
re-decide the level by omission. `SPAResult` carries no `passed` field;
`kc4_verdict` applies the level and REQUIRES it as an argument.

**EVERY PARAMETER IS REQUIRED.** No default block length, no default resample
count, no default seed. R-KILL-2 lists precisely these as unruled, and a
default is a ruling taken quietly by whoever wrote the signature.

**IT REFUSES A POOL IT CANNOT SEE.** SPA needs the per-period series of every
candidate, and R-KILL-2 records that most of the historical 45 do not
regenerate — *"a method that cannot be fed is not yet a method."* This takes
series, never a count `k`, so a pool that cannot be produced cannot be
faked.

DETERMINISM
===========
The seed is required and threaded; the generator is constructed from it and
never from global state. Two runs with one seed give one answer.

REFERENCES
==========
Hansen, P.R. (2005), "A Test for Superior Predictive Ability", *Journal of
Business & Economic Statistics* 23(4), 365-380.
Politis, D.N. & Romano, J.P. (1994), "The Stationary Bootstrap", *JASA*
89(428), 1303-1313.
"""

from __future__ import annotations

import math
import random
import statistics as st
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence


#: KC4's ruled significance level. **R-KILL-4 (Hussain, 2026-08-22)**, which
#: answers R-KILL-2 and supersedes it.
#:
#: R1 — BASIS: derived from data. Two studies, 2026-08-22. Null calibration:
#: 120 replications of block-shuffled, DEMEANED series — no edge by
#: construction — gave 0% rejection at 0.10, 0.05 and 0.01 across pools of 3,
#: 10 and 30. SPA is strongly conservative here, so a stricter level would
#: stack conservatism on conservatism. Pool sensitivity: growing the pool
#: tenfold moved p by ~0.005, so the level does not turn on the `k` choice.
KC4_SIGNIFICANCE_LEVEL = 0.05

#: The ruled bootstrap parameters, so callers cite one source.
KC4_BLOCK_LENGTH = 5.0
KC4_RESAMPLES = 10_000
KC4_SEED = 20260821


class SPAMisuse(Exception):
    """The test was asked for in a way that cannot be answered."""


@dataclass(frozen=True)
class SPAResult:
    """Hansen's three p-values, and everything they rest on.

    **No `passed` field, deliberately.** The level is ruled (R-KILL-4) but
    is applied by `kc4_verdict` at the call site — see the module note on why
    the refusal outlives the ruling.
    """

    candidate: str
    n_periods: int
    pool_size: int
    #: The studentised SPA statistic, max over the pool.
    statistic: float
    p_lower: float
    p_consistent: float
    p_upper: float
    block_length: float
    resamples: int
    seed: int

    @property
    def spread(self) -> float:
        """Upper minus lower. **How much the pool's tail is driving this.**

        A wide spread says the verdict depends heavily on which poor models
        were included — which is R-KILL-2's unruled `k` question showing up
        as a number rather than as an argument.
        """
        return self.p_upper - self.p_lower

    def summary(self) -> str:
        return (f"SPA {self.candidate}: statistic={self.statistic:.4f} "
                f"p_consistent={self.p_consistent:.4f} "
                f"(lower={self.p_lower:.4f} upper={self.p_upper:.4f}, "
                f"spread={self.spread:.4f}) over pool of {self.pool_size} "
                f"across T={self.n_periods}, block={self.block_length}, "
                f"B={self.resamples}, seed={self.seed}. "
                f"**NO VERDICT FROM THIS OBJECT**: the level is ruled "
                f"(R-KILL-4, alpha={KC4_SIGNIFICANCE_LEVEL}) and is applied "
                f"at the call site via `kc4_verdict`, never here.")


def kc4_verdict(result: "SPAResult", *, alpha: float) -> bool:
    """Apply a significance level to an SPA result. **`alpha` is required.**

    The level is RULED (R-KILL-4, alpha=0.05) and `KC4_SIGNIFICANCE_LEVEL`
    carries it — but it is still a required argument rather than a default,
    and that is deliberate. R-KILL-2's basis is that *"a threshold chosen
    after seeing the score is the exact defect KC4 exists to punish"*; a
    default would let a future caller re-decide the level by omission,
    silently, which is the same defect with better manners.

    Uses the CONSISTENT p-value — Hansen's own recommendation, and the one
    whose recentring is why pool size costs so little here.
    """
    if not 0.0 < alpha < 1.0:
        raise SPAMisuse(f"alpha={alpha} is not a significance level")
    return result.p_consistent <= alpha


def _stationary_bootstrap_indices(n: int, block_length: float,
                                  rng: random.Random) -> list:
    """Politis-Romano: geometric blocks, wrapped, expected length `block_length`.

    Wrapping (rather than truncating) keeps every observation equally likely
    to appear, which is the property that makes the resample stationary.
    """
    q = 1.0 / block_length
    out, i = [], rng.randrange(n)
    while len(out) < n:
        out.append(i)
        if rng.random() < q:
            i = rng.randrange(n)
        else:
            i = (i + 1) % n
    return out


def spa_test(*, candidate: str,
             candidate_returns: Sequence[float],
             pool_returns: Mapping[str, Sequence[float]],
             benchmark_returns: Optional[Sequence[float]] = None,
             block_length: float,
             resamples: int,
             seed: int) -> SPAResult:
    """Run SPA for `candidate` against `pool_returns`.

    `pool_returns` is every OTHER candidate that was compared — the search
    the deflation is correcting for. It must carry SERIES, never a count.

    `benchmark_returns` defaults to a zero series (cash) when not supplied,
    which is stated rather than silent: the null then reads *"no model in the
    pool beats holding cash"*.
    """
    if not candidate_returns:
        raise SPAMisuse(f"{candidate}: no return series to test")
    if not pool_returns:
        raise SPAMisuse(
            f"{candidate}: an empty pool is not a search. SPA corrects for "
            "the comparisons that were made; with none, there is nothing to "
            "deflate and the test is not the right instrument.")
    if block_length <= 0:
        raise SPAMisuse("block_length must be positive")
    if resamples < 100:
        raise SPAMisuse(
            f"resamples={resamples} is too few for a bootstrap p-value to "
            "have resolution; the smallest reportable p-value is 1/B")

    n = len(candidate_returns)
    for name, series in pool_returns.items():
        if len(series) != n:
            raise SPAMisuse(
                f"{name} spans {len(series)} periods against the candidate's "
                f"{n}. They must cover the same periods, or the comparison "
                "is between windows rather than between models.")

    bench = list(benchmark_returns) if benchmark_returns is not None \
        else [0.0] * n
    if len(bench) != n:
        raise SPAMisuse("benchmark spans a different number of periods")

    # Loss differentials, one series per model. Loss is the NEGATIVE return,
    # so a positive differential means the model beat the benchmark.
    models = {candidate: list(candidate_returns)}
    models.update({k: list(v) for k, v in pool_returns.items()})
    diffs = {k: [r - b for r, b in zip(v, bench)] for k, v in models.items()}
    names = sorted(diffs)

    means = {k: st.mean(diffs[k]) for k in names}
    rng = random.Random(seed)

    # ω̂_k from the bootstrap itself, as Hansen prescribes rather than from a
    # HAC plug-in: the resampling scheme and the variance estimate then share
    # one set of assumptions instead of two.
    boot_means = {k: [] for k in names}
    for _ in range(resamples):
        idx = _stationary_bootstrap_indices(n, block_length, rng)
        for k in names:
            d = diffs[k]
            boot_means[k].append(sum(d[i] for i in idx) / n)

    omega = {}
    for k in names:
        var = st.pvariance([b - means[k] for b in boot_means[k]])
        omega[k] = math.sqrt(n * var) if var > 0 else 0.0

    def studentised(mean_value, k):
        return (math.sqrt(n) * mean_value / omega[k]) if omega[k] > 0 else 0.0

    statistic = max([0.0] + [studentised(means[k], k) for k in names])

    # Hansen's three recentring rules. They differ only in which models are
    # treated as having no true edge under the null.
    threshold = {k: -(0.25 * n ** -0.25) * omega[k] for k in names}
    g = {
        "lower": {k: (means[k] if means[k] >= 0 else 0.0) for k in names},
        "consistent": {k: (means[k] if means[k] >= threshold[k] else 0.0)
                       for k in names},
        "upper": {k: means[k] for k in names},
    }

    counts = {"lower": 0, "consistent": 0, "upper": 0}
    for b in range(resamples):
        for rule in counts:
            z = max([0.0] + [studentised(boot_means[k][b] - g[rule][k], k)
                             for k in names])
            if z >= statistic:
                counts[rule] += 1

    return SPAResult(
        candidate=candidate, n_periods=n, pool_size=len(pool_returns),
        statistic=statistic,
        p_lower=counts["lower"] / resamples,
        p_consistent=counts["consistent"] / resamples,
        p_upper=counts["upper"] / resamples,
        block_length=block_length, resamples=resamples, seed=seed)


# ─────────────────────── where the verdict came from ────────────────────────

@dataclass(frozen=True)
class SPADecomposition:
    """**WHY a KC4 verdict came out as it did, and what passing would take.**

    THE GAP THIS CLOSES, found 2026-08-26. `spa_test` returns three p-values
    and nothing else. Across 244 strategies, 47 cleared KC1 and 0 cleared KC4,
    and there was no way to say WHICH configuration beat the candidate, by how
    much, or how far short of significance the whole sweep fell. "Everything
    failed" and "the bar is unreachable" are different findings and the
    p-value alone cannot distinguish them.

    **THE FINDING THIS SURFACED IMMEDIATELY.** Hansen's statistic is a maximum
    over the WHOLE model set, candidate and pool together, so the null being
    tested is *"no model in this sweep beats the benchmark"* — NOT *"the
    candidate beats the benchmark"*. Where `argmax` is a pool member rather
    than the candidate, a rejection would not have validated the candidate at
    all. That is sound as a KILL gate (if nothing in the sweep beats the
    benchmark, the candidate certainly does not) and it is NOT a test of the
    candidate in isolation. The distinction was never recorded anywhere.
    """

    candidate: str
    #: Studentised mean loss differential, per model. Higher is better.
    studentised: dict
    #: The model achieving the maximum — **the candidate, or a pool member.**
    argmax: str
    #: The test statistic actually used (the max above, floored at zero).
    statistic: float
    #: 95th percentile of the bootstrapped null distribution of that maximum.
    #: **THE BAR.** The p-value says whether it was cleared; this says by how
    #: much it was missed.
    critical_value_95: float

    @property
    def candidate_is_argmax(self) -> bool:
        return self.argmax == self.candidate

    @property
    def shortfall(self) -> float:
        """How far the statistic fell short. Negative means it cleared."""
        return self.critical_value_95 - self.statistic

    @property
    def candidate_rank(self) -> int:
        """1 = best in the sweep."""
        order = sorted(self.studentised, key=lambda k: -self.studentised[k])
        return order.index(self.candidate) + 1 if self.candidate in order else -1

    def summary(self) -> str:
        who = ("the CANDIDATE" if self.candidate_is_argmax
               else f"a POOL MEMBER ({self.argmax})")
        return (f"{self.candidate}: statistic {self.statistic:.3f} vs the 95% "
                f"critical value {self.critical_value_95:.3f} "
                f"(shortfall {self.shortfall:+.3f}); the maximum was achieved "
                f"by {who}; candidate ranks {self.candidate_rank} of "
                f"{len(self.studentised)} in the sweep.")


def spa_decompose(*, candidate: str,
                  candidate_returns: Sequence[float],
                  pool_returns: Mapping[str, Sequence[float]],
                  benchmark_returns: Optional[Sequence[float]] = None,
                  block_length: float, resamples: int,
                  seed: int) -> SPADecomposition:
    """Re-derive `spa_test`'s intermediates and report them.

    **THIS RECOMPUTES RATHER THAN SHARING STATE, AND THAT IS A KNOWN COST.**
    `spa_test` returns only p-values, so the intermediates are not reachable
    without either refactoring it or repeating the arithmetic. Repeating it is
    R-002's shape — two implementations of one ratified computation — so the
    agreement is PINNED BY A TEST rather than assumed: see
    `test_spa_decomposition.py`, which asserts the statistic recomputed here
    equals the one `spa_test` used on the same inputs and seed.

    If the two ever diverge, that test fails and this function is wrong, not
    `spa_test`.
    """
    n = len(candidate_returns)
    bench = list(benchmark_returns) if benchmark_returns is not None         else [0.0] * n
    models = {candidate: list(candidate_returns)}
    models.update({k: list(v) for k, v in pool_returns.items()})
    diffs = {k: [r - b for r, b in zip(v, bench)] for k, v in models.items()}
    names = sorted(diffs)
    means = {k: st.mean(diffs[k]) for k in names}

    rng = random.Random(seed)
    boot = {k: [] for k in names}
    for _ in range(resamples):
        idx = _stationary_bootstrap_indices(n, block_length, rng)
        for k in names:
            d = diffs[k]
            boot[k].append(sum(d[i] for i in idx) / n)

    omega = {}
    for k in names:
        var = st.pvariance([b - means[k] for b in boot[k]])
        omega[k] = math.sqrt(n * var) if var > 0 else 0.0

    def stud(m, k):
        return (math.sqrt(n) * m / omega[k]) if omega[k] > 0 else 0.0

    studentised = {k: stud(means[k], k) for k in names}
    statistic = max([0.0] + list(studentised.values()))

    # `consistent` is the rule KC4 reads (R-KILL-1), so the null distribution
    # is built under that same recentring — a critical value from a different
    # rule would not be the bar this gate applies.
    thr = {k: -(0.25 * n ** -0.25) * omega[k] for k in names}
    g = {k: (means[k] if means[k] >= thr[k] else 0.0) for k in names}
    null_max = sorted(
        max([0.0] + [stud(boot[k][b] - g[k], k) for k in names])
        for b in range(resamples))
    crit = null_max[min(int(len(null_max) * 0.95), len(null_max) - 1)]

    return SPADecomposition(
        candidate=candidate, studentised=studentised,
        argmax=max(names, key=lambda k: studentised[k]),
        statistic=statistic, critical_value_95=crit)


# ─────────────────────── the CANDIDATE's own bar (CL-219) ───────────────────

@dataclass(frozen=True)
class CandidateSPAResult:
    """Whether the CANDIDATE — not merely some model in the pool — clears
    the bootstrapped maximum. **No `passed` field**, for `SPAResult`'s reason.

    THE GAP, NAMED (R3; CL-219, F08). `spa_test`'s statistic is a maximum
    over the whole model set, so its null is *"no model in this sweep beats
    the benchmark"* (`SPADecomposition`'s finding, 2026-08-26). As a door for
    ONE rule that is sound only while the pool holds that rule's own grid:
    widen the pool to every rule tried on the instrument, as R-KILL-4's pool
    definition requires, and a null rule passes on ANOTHER rule's edge.
    Measured (`scripts/mc_cl219_design.py`, pre-registered): the widened
    global p let a null rule through KC4 in 24-36% of the worlds with one
    real edge among 4-16 rules.

    THE METHOD. Hansen's consistent recentring (unchanged) and the
    single-step maximum of Romano & Wolf (2005): the candidate's own
    studentised mean is compared with the bootstrapped maximum over the
    whole pool. This is the first step of the stepwise SPA of Hsu, Hsu &
    Kuan (2010), so its rejections are a subset of the global test's on the
    same pool and the same draws: `p_candidate >= p_global`, always.
    """

    candidate: str
    n_periods: int
    pool_size: int
    candidate_statistic: float
    global_statistic: float
    argmax: str
    p_candidate: float
    p_global: float
    block_length: float
    resamples: int
    seed: int

    def summary(self) -> str:
        return (f"candidate SPA {self.candidate}: t={self.candidate_statistic:.4f} "
                f"p_candidate={self.p_candidate:.4f} (global p={self.p_global:.4f}, "
                f"max t={self.global_statistic:.4f} by {self.argmax}) over a pool "
                f"of {self.pool_size} across T={self.n_periods}, "
                f"block={self.block_length}, B={self.resamples}, seed={self.seed}. "
                "NO VERDICT FROM THIS OBJECT.")


def spa_candidate_test(*, candidate: str,
                       candidate_returns: Sequence[float],
                       pool_returns: Mapping[str, Sequence[float]],
                       benchmark_returns: Optional[Sequence[float]] = None,
                       block_length: float, resamples: int,
                       seed: int) -> CandidateSPAResult:
    """The candidate's own p under Hansen's consistent rule, over `pool_returns`.

    **ONE BOOTSTRAP, SHARED WITH `spa_test`.** The draws come from the same
    `_stationary_bootstrap_indices` on the same `random.Random(seed)`, so the
    resamples are identical to `spa_test`'s; the arithmetic is vectorised
    (a pool of ~25 rules at 10,000 resamples is minutes in pure Python), and
    `p_global` is pinned EQUAL to `spa_test`'s `p_consistent` by
    `tests/test_cl219_cross_rule_kc4.py` — two implementations of one
    computation held together by a test, `spa_decompose`'s precedent. If they
    ever disagree, this function is wrong, not `spa_test`.
    """
    import numpy as np

    if not candidate_returns:
        raise SPAMisuse(f"{candidate}: no return series to test")
    if not pool_returns:
        raise SPAMisuse(f"{candidate}: an empty pool is not a search")
    if block_length <= 0:
        raise SPAMisuse("block_length must be positive")
    if resamples < 100:
        raise SPAMisuse(f"resamples={resamples} is too few for a bootstrap p-value")
    n = len(candidate_returns)
    for name, series in pool_returns.items():
        if len(series) != n:
            raise SPAMisuse(f"{name} spans {len(series)} periods against the "
                            f"candidate's {n}")
    if candidate in pool_returns:
        raise SPAMisuse(f"{candidate} is in its own pool")
    bench = list(benchmark_returns) if benchmark_returns is not None else [0.0] * n
    if len(bench) != n:
        raise SPAMisuse("benchmark spans a different number of periods")

    models = {candidate: list(candidate_returns)}
    models.update({k: list(v) for k, v in pool_returns.items()})
    names = sorted(models)
    D = np.array([[r - b for r, b in zip(models[k], bench)] for k in names]).T
    mu = np.array([st.mean(D[:, j].tolist()) for j in range(len(names))])

    rng = random.Random(seed)
    # one resample at a time: a (resamples x n) count matrix is ~200 MB at
    # R-KILL-4's 10,000 draws on a 2,500-bar window
    B = np.empty((resamples, len(names)))
    for b in range(resamples):
        idx = np.fromiter(_stationary_bootstrap_indices(n, block_length, rng), dtype=np.intp,
                          count=n)
        B[b] = D[idx].sum(axis=0) / n
    var = [st.pvariance((B[:, j] - mu[j]).tolist()) for j in range(len(names))]
    omega = np.array([math.sqrt(n * v) if v > 0 else 0.0 for v in var])
    safe = np.where(omega > 0, omega, np.inf)
    t = math.sqrt(n) * mu / safe
    thr = -(0.25 * n ** -0.25) * omega
    g = np.where(mu >= thr, mu, 0.0)
    null_max = np.maximum(0.0, (math.sqrt(n) * (B - g) / safe).max(axis=1))
    stat = max(0.0, float(t.max()))
    c = names.index(candidate)
    t_c = float(t[c])
    return CandidateSPAResult(
        candidate=candidate, n_periods=n, pool_size=len(pool_returns),
        candidate_statistic=t_c, global_statistic=stat,
        argmax=names[int(np.argmax(t))],
        p_candidate=float((null_max >= max(0.0, t_c)).mean()),
        p_global=float((null_max >= stat).mean()),
        block_length=block_length, resamples=resamples, seed=seed)
