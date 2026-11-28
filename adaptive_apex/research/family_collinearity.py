r"""Effective breadth of a family set — the measurement CL-18 cites, in the tree.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault row CL-60: *"The measurements
four rows cite exist only in a session scratchpad — no script or artifact in
the repo, so none can be re-run"*. CL-18's figure is one of them: *"Measured
2026-09-26, participation ratio of the return-correlation eigenspectrum: AMD
**4.48**, BTC **4.04**, EURUSD **4.74**, SPY **4.40**, XAUUSD **4.45** — of
16; top eigenvalue about 42% in every case."* Nothing under `scripts/` or
`adaptive_apex/` computed it.

**What the system did in the gap's absence, and this is the part the row does
not state:** the figure became LOAD-BEARING anyway.
`scripts/mc_breadth_rulings.py`'s own docstring calibrates its synthetic book
against it — *"the participation ratio of its TRUE correlation matrix is
printed (must land near 4.4 or the model is wrong)"* — so a shipped gate
validates its market model against a number nobody could recompute. CL-18 also
feeds X07 GOV-Q1 (is the effective-N floor reachable at all) and its own dated
disposition (addendum 533, R5): *"the effective rank is measured yearly with
its sd, may never fall"*. A yearly ratchet on a quantity with no implementation
is a ratchet on a recollection.

WHAT THIS MODULE DOES THAT THE ROW'S REMEDY DOES NOT REQUIRE
=============================================================
The row asks only that the figure be recomputable. This module also:

* **reports the NOISE CEILING beside the figure.** A sample correlation matrix
  at finite T has an upward-biased top eigenvalue, so PR is biased DOWN — a
  set of genuinely independent families looks concentrated. `noise_ceiling`
  measures PR of independent streams at the SAME (N, T) by simulation, so the
  reader sees how far 4.4 sits from what pure sampling would produce. Without
  it the figure cannot be told from an artefact of the window length.
* **reports Meucci's ENB alongside PR, and refuses to call them the same.**
  They answer different questions and the estate's two owners use different
  ones (see RECONCILED, below).
* **states the equicorrelated rho that would reproduce the measured PR.** CL-18's
  own dated note asserts rho 0.3 *"the correlation that reproduces this row's
  four effective bets of sixteen"*; `equicorrelation_for` computes the rho that
  actually does, and the two disagree. The module prints the measurement and
  names the disagreement; which owner is right is not its call (R4 clause (a)).

THE STATISTIC, AND ITS SOURCE
==============================
`participation_ratio` is the participation ratio of the EIGENVALUE spectrum,

    PR = (sum lambda_i)^2 / sum lambda_i^2 ,

which for a correlation matrix (trace = N) is N^2 / ||C||_F^2 — the effective
number of independent directions the family set spans. R1 — BASIS: primary
source cited. The inverse participation ratio is the localisation measure of
Plerou, Gopikrishnan, Rosenow, Amaral, Guhr & Stanley, *Phys. Rev. E* 65
026114 (2002), carried into portfolio theory as the effective number of
contributing assets; the spectrum form used here is the "effective rank" /
Rao-quadratic-entropy family (Springer, *Financial Innovation*, 2026,
"Bridging inverse participation ratio and portfolio theory"). **The two are
not the same object and the literature uses one name for both** — the IPR of a
single eigenVECTOR says how many assets load on one direction; the PR of the
eigenVALUE spectrum says how many directions matter. CL-18's words are
"participation ratio of the return-correlation eigenspectrum", which is the
latter, and this module implements only the latter and says so.

`effective_number_of_bets` is Meucci's ENB — the exponential entropy of the
principal-portfolio variance shares of a given book (Meucci, "Managing
Diversification", *Risk* 22(5), 2009; graded A- here: a trade journal with
editorial review, not a blind-refereed finance journal, and the estate's
`mc_breadth_rulings.py` grades the same source A. Nothing below turns on the
difference).

RECONCILED — WHY BOTH, AND WHY NEITHER REPLACES THE OTHER
==========================================================
PR is a property of the correlation matrix alone: how many independent bets the
family set COULD express. ENB is a property of a BOOK in that matrix: how many
the book actually takes, and it needs weights. CL-18 cites PR;
`mc_breadth_rulings.py`'s admission bar is built on ENB. A reader who assumes
they are interchangeable will compare 4.4 against a bar set on a different
quantity. So `measure` returns both, with the book stated (equal weight unless
given), and asserts nothing about their relation beyond the bounds every
diversification index satisfies: both lie in (0, N].

DETERMINISM. `noise_ceiling` takes its seed as a parameter and uses
`random.Random` only; no module here reads the wall clock and nothing is
seeded from a string hash (the L09 lesson: Python randomises string hashing
per process, so `hash(name)` as a seed makes a gate non-reproducible).

LIMITS, STATED.
* PR is computed on the common PREFIX of the streams. Families warm up for
  different spans, so a stream that starts later would otherwise pull the
  correlation toward its own sub-window; truncation is the conservative
  choice and the truncated length is reported.
* The streams are GROSS (cost 0). Cost enters every stream almost identically
  at these turnover rates, so it moves levels and barely moves correlations —
  but that is an assumption, not a measurement, and it is why `measure` takes
  `cost` and records it rather than hard-coding zero.
* A correlation matrix is a LINEAR summary. Two rules that are uncorrelated
  day to day and both lose in the same drawdown are two bets here and one in
  the tail; `research/tail_correlation.py` is the estate's reader for that and
  this module does not duplicate it.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

#: Both indices are bounded by the number of streams; a value outside
#: (0, N] means the matrix handed in was not a correlation matrix.
_TOL = 1e-9


class CollinearityMisuse(Exception):
    """A caller asked for a figure the inputs cannot support."""


# --------------------------------------------------------------------------
# the spectrum
# --------------------------------------------------------------------------
def eigenvalues(matrix: Sequence[Sequence[float]],
                sweeps: int = 200) -> List[float]:
    """Eigenvalues of a symmetric matrix, descending — cyclic Jacobi.

    ONE implementation, deliberately pure-Python: this is a governance
    measurement and a second code path for the same spectrum is the R-002
    shape. `tests/test_family_collinearity.py` pins it against
    `numpy.linalg.eigvalsh` rather than running both here.
    """
    n = len(matrix)
    if n == 0:
        raise CollinearityMisuse("an empty matrix has no spectrum")
    for row in matrix:
        if len(row) != n:
            raise CollinearityMisuse("the matrix is not square")
    a = [[float(v) for v in row] for row in matrix]
    for _ in range(sweeps):
        off = 0.0
        p = q = 0
        biggest = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                v = abs(a[i][j])
                off += a[i][j] * a[i][j]
                if v > biggest:
                    biggest, p, q = v, i, j
        if off < 1e-18 or biggest == 0.0:
            break
        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        theta = 0.5 * math.atan2(2.0 * apq, app - aqq)
        c, s = math.cos(theta), math.sin(theta)
        for k in range(n):
            akp, akq = a[k][p], a[k][q]
            a[k][p] = c * akp + s * akq
            a[k][q] = -s * akp + c * akq
        for k in range(n):
            apk, aqk = a[p][k], a[q][k]
            a[p][k] = c * apk + s * aqk
            a[q][k] = -s * apk + c * aqk
    return sorted((a[i][i] for i in range(n)), reverse=True)


def participation_ratio(spectrum: Sequence[float]) -> float:
    """(sum l)^2 / sum l^2 — the effective number of independent directions."""
    total = sum(spectrum)
    sq = sum(l * l for l in spectrum)
    if sq <= 0.0:
        raise CollinearityMisuse("a spectrum with no energy has no PR")
    return total * total / sq


def effective_number_of_bets(spectrum: Sequence[float],
                             weights: Optional[Sequence[float]] = None
                             ) -> float:
    """Meucci's ENB — exp(entropy of the principal-portfolio variance shares).

    With no weights the book is equal-weighted across the principal
    portfolios, which makes the shares the normalised eigenvalues: the
    quantity `mc_breadth_rulings.py` calls ENB. A zero share contributes
    nothing (0 log 0 = 0) rather than raising.
    """
    lam = [max(l, 0.0) for l in spectrum]
    if weights is not None:
        if len(weights) != len(lam):
            raise CollinearityMisuse("one weight per principal portfolio")
        lam = [l * w * w for l, w in zip(lam, weights)]
    total = sum(lam)
    if total <= 0.0:
        raise CollinearityMisuse("a book with no variance has no ENB")
    ent = 0.0
    for l in lam:
        p = l / total
        if p > _TOL:
            ent -= p * math.log(p)
    return math.exp(ent)


def equicorrelation_for(pr: float, n: int) -> Optional[float]:
    """The equicorrelated rho whose N-stream correlation matrix has this PR.

    Answers one question and only one: *if* the family set behaved as N
    equally correlated streams, what rho would reproduce the measured PR?
    Returned as None where no rho in [0, 1) does. This is a RESTATEMENT of
    the measured figure in another unit, never a claim that the real matrix
    is equicorrelated — it is not, and the clustered pair structure is why.
    """
    if n < 2:
        return None

    def pr_at(rho: float) -> float:
        top = 1.0 + (n - 1) * rho
        rest = 1.0 - rho
        sq = top * top + (n - 1) * rest * rest
        return (n * n) / sq

    lo, hi = 0.0, 1.0 - 1e-12
    if pr > pr_at(lo) or pr < pr_at(hi):
        return None
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if pr_at(mid) > pr:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --------------------------------------------------------------------------
# correlation over streams
# --------------------------------------------------------------------------
def _pearson(x: Sequence[float], y: Sequence[float]) -> float:
    n = len(x)
    mx = sum(x) / n
    my = sum(y) / n
    sx = math.sqrt(sum((v - mx) ** 2 for v in x))
    sy = math.sqrt(sum((v - my) ** 2 for v in y))
    if sx <= 0.0 or sy <= 0.0:
        return 0.0
    return sum((x[i] - mx) * (y[i] - my) for i in range(n)) / (sx * sy)


def correlation_matrix(streams: Mapping[str, Sequence[float]]
                       ) -> Tuple[List[str], List[List[float]], int]:
    """(names, correlation matrix, the common prefix length used).

    Streams are TRUNCATED to their shortest length, never padded: a padded
    stream's zeros are not observations and dilute every correlation it
    enters toward zero, which would read as diversification the set does
    not have.
    """
    names = sorted(streams)
    if len(names) < 2:
        raise CollinearityMisuse("collinearity needs at least two streams")
    length = min(len(streams[k]) for k in names)
    if length < 2:
        raise CollinearityMisuse("a stream shorter than two bars has no correlation")
    cols = [list(streams[k])[:length] for k in names]
    n = len(names)
    matrix = [[1.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            c = _pearson(cols[i], cols[j])
            matrix[i][j] = matrix[j][i] = c
    return names, matrix, length


# --------------------------------------------------------------------------
# the noise ceiling — what pure sampling would produce at this (N, T)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class NoiseCeiling:
    """PR of INDEPENDENT streams at the same (N, T). The ceiling, with its sd."""
    n_streams: int
    n_bars: int
    draws: int
    mean_pr: float
    sd_pr: float
    min_pr: float
    seed: int

    @property
    def floor(self) -> float:
        """The lowest PR pure noise produced in `draws` draws."""
        return self.min_pr


def noise_ceiling(n_streams: int, n_bars: int, seed: int,
                  draws: int = 40) -> NoiseCeiling:
    """Simulated PR for independent Gaussian streams at this (N, T).

    The purpose is the honest limit: at small T the sample spectrum is
    spread even with no true structure, so PR reads below N. A measured PR
    is evidence of real collinearity only in so far as it sits BELOW what
    this produces. Seeded by parameter; no clock, no string hash.
    """
    if draws < 2:
        raise CollinearityMisuse("a ceiling needs at least two draws")
    rng = random.Random(seed)
    prs: List[float] = []
    for _ in range(draws):
        streams = {f"s{i:02d}": [rng.gauss(0.0, 1.0) for _ in range(n_bars)]
                   for i in range(n_streams)}
        _names, matrix, _length = correlation_matrix(streams)
        prs.append(participation_ratio(eigenvalues(matrix)))
    m = sum(prs) / len(prs)
    var = sum((p - m) ** 2 for p in prs) / (len(prs) - 1)
    return NoiseCeiling(n_streams=n_streams, n_bars=n_bars, draws=draws,
                        mean_pr=m, sd_pr=math.sqrt(var), min_pr=min(prs),
                        seed=seed)


# --------------------------------------------------------------------------
# the measurement
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Breadth:
    """One instrument's effective breadth, with everything needed to re-run it."""
    label: str
    names: Tuple[str, ...]
    n_streams: int
    n_bars: int
    cost: float
    participation_ratio: float
    effective_number_of_bets: float
    top_eigenvalue_share: float
    spectrum: Tuple[float, ...]
    strongest_pairs: Tuple[Tuple[str, str, float], ...]
    equicorrelated_rho: Optional[float]

    def as_dict(self) -> dict:
        return {
            "label": self.label,
            "n_streams": self.n_streams,
            "n_bars": self.n_bars,
            "cost": self.cost,
            "participation_ratio": round(self.participation_ratio, 4),
            "effective_number_of_bets": round(self.effective_number_of_bets, 4),
            "top_eigenvalue_share": round(self.top_eigenvalue_share, 5),
            "equicorrelated_rho": (None if self.equicorrelated_rho is None
                                   else round(self.equicorrelated_rho, 4)),
            "spectrum": [round(l, 6) for l in self.spectrum],
            "names": list(self.names),
            "strongest_pairs": [[a, b, round(c, 4)]
                                for a, b, c in self.strongest_pairs],
        }


