"""The BUCKET VERDICT — whether a passing bucket's edge is bucket-wide, carried
by a part, or carried by one name (CL-75), and what the verdict may nominate.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault CL-75: *"No bucket verdict
exists — the fabric hands creation buckets, creation judges their members as
cells, and no statistic says whether a passing bucket's edge is bucket-wide,
shared by half, or carried by one instrument."* What the estate does in its
absence: a bucket arrives, is split into cells, and each cell is judged on its
own (addendum 459: 1 of 108 member cells passed, while both planted premium
buckets passed as baskets). The nearest existing reading, "any member passes",
says yes to 98-100% of buckets of every kind, null ones included (addendum
461). Nothing under `research/` or `testing/` takes a member return matrix.

**What this does that no check asked for (R3).** It is a function of the
member return matrix and NOTHING else, so one implementation serves the bucket
judge, the fabric's presence recut and the health estate (CL-75's own
"modular by construction"). And it NAMES what a verdict may nominate, read
from the ruled route table (`creation_route`), so a verdict is never an
implied promotion.

THE VERDICT RULE (CL-75's row, item (v), as built)
==================================================
  1. BASKET DOORS on the equal-weight basket: PSR >= 0.95 at 0 AND MinTRL <= n
     (Bailey & Lopez de Prado; the hold route's doors, addenda 459 / 461).
     Fail -> NO_EDGE. Nothing is nominated.
  2. LOO RATIO: SR(basket without its top-mean member) / SR(basket) < LOO_BAR
     -> SINGLE_NAME. Nominates THAT member's hold (route `bucket-verdict`),
     carrying the single-name retention caveat measured in MC-2 (R-E).
  3. EQUAL MEANS: the members' means differ (p < 0.05) -> MIXED. Nominates
     nothing: no ruled route takes "part of a bucket". Member attribution is
     printed.
  4. Otherwise BUCKET_WIDE: nominates the equal-weight basket hold (route
     `bucket-verdict`).
  A leg that cannot be measured is UNMEASURED and the verdict is UNMEASURED —
  never a default to BUCKET_WIDE (CL-75 item (vi): "never 'any member
  passes'").

Retired by name (addendum 461): the LOO DOOR (16-53% false on bucket-wide
baskets) and "any member passes" (98-100% on everything).

THE EQUAL-MEANS LEG, AND WHY TWO TESTS
======================================
Hotelling's T^2 on the N-1 member differences (Hotelling 1931; the GRS form,
Gibbons-Ross-Shanken 1989) is exact under iid normality and needs n > N; its
F(N-1, n-N+1) has n-N+1 denominator degrees of freedom. The LIVE P-R33 cut
(`data/prospecting/bucket_cut_v1.json`, 2026-10-01) holds a 184-member bucket,
and the loop's holdouts are hundreds of bars, so Hotelling is degenerate or
undefined exactly where the estate needs it. The DISPERSION test is a
null-imposing circular block bootstrap of the studentised dispersion of member
means (members recentred to the grand mean, resampled JOINTLY in time, so
cross-member dependence and serial dependence are kept), defined at any N and
n. Which test the verdict reads is `EQUAL_MEANS_TEST`, set by the
pre-registered rule R-A from MC-1 (`scripts/mc_f15_premium_bucket_route.py`).

READINGS (never a gate)
=======================
`enb`: Meucci 2009's effective number of bets of the equal-weight basket —
exp(entropy) of its variance shares over the members' principal portfolios,
computed by `family_collinearity.effective_number_of_bets` (called, not
reimplemented). The UNCONDITIONAL form: Meucci's conditional form (budget as
conditioning factor, his Appendix A.4) is not built — stated. `positive`: the
members whose own mean is positive (Grinold 1989 breadth, crude count).
`shares`: each member's share of the basket mean.

DETERMINISM: the bootstrap takes a caller-supplied seed; no clock, no global
RNG.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from adaptive_apex.research import creation_route
from adaptive_apex.research.deflated_sharpe import (DeflatedSharpeMisuse,
                                                    minimum_track_record_length,
                                                    probabilistic_sharpe)

VERSION = "bucket-verdict-1"          # 2026-10-26, F15 (CL-75)

#: R1 — CL-75's own bar, stated a priori on the row as "the rest carry at
#: least half"; measured by addendum 461 (96% of single-name buckets caught,
#: 0% false on bucket-wide at N 6) and re-measured across N by MC-1's rule R-B.
#: NOT in addendum 533 R4's words: self-resolved provisional R-F15-1.
LOO_BAR = 0.5
#: R1 — the estate's significance level for a door (KC4's, R-CL-15's).
EQUAL_MEANS_ALPHA = 0.05
#: R1 — the basket doors (the hold route's, addenda 459 / 461).
PSR_BAR = 0.95
#: R1 — chosen a priori in the pre-registration: below 30 denominator degrees
#: of freedom Hotelling's tail is dominated by covariance estimation error.
HOTELLING_MIN_DF = 30
#: R1 — 461's block (20 bars) and draw count (199), carried unchanged.
DISPERSION_BLOCK = 20
DISPERSION_DRAWS = 199

HOTELLING = "hotelling"
DISPERSION = "dispersion"
#: Set by MC-1's rule R-A (run 1): the dispersion bootstrap missed R-A twice
#: (N 40 / n 250 HALF power 0.41 against Hotelling's 0.63; N 40 / n 750 WIDE
#: flags 0.09 > 0.07), so Hotelling stands where defined and the dispersion
#: test is read only where Hotelling is undefined.
EQUAL_MEANS_TEST = HOTELLING
#: R1 - the verdict's DOMAIN (pre-registration amendment 2): at 250 bars a
#: single-name bucket read SINGLE_NAME in 44-52% (run 1, every miss into
#: MIXED); 750 is the smallest grid point where R-C held. Below it every
#: verdict reads UNMEASURED and nominates nothing.
MIN_BARS = 750

NO_EDGE = "NO_EDGE"
SINGLE_NAME = "SINGLE_NAME"
MIXED = "MIXED"
BUCKET_WIDE = "BUCKET_WIDE"
UNMEASURED = "UNMEASURED"
VERDICTS = (NO_EDGE, SINGLE_NAME, MIXED, BUCKET_WIDE, UNMEASURED)

#: What each verdict may nominate, and by which route. Read from the ruled
#: table: `bucket-verdict` is OPEN (addendum 533 R4).
NOMINATE_MEMBER = "member-hold"
NOMINATE_BASKET = "basket-hold"
NOMINATION = {SINGLE_NAME: NOMINATE_MEMBER, BUCKET_WIDE: NOMINATE_BASKET}


class BucketVerdictMisuse(Exception):
    """The matrix cannot carry a verdict (shape, length, members)."""


@dataclass(frozen=True)
class Nomination:
    route: str
    kind: str
    members: Tuple[str, ...]
    caveat: str = ""


@dataclass(frozen=True)
class BucketReading:
    verdict: str
    version: str
    members: Tuple[str, ...]
    n_bars: int
    basket_sharpe: float
    basket_psr: Optional[float]
    basket_mintrl: Optional[float]
    basket_passed: bool
    loo_ratio: Optional[float]
    loo_member: Optional[str]
    equal_means_test: str
    equal_means_p: Optional[float]
    readings: Dict[str, object] = field(default_factory=dict)
    nomination: Optional[Nomination] = None
    reason: str = ""


# ---------------------------------------------------------------- basics

def _sr(x: np.ndarray) -> float:
    sd = float(x.std(ddof=1))
    return float(x.mean()) / sd if sd > 0 else 0.0


def _moments(x: np.ndarray) -> Tuple[float, float]:
    sd = float(x.std())
    if sd == 0:
        return 0.0, 3.0
    z = (x - x.mean()) / sd
    return float((z ** 3).mean()), float((z ** 4).mean())


def _matrix(returns) -> np.ndarray:
    R = np.asarray(returns, dtype=float)
    if R.ndim != 2:
        raise BucketVerdictMisuse("a member return matrix is N members x n bars")
    if R.shape[0] < 2:
        raise BucketVerdictMisuse(
            f"{R.shape[0]} member(s): a bucket of one has no concentration "
            "question — it is a cell")
    if R.shape[1] < 30:
        raise BucketVerdictMisuse(
            f"{R.shape[1]} bars: the basket doors' moments are not estimable")
    if not np.all(np.isfinite(R)):
        raise BucketVerdictMisuse("a non-finite return in the member matrix")
    return R


def basket_doors(basket: Sequence[float]) -> Tuple[bool, float, Optional[float], Optional[float]]:
    """(passed, sharpe, psr, mintrl) of one return stream at threshold 0.

    `passed` is the HOLD NOMINATOR's answer (`hold_route.nominate_hold`, the
    arm rule R-D selected), so a basket and a single instrument are screened
    by one rule (pre-registration amendment 2: the plain doors passed null
    baskets in 8-9% of runs). PSR and MinTRL are returned as readings."""
    from adaptive_apex.research.hold_route import nominate_hold
    x = np.asarray(basket, dtype=float)
    sr = _sr(x)
    sk, ku = _moments(x)
    try:
        psr = probabilistic_sharpe(sharpe=sr, threshold=0.0, observations=len(x),
                                   skewness=sk, kurtosis=ku)
    except DeflatedSharpeMisuse:
        return False, sr, None, None
    if sr <= 0:
        return False, sr, psr, None
    try:
        mintrl = minimum_track_record_length(sharpe=sr, threshold=0.0,
                                             skewness=sk, kurtosis=ku)
    except DeflatedSharpeMisuse:
        return False, sr, psr, None
    return bool(nominate_hold(x)[0]), sr, psr, mintrl


def loo_ratio(R) -> Tuple[float, int]:
    """SR(basket without the top-mean member) / SR(basket). The member left
    out is chosen BY THE STATISTIC (the largest mean); a random member is the
    plant that must fail (461: 23% power)."""
    R = np.asarray(R, dtype=float)
    full = _sr(R.mean(0))
    top = int(np.argmax(R.mean(1)))
    rest = _sr(np.delete(R, top, axis=0).mean(0))
    return ((rest / full) if full > 0 else float("nan")), top


def _f_sf(f: float, d1: float, d2: float) -> float:
    """Survival function of F(d1, d2) via the regularised incomplete beta."""
    if not (f > 0):
        return 1.0
    x = d2 / (d2 + d1 * f)
    return _betainc(d2 / 2.0, d1 / 2.0, x)


def _betainc(a: float, b: float, x: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1 - x) / b


def _betacf(a: float, b: float, x: float, maxit: int = 300, eps: float = 3e-14) -> float:
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def hotelling_p(R) -> Optional[float]:
    """H0: every member mean equal. T^2 on the N-1 member-minus-last
    differences, F(N-1, n-N+1) (Hotelling 1931). None where it is undefined:
    n - N + 1 < HOTELLING_MIN_DF, or a singular difference covariance."""
    R = np.asarray(R, dtype=float)
    N, n = R.shape
    q = n - N + 1
    if q < HOTELLING_MIN_DF:
        return None
    D = (R[:-1] - R[-1][None, :]).T
    d = D.mean(0)
    S = np.cov(D, rowvar=False, ddof=1)
    if S.ndim == 0:
        S = S.reshape(1, 1)
    try:
        t2 = n * float(d @ np.linalg.solve(S, d))
    except np.linalg.LinAlgError:
        return None
    p_ = N - 1
    return _f_sf(t2 * q / (p_ * (n - 1)), p_, q)


def _block_sums(X: np.ndarray, block: int) -> np.ndarray:
    """Circular block sums: S[:, s] = sum of X[:, s .. s+block-1] (mod n)."""
    n = X.shape[1]
    ext = np.concatenate([X, X[:, :block - 1]], axis=1)
    cs = np.concatenate([np.zeros((X.shape[0], 1)), np.cumsum(ext, axis=1)], axis=1)
    return cs[:, block:block + n] - cs[:, :n]


def _dispersion(means: np.ndarray, var: np.ndarray) -> float:
    return float((((means - means.mean()) ** 2) / var).sum())


def dispersion_p(R, *, seed: int, block: int = DISPERSION_BLOCK,
                 draws: int = DISPERSION_DRAWS) -> Optional[float]:
    """H0: every member mean equal. The studentised dispersion of member
    means, D = sum_i (m_i - mbar)^2 / v_i, against a NULL-IMPOSING circular
    block bootstrap: members recentred to the grand mean, bars resampled in
    blocks JOINTLY across members (dependence kept). p = (1 + #{D* >= D}) /
    (1 + draws). None where a member has no variance."""
    R = np.asarray(R, dtype=float)
    N, n = R.shape
    var = R.var(axis=1, ddof=1)
    if np.any(var <= 0):
        return None
    m = R.mean(1)
    d0 = _dispersion(m, var)
    X = R - m[:, None] + m.mean()                  # H0 imposed
    S = _block_sums(X, block)
    k = int(math.ceil(n / block))
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(draws):
        starts = rng.integers(0, n, size=k)
        mb = S[:, starts].sum(1) / (k * block)
        # the variance of each member is read from the ORIGINAL series: the
        # studentisation is a fixed scale, and the bootstrap carries the mean.
        if _dispersion(mb, var) >= d0:
            hits += 1
    return (1 + hits) / (1 + draws)


def equal_means_p(R, *, seed: int, test: str = None) -> Tuple[str, Optional[float]]:
    test = test or EQUAL_MEANS_TEST
    if test == HOTELLING:
        p = hotelling_p(R)
        if p is not None:
            return HOTELLING, p
        return DISPERSION, dispersion_p(R, seed=seed)
    if test == DISPERSION:
        return DISPERSION, dispersion_p(R, seed=seed)
    raise BucketVerdictMisuse(f"equal-means test {test!r} is not one of "
                              f"{(HOTELLING, DISPERSION)}")


def enb(R) -> Optional[float]:
    """Meucci 2009's effective number of bets of the equal-weight basket, by
    the estate's own function (unconditional form — stated)."""
    from adaptive_apex.research.family_collinearity import (
        CollinearityMisuse, effective_number_of_bets)
    R = np.asarray(R, dtype=float)
    C = np.cov(R, ddof=1)
    lam, E = np.linalg.eigh(C)
    w = np.full(R.shape[0], 1.0 / R.shape[0])
    try:
        return float(effective_number_of_bets(list(lam), weights=list(E.T @ w)))
    except CollinearityMisuse:
        return None


# ---------------------------------------------------------------- verdict

def read(returns, members: Sequence[str], *, seed: int,
         loo_bar: float = None, test: str = None,
         single_name_caveat: str = "") -> BucketReading:
    """The verdict on one bucket's member return matrix (N x n, aligned bars).

    `members` names the rows. `seed` threads the bootstrap. Never reads a
    clock, a store or a global."""
    R = _matrix(returns)
    names = tuple(str(m) for m in members)
    if len(names) != R.shape[0] or len(set(names)) != len(names):
        raise BucketVerdictMisuse("one distinct member name per matrix row")
    bar = LOO_BAR if loo_bar is None else float(loo_bar)
    if R.shape[1] < MIN_BARS:
        return BucketReading(
            verdict=UNMEASURED, version=VERSION, members=names, n_bars=R.shape[1],
            basket_sharpe=_sr(R.mean(0)), basket_psr=None, basket_mintrl=None,
            basket_passed=False, loo_ratio=None, loo_member=None,
            equal_means_test=test or EQUAL_MEANS_TEST, equal_means_p=None,
            reason=(f"{R.shape[1]} bars is below the verdict's domain of "
                    f"{MIN_BARS}: a single-name bucket is not told apart there"))
    basket = R.mean(0)
    passed, sr, psr, mintrl = basket_doors(basket)
    means = R.mean(1)
    tot = float(means.sum())
    readings = {
        "enb": enb(R),
        "positive_members": int((means > 0).sum()),
        "shares": ({names[i]: float(means[i] / tot) for i in range(len(names))}
                   if tot != 0 else {}),
    }
    common = dict(version=VERSION, members=names, n_bars=R.shape[1],
                  basket_sharpe=sr, basket_psr=psr, basket_mintrl=mintrl,
                  basket_passed=passed, readings=readings)
    if not passed:
        return BucketReading(verdict=NO_EDGE, loo_ratio=None, loo_member=None,
                             equal_means_test=test or EQUAL_MEANS_TEST,
                             equal_means_p=None,
                             reason="the equal-weight basket fails its doors "
                                    "(PSR >= 0.95 at 0 and MinTRL <= n)",
                             **common)
    ratio, top = loo_ratio(R)
    tname, p = equal_means_p(R, seed=seed, test=test)
    if np.isfinite(ratio) and ratio < bar:
        nom = Nomination(route=creation_route.BUCKET_VERDICT,
                         kind=NOMINATE_MEMBER, members=(names[top],),
                         caveat=single_name_caveat)
        return BucketReading(verdict=SINGLE_NAME, loo_ratio=ratio,
                             loo_member=names[top], equal_means_test=tname,
                             equal_means_p=p, nomination=nom,
                             reason=(f"without {names[top]} the basket keeps "
                                     f"{ratio:.2f} of its Sharpe (< {bar})"),
                             **common)
    if p is None:
        return BucketReading(verdict=UNMEASURED, loo_ratio=ratio,
                             loo_member=names[top], equal_means_test=tname,
                             equal_means_p=None,
                             reason="the equal-means leg is undefined on this "
                                    "matrix; a verdict is never defaulted to "
                                    "bucket-wide", **common)
    if p < EQUAL_MEANS_ALPHA:
        return BucketReading(verdict=MIXED, loo_ratio=ratio,
                             loo_member=names[top], equal_means_test=tname,
                             equal_means_p=p,
                             reason=(f"member means differ ({tname} p={p:.3f}); "
                                     "no ruled route takes part of a bucket"),
                             **common)
    nom = Nomination(route=creation_route.BUCKET_VERDICT, kind=NOMINATE_BASKET,
                     members=names)
    return BucketReading(verdict=BUCKET_WIDE, loo_ratio=ratio,
                         loo_member=names[top], equal_means_test=tname,
                         equal_means_p=p, nomination=nom,
                         reason=(f"basket passes, LOO {ratio:.2f} >= {bar}, "
                                 f"member means indistinguishable ({tname} "
                                 f"p={p:.3f})"), **common)
