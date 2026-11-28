"""Monte Carlo for strategies — TWO methods, because there are two questions.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The estate resamples in three
places — `hansen_spa` (stationary bootstrap, KC4), `pbo` (CSCV), and
`walk_forward` (folds) — and every one asks *"is this result significant?"*
Nothing asks *"what could this strategy DO?"*

**What Apex does in its absence:** every drawdown figure in the library is THE
ONE DRAWDOWN THAT HAPPENED — a single draw from a distribution nobody has
sampled. BTC breakout's 11.85x return-per-maxDD rests on one realised maximum
drawdown; reorder the same returns and that denominator moves a great deal.
Sizing on it means sizing on a sample of one.

THE TWO QUESTIONS, AND WHY ONE METHOD CANNOT SERVE BOTH
=======================================================
**1. PATH RISK — "if this edge is real, how rough is the ride?"**
Resample the strategy's OWN returns to get a distribution of maximum
drawdown, terminal wealth, and probability of ruin. This assumes the edge and
asks about sequence. It CANNOT tell you whether the edge exists — it
resamples the edge along with everything else.

**2. EDGE REALITY — "is this edge distinguishable from a rule with no
information?"** Permute the SIGNAL against the returns, keeping both series
intact but destroying their alignment. Any performance that survives came
from the market's own drift, not from the timing. Masters' permutation test;
White (2000) is the family-wide analogue.

These answer different things and neither substitutes for the other.

THE METHOD, AND WHY IID RESAMPLING IS REFUSED
==============================================
R1 — BASIS: **primary source cited.** Politis & Romano (1994), the stationary
bootstrap, already implemented in `hansen_spa` and REUSED here rather than
rewritten — two implementations of one ratified resampling scheme is R-002's
shape.

**IID resampling is available and deliberately not the default.** The
literature is explicit about what it costs: shuffling day-by-day treats
observations as exchangeable, destroys serial dependence, and *"the
distribution of maximum drawdowns is compressed toward the centre because the
clustering of bad days has been eliminated."* Drawdown is precisely a
clustering statistic. An IID Monte Carlo would systematically UNDERSTATE the
risk it was built to measure — the flattering direction, which is why it is
offered only as an explicit comparison and never silently.

`compare_schemes` runs both and reports the gap, so the understatement is a
measured number in this estate rather than a claim quoted from a paper.

DETERMINISM
===========
Seeded throughout. No clock. Same inputs and seed give the same distribution.
"""

from __future__ import annotations

import math
import random
import statistics as st
from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.research.hansen_spa import _stationary_bootstrap_indices

#: R1 — BASIS: primary source cited. Politis & White's rule of thumb puts the
#: mean block near n^(1/3); at ~5,000 daily bars that is ~17. KC4 uses 5, which
#: is tuned for a different statistic (a mean), and drawdown depends on much
#: longer runs of bad days than a mean does.
DEFAULT_BLOCK = 17.0
DEFAULT_PATHS = 10_000


class MonteCarloMisuse(Exception):
    """A simulation was asked for in a way that cannot be answered."""


@dataclass(frozen=True)
class PathRisk:
    """The distribution of outcomes, not the one that happened."""

    paths: int
    block_length: float
    scheme: str
    #: What the actual history produced, for comparison against the sample.
    realised_max_drawdown: float
    realised_return_over_maxdd: Optional[float]
    #: Percentiles of maximum drawdown across simulated paths.
    maxdd_p50: float
    maxdd_p95: float
    maxdd_p99: float
    #: Where the realised drawdown sits in the simulated distribution. A high
    #: percentile means the history was LUCKIER than typical.
    realised_maxdd_percentile: float
    #: Fraction of paths ending below their starting value.
    prob_loss: float
    #: Fraction breaching a stated drawdown floor.
    prob_ruin: float
    ruin_threshold: float
    ret_p05: float
    ret_p50: float
    #: The unit the caller DECLARED its returns in (F64 / CL-202). The
    #: simulation always compounds log returns; "simple" was converted by
    #: log1p before resampling, so every figure above is a fraction of the
    #: compounded equity either way.
    returns_kind: str = "log"

    def summary(self) -> str:
        return (
            f"{self.paths} paths ({self.scheme}, block {self.block_length}): "
            f"maxDD realised {self.realised_max_drawdown:.1%} sits at the "
            f"{self.realised_maxdd_percentile:.0%} percentile of simulated "
            f"outcomes (median {self.maxdd_p50:.1%}, p95 {self.maxdd_p95:.1%}, "
            f"p99 {self.maxdd_p99:.1%}); P(loss)={self.prob_loss:.1%}, "
            f"P(drawdown>{self.ruin_threshold:.0%})={self.prob_ruin:.1%}.")