def measure(label: str, streams: Mapping[str, Sequence[float]],
            cost: float = 0.0, pairs: int = 3) -> Breadth:
    """Effective breadth of one instrument's family streams.

    `cost` is RECORDED, not applied — the caller builds the streams and
    states what cost went into them, so the record says which convention
    produced the figure instead of leaving a reader to assume.
    """
    names, matrix, length = correlation_matrix(streams)
    spectrum = eigenvalues(matrix)
    total = sum(spectrum)
    pr = participation_ratio(spectrum)
    enb = effective_number_of_bets(spectrum)
    n = len(names)
    ranked = sorted(((matrix[i][j], names[i], names[j])
                     for i in range(n) for j in range(i + 1, n)),
                    reverse=True)[:max(pairs, 0)]
    return Breadth(
        label=label, names=tuple(names), n_streams=n, n_bars=length,
        cost=cost, participation_ratio=pr, effective_number_of_bets=enb,
        top_eigenvalue_share=(spectrum[0] / total if total > 0 else 0.0),
        spectrum=tuple(spectrum),
        strongest_pairs=tuple((b, c, a) for a, b, c in ranked),
        equicorrelated_rho=equicorrelation_for(pr, n))


@dataclass(frozen=True)
class CollinearityVerdict:
    """Is the measured breadth evidence of structure, or of the window length?

    `state` is COLLINEAR only where the measured PR sits BELOW every PR pure
    sampling produced at the same (N, T) — `NoiseCeiling.min_pr`, not its
    mean, because the question is whether noise could have produced this
    reading at all. Otherwise INDISTINGUISHABLE, and the figure says nothing
    about the family set.

    **THE RULE'S SIZE IS CALIBRATED BY THE DRAW COUNT, AND MEASURED.** The
    minimum over K draws is the empirical 1/(K+1) quantile, so the nominal
    false-COLLINEAR rate is 1/(K+1); K=24 gives 4.0%, under the 0.05 the
    estate already rules for the permutation test (`research/pit_replay.py`:
    *"the level KC4 already rules (0.05, cited not chosen)"*). Chosen a
    priori on that arithmetic — and then checked rather than trusted.
    Measured 2026-10-08 over 200 fresh independent worlds per cell:

        draws= 9  T=  24  ->  9.5%     draws= 9  T=3300  -> 14.0%   (nominal 10.0%)
        draws=24  T=  24  ->  3.5%     draws=24  T=3300  ->  4.5%   (nominal  4.0%)
        draws=49  T=  24  ->  2.0%     draws=49  T=3300  ->  2.0%   (nominal  2.0%)

    The order statistic tracks at every K, and the one visible excursion is
    K=9 at the long window (14% against 10%), which is the small-K case this
    default avoids. Raising `draws` lowers the size; it is a dial with known
    arithmetic rather than a tuned constant.

    **WHY THE CEILING IS MEASURED AND NOT ASSUMED TO BE N.** At large T it is
    very near N and the distinction looks pedantic (measured: 15.93 at
    T=3300 against N=16). At small T it is not: an independent set at T=24
    reads far below 16 from sampling alone, and a reader comparing against N
    would call it collinear. Assuming the ceiling is N is the one error this
    record exists to make impossible, and the gate plants it.
    """
    label: str
    state: str
    participation_ratio: float
    ceiling_min: float
    ceiling_mean: float
    ceiling_sd: float
    n_bars: int

    @property
    def sd_below_ceiling(self) -> float:
        """How far below the noise mean, in the ceiling's own sd. Reported for
        scale; the STATE never turns on it, because a z-score on 40 draws of
        a bounded statistic is not a tail probability."""
        if self.ceiling_sd <= 0.0:
            return 0.0
        return (self.ceiling_mean - self.participation_ratio) / self.ceiling_sd

    def as_dict(self) -> dict:
        return {"label": self.label, "state": self.state,
                "participation_ratio": round(self.participation_ratio, 4),
                "ceiling_min": round(self.ceiling_min, 4),
                "ceiling_mean": round(self.ceiling_mean, 4),
                "ceiling_sd": round(self.ceiling_sd, 6),
                "sd_below_ceiling": round(self.sd_below_ceiling, 1),
                "n_bars": self.n_bars}


def verdict(b: Breadth, ceiling: NoiseCeiling) -> CollinearityVerdict:
    """COLLINEAR or INDISTINGUISHABLE, against the ceiling measured at the
    SAME (N, T). A ceiling measured at another shape is refused rather than
    compared — the whole point is that the band depends on the window."""
    if ceiling.n_streams != b.n_streams:
        raise CollinearityMisuse(
            f"the ceiling is for {ceiling.n_streams} streams, the measurement "
            f"for {b.n_streams}")
    if ceiling.n_bars != b.n_bars:
        raise CollinearityMisuse(
            f"the ceiling is for {ceiling.n_bars} bars, the measurement for "
            f"{b.n_bars}")
    state = ("COLLINEAR" if b.participation_ratio < ceiling.min_pr
             else "INDISTINGUISHABLE")
    return CollinearityVerdict(
        label=b.label, state=state,
        participation_ratio=b.participation_ratio,
        ceiling_min=ceiling.min_pr, ceiling_mean=ceiling.mean_pr,
        ceiling_sd=ceiling.sd_pr, n_bars=b.n_bars)


def scale_invariance_breach(streams: Mapping[str, Sequence[float]],
                            factor: float = 1000.0) -> Optional[float]:
    """The absolute PR change when one stream is rescaled, or None if the
    inputs cannot support the check.

    This is the DEFINING property that separates a correlation measurement
    from a covariance one, and it is exact rather than approximate: rescaling
    a stream leaves every correlation unchanged, so PR must not move at all.
    A covariance implementation moves by whole bets (measured on the gate's
    own independent world: 15.94 to 3.38).
    """
    names = sorted(streams)
    if len(names) < 2:
        return None
    before = measure("_", streams).participation_ratio
    bumped = dict(streams)
    bumped[names[0]] = [v * factor for v in streams[names[0]]]
    after = measure("_", bumped).participation_ratio
    return abs(after - before)