@dataclass(frozen=True)
class SignalPermutation:
    """Does the TIMING carry information, or only the market's drift?"""

    permutations: int
    realised_return: float
    #: Fraction of permuted runs matching or beating the real one.
    p_value: float
    permuted_mean: float
    permuted_p95: float

    @property
    def beats_chance(self) -> bool:
        return self.p_value < 0.05

    def summary(self) -> str:
        return (
            f"{self.permutations} signal permutations: realised total return "
            f"{self.realised_return:+.2%} vs permuted mean "
            f"{self.permuted_mean:+.2%} (p95 {self.permuted_p95:+.2%}); "
            f"p={self.p_value:.4f} — the timing "
            f"{'CARRIES' if self.beats_chance else 'does NOT carry'} "
            "information beyond the drift.")


def _max_drawdown(returns: Sequence[float]) -> float:
    """Peak-to-trough on the compounded curve. Log returns in, fraction out."""
    lvl, peak, dd = 1.0, 1.0, 0.0
    for r in returns:
        lvl *= math.exp(r)
        peak = max(peak, lvl)
        if peak > 0:
            dd = max(dd, (peak - lvl) / peak)
    return dd


def _terminal(returns: Sequence[float]) -> float:
    return math.exp(sum(returns)) - 1.0


def path_risk(returns: Sequence[float], *, paths: int = DEFAULT_PATHS,
              block_length: float = DEFAULT_BLOCK, seed: int,
              ruin_threshold: float = 0.30,
              scheme: str = "stationary",
              returns_kind: str = "log") -> PathRisk:
    """Distribution of drawdown and terminal wealth over resampled paths.

    **THIS ASSUMES THE EDGE AND ASKS ABOUT SEQUENCE.** It resamples the
    strategy's own returns, so an edge that is not real is resampled just as
    faithfully as one that is. It says nothing about whether the strategy
    works — `signal_permutation` and KC4 ask that.

    `scheme="iid"` is available and is the WRONG default: it destroys the
    clustering of bad days and compresses the drawdown distribution toward the
    centre, understating exactly the risk being measured.

    **THE UNIT IS DECLARED, NOT ASSUMED** (F64 / CL-202, 2026-10-13). The
    curve is compounded as `exp(r)`, so the input must be LOG returns; a
    caller holding SIMPLE returns (an equity ratio minus one) declares
    `returns_kind="simple"` and they are converted by log1p first — exactly
    the compounding prod(1 + r) of the same resampled indices. Fed simple
    returns undeclared, `exp(r) > 1 + r` lifts every step, so the drawdowns
    are UNDERSTATED by about the sum of r^2/2 over a fall (3.7 points of p95
    at 4% daily vol, `scripts/mc_f64_return_units.py` I2) and a large step
    overflows. A step at or below -1 (equity wiped out) is refused: no
    compounded curve continues from zero. The default stays "log" because
    every other caller was audited and is log (`research/R-F64-return-units.md`
    §1: the creation judge's `run_specifications.single_returns`, the
    calibration run, and the CL-172/CL-199 gates' log matrices).
    """
    if len(returns) < 100:
        raise MonteCarloMisuse(
            f"{len(returns)} periods is too few for a drawdown distribution; "
            "the tail would be an artefact of the sample length.")
    if scheme not in ("stationary", "iid"):
        raise MonteCarloMisuse(f"unknown scheme {scheme!r}")
    if returns_kind not in ("log", "simple"):
        raise MonteCarloMisuse(
            f"unknown returns kind {returns_kind!r}; 'log' or 'simple'")
    if returns_kind == "simple":
        bad = next((r for r in returns if not r > -1.0), None)
        if bad is not None:
            raise MonteCarloMisuse(
                f"a simple return of {bad} is a total loss or worse; no "
                "compounded curve continues from it")
        returns = [math.log1p(r) for r in returns]

    n = len(returns)
    rng = random.Random(seed)
    dds, rets = [], []
    for _ in range(paths):
        if scheme == "stationary":
            idx = _stationary_bootstrap_indices(n, block_length, rng)
        else:
            idx = [rng.randrange(n) for _ in range(n)]
        sample = [returns[i] for i in idx]
        dds.append(_max_drawdown(sample))
        rets.append(_terminal(sample))

    dds.sort()
    rets_sorted = sorted(rets)

    def pct(sorted_values, q):
        return sorted_values[min(int(len(sorted_values) * q),
                                 len(sorted_values) - 1)]

    realised_dd = _max_drawdown(returns)
    below = sum(1 for d in dds if d <= realised_dd)
    total_ret = _terminal(returns)
    return PathRisk(
        paths=paths, block_length=block_length, scheme=scheme,
        realised_max_drawdown=realised_dd,
        realised_return_over_maxdd=(total_ret / realised_dd
                                    if realised_dd > 0 else None),
        maxdd_p50=pct(dds, 0.50), maxdd_p95=pct(dds, 0.95),
        maxdd_p99=pct(dds, 0.99),
        # **LOW percentile = the history was LUCKY.** Reported as the fraction
        # of simulated paths whose drawdown was no worse than the realised
        # one, so 0.10 means nine paths in ten were worse.
        realised_maxdd_percentile=below / len(dds),
        prob_loss=sum(1 for r in rets if r < 0) / len(rets),
        prob_ruin=sum(1 for d in dds if d >= ruin_threshold) / len(dds),
        ruin_threshold=ruin_threshold,
        ret_p05=pct(rets_sorted, 0.05), ret_p50=pct(rets_sorted, 0.50),
        returns_kind=returns_kind)