def bounds_hold(b: Breadth) -> List[str]:
    """What a breadth record violates, or [] — the only relation this module
    asserts between PR and ENB: both are diversification indices on the same
    spectrum and both lie in (0, N]. Anything stronger would be a claim the
    two statistics answer the same question, and they do not."""
    out: List[str] = []
    n = float(b.n_streams)
    for name, v in (("PR", b.participation_ratio),
                    ("ENB", b.effective_number_of_bets)):
        if not (0.0 < v <= n + 1e-6):
            out.append(f"{name}={v:.4f} is outside (0, {n:.0f}]")
    if not (0.0 <= b.top_eigenvalue_share <= 1.0 + 1e-9):
        out.append(f"top eigenvalue share {b.top_eigenvalue_share:.4f} is not a share")
    return out


def planted_streams(kind: str, n_streams: int, n_bars: int, seed: int,
                    clusters: Sequence[int] = (4, 3, 3, 2, 2, 2),
                    within: float = 0.85, across: float = 0.35,
                    hetero: bool = True, ragged: bool = False
                    ) -> Dict[str, List[float]]:
    """Worlds whose TRUE breadth is known, for the gate's invariants.

    `independent` — PR must read near N (bounded above by the noise ceiling).
    `one_factor`  — one common driver, PR must read near 1.
    `clustered`   — `clusters` blocks at `within`/`across`; the analytic PR of
                    the TRUE matrix is `analytic_clustered_pr`, and the sample
                    must land on it. This is the world shape
                    `scripts/mc_breadth_rulings.py` assumes, measured here
                    rather than asserted.

    TWO PROPERTIES OF THE REAL STREAMS ARE REPRODUCED ON PURPOSE, because
    each one is what a plausible implementation error trips over:

    * `hetero` — the per-stream scale spans two orders of magnitude, as the
      estate's own families do (`seasonality` turns over 0.0483 a bar against
      `ma_crossover`'s 0.0054, so their return scales are nothing alike).
      A correlation matrix is scale-invariant and a COVARIANCE matrix is not,
      so a measurement that forgets to normalise reads the high-variance
      streams as the whole book. Homoscedastic worlds cannot tell the two
      apart, which is why the gate would pass a covariance implementation
      without this.
    * `ragged` — streams END at different bars, as a family whose series
      stops early does. Every stream starts at the same bar (the estate's
      `run_specifications.single_returns` emits from one global WARMUP), so
      the common PREFIX is the aligned overlap and truncating to it is
      correct; padding the short ones to the longest length dilutes every
      correlation they enter toward zero and reads as diversification. A
      square world cannot tell those two apart either.
    """
    rng = random.Random(seed)
    scales = [1.0] * n_streams
    if hetero:
        scales = [10.0 ** (-1.0 + 2.0 * (i / max(n_streams - 1, 1)))
                  for i in range(n_streams)]
    out: Dict[str, List[float]] = {}
    if kind == "independent":
        for i in range(n_streams):
            out[f"f{i:02d}"] = [scales[i] * rng.gauss(0.0, 1.0)
                                for _ in range(n_bars)]
    elif kind == "one_factor":
        common = [rng.gauss(0.0, 1.0) for _ in range(n_bars)]
        for i in range(n_streams):
            out[f"f{i:02d}"] = [
                scales[i] * (0.999 * common[t] + 0.0447 * rng.gauss(0.0, 1.0))
                for t in range(n_bars)]
    elif kind == "clustered":
        if sum(clusters) != n_streams:
            raise CollinearityMisuse(
                f"clusters sum to {sum(clusters)}, not {n_streams}")
        market = [rng.gauss(0.0, 1.0) for _ in range(n_bars)]
        a = math.sqrt(across)
        b = math.sqrt(max(within - across, 0.0))
        c = math.sqrt(max(1.0 - within, 0.0))
        idx = 0
        for _k, size in enumerate(clusters):
            theme = [rng.gauss(0.0, 1.0) for _ in range(n_bars)]
            for _ in range(size):
                out[f"f{idx:02d}"] = [
                    scales[idx] * (a * market[t] + b * theme[t]
                                   + c * rng.gauss(0.0, 1.0))
                    for t in range(n_bars)]
                idx += 1
    else:
        raise CollinearityMisuse(f"no planted world named {kind!r}")
    if ragged:
        # every fourth stream ends early, the way a family whose series
        # stopped does. Heads stay aligned; the common prefix is the overlap.
        cut = max(n_bars - max(250, n_bars // 8), 2)
        for i, name in enumerate(sorted(out)):
            if i % 4 == 3:
                out[name] = out[name][:cut]
    return out


def analytic_clustered_pr(clusters: Sequence[int], within: float,
                          across: float) -> float:
    """PR of the TRUE correlation matrix of a clustered world — closed form,
    so the gate compares the sample against arithmetic rather than against
    another simulation."""
    n = sum(clusters)
    if n < 2:
        raise CollinearityMisuse("a clustered world needs at least two streams")
    sq = 0.0
    for i, size_i in enumerate(clusters):
        for j, size_j in enumerate(clusters):
            rho = (within if i == j else across)
            if i == j:
                sq += size_i * 1.0
                sq += size_i * (size_i - 1) * rho * rho
            else:
                sq += size_i * size_j * rho * rho
    return (n * n) / sq