def signal_permutation(*, positions: Sequence[float],
                       asset_returns: Sequence[float],
                       permutations: int = 1000, seed: int,
                       block_length: float = DEFAULT_BLOCK) -> SignalPermutation:
    """Permute the SIGNAL against the returns. Masters' permutation test.

    **WHAT MAKES THIS DIFFERENT FROM `path_risk`.** Both series are kept
    intact; only their ALIGNMENT is destroyed. A strategy that is long 60% of
    the time in a rising market will still be long 60% of the time after
    permutation, and will still capture drift — so any performance ABOVE the
    permuted distribution came from the timing rather than from exposure.

    That is the question KC4 cannot ask: KC4 compares a candidate to other
    CONFIGURATIONS of the same idea; this compares it to the same rule with
    no information in it.

    **THE POSITION SERIES IS PERMUTED IN BLOCKS, NOT SHUFFLED.** A long/flat
    signal has its own persistence — a trend rule holds for weeks — and an
    IID shuffle would produce a signal that flips daily, which no rule in this
    estate could generate. The permuted signal must be a plausible signal, or
    the comparison is against a strategy nobody could run.

    **AND IT IS A BLOCK BOOTSTRAP, NOT A PERMUTATION — THE EXPOSURE CLAIM
    ABOVE IS TRUE IN EXPECTATION ONLY** (corrected 2026-10-08, F01; no fault
    id — the sentence is fixed in the same act and the ledger addendum of that
    date is its record). `_stationary_bootstrap_indices` samples WITH
    REPLACEMENT, so a
    resampled signal uses some positions twice and others not at all and its
    exposure varies. Measured (`scripts/measure_f01_validators.py`, M3) on a
    persistent long/flat signal at a realised exposure of 0.50: resampled
    exposure has **sd 0.063 and range [0.295, 0.702]**. The sentence above
    should be read as *"will be long 60% of the time ON AVERAGE after
    resampling"*; a true block permutation — a reordering, every element used
    once — holds it at sd 0.0.

    **THE CODE IS NOT CHANGED, AND THAT IS A MEASURED DECISION RATHER THAN A
    DEFERRAL.** A true block permutation was built as a candidate and
    REFUTED: `scripts/measure_f01_permutation_null.py` measured size and
    power at a controlled level over 60 seeded worlds × 300 resamples, at two
    exposures (0.50, 0.20) and four skill levels. Size is **identical** on
    every arm (0.067 mid, 0.050 low, gap 0.000) and the power gain from the
    true permutation is **+0.033 / +0.067 / +0.033** at mid exposure and
    **-0.017 / +0.067 / -0.017** at low — every gap inside one standard error
    of zero (~0.056 at 60 worlds on a rate near 0.25), with the signs
    flipping. **THE HONEST LIMIT, carried here rather than in a summary:**
    this measurement cannot distinguish a gain of a few points from none, and
    the first run of it measured skill=1.0 and got power 1.000 against 1.000
    — a saturated arm that discriminates nothing. What would re-open it is a
    run at more worlds showing a consistent one-sided gap, or a strategy
    class whose exposure is far from 0.5 and whose timing is weak.
    """
    if len(positions) != len(asset_returns):
        raise MonteCarloMisuse(
            f"positions span {len(positions)} periods and returns "
            f"{len(asset_returns)}; a permutation test needs them aligned or "
            "it is comparing different windows.")
    if len(positions) < 100:
        raise MonteCarloMisuse("too few periods for a permutation test")

    n = len(positions)
    realised = sum(p * r for p, r in zip(positions, asset_returns))
    rng = random.Random(seed)
    sims = []
    for _ in range(permutations):
        idx = _stationary_bootstrap_indices(n, block_length, rng)
        permuted = [positions[i] for i in idx]
        sims.append(sum(p * r for p, r in zip(permuted, asset_returns)))
    sims.sort()
    at_or_above = sum(1 for s in sims if s >= realised)
    return SignalPermutation(
        permutations=permutations,
        realised_return=math.exp(realised) - 1.0,
        # (k+1)/(B+1): the realised path is one of the possible arrangements,
        # so excluding it would let p reach exactly zero, which no finite
        # permutation test can support.
        p_value=(at_or_above + 1) / (permutations + 1),
        permuted_mean=math.exp(st.mean(sims)) - 1.0,
        permuted_p95=math.exp(sims[min(int(len(sims) * 0.95),
                                       len(sims) - 1)]) - 1.0)


def compare_schemes(returns: Sequence[float], *, paths: int = 2000,
                    seed: int, block_length: float = DEFAULT_BLOCK) -> dict:
    """Run both resampling schemes and REPORT THE GAP.

    The literature says IID resampling compresses the drawdown distribution.
    This measures that claim in THIS estate rather than quoting it, so the
    choice of default is evidenced locally.
    """
    a = path_risk(returns, paths=paths, block_length=block_length, seed=seed,
                  scheme="stationary")
    b = path_risk(returns, paths=paths, block_length=block_length, seed=seed,
                  scheme="iid")
    return {
        "stationary": a, "iid": b,
        "p95_understatement": a.maxdd_p95 - b.maxdd_p95,
        "p99_understatement": a.maxdd_p99 - b.maxdd_p99,
        "note": (
            f"IID resampling reports a p95 drawdown {b.maxdd_p95:.1%} against "
            f"the stationary bootstrap's {a.maxdd_p95:.1%}. A POSITIVE gap "
            "means IID understates the risk, which is the flattering "
            "direction and the reason it is not the default."),
    }
