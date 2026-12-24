"""Performance resampling: an interval on the Sharpe and the mean, the trade
ORDER's drawdown distribution, and how far a seeded p-value can move
(F302 / CL-1307, CL-1308, CL-1309).

THE GAPS, NAMED BEFORE THE BUILD (R3)
=====================================
* **CL-1307.** A judged strategy carried POINT estimates only. The estate
  bootstraps to TEST (KC4's SPA, `hansen_spa`) and to size a drawdown
  (`monte_carlo.path_risk`, whose door is retired), and nothing put an interval
  around the selected strategy's Sharpe or mean return. The forward stage then
  judged against a figure whose uncertainty was never written down.
* **CL-1308.** Nothing resampled a strategy's own TRADES. `path_risk`
  resamples bar returns (blocks of days, most of them flat for a rule that is
  out of the market), so for a strategy with few trades the risk a forward
  stage should expect was read from one realised ordering of them.
* **CL-1309.** Every gating p-value is computed on ONE fixed seed, and only
  same-seed determinism is checked. A p from B resamples is itself an estimate
  with a binomial Monte Carlo error; a verdict inside that error of its line
  could have come out the other way on another seed, and nothing said so.

WHAT EACH PIECE DOES, AND WHAT IT DOES NOT
==========================================
Every reading here is a RECORD. Nothing in this module decides a verdict: a
threshold on an interval width, a ruin probability or a flip fraction would be
a governance figure, and this build sets none (the register rows' own words:
*"a ruling only if it is made to decide a verdict"*).

1. `sharpe_interval` - Ledoit & Wolf (2008, J. Empirical Finance 15:850-859;
   read in full, grade A): the studentised circular block bootstrap of their
   section 3.2.2, adapted to ONE Sharpe ratio as their section 3.2 says is
   "straightforward". The ratio is a smooth function of (mean, uncentred second
   moment); its standard error is the delta method over a block (batch-means)
   estimate of the long-run covariance, computed the SAME way on the original
   series and on each bootstrap series, so the studentised statistic is a
   pivot in both worlds (their eq. 6-8; their footnote 9 is the b = 1 case).
   The symmetric interval is their eq. 7. **Two stated departures:** (i) the
   original series' standard error uses the same non-overlapping batch means as
   the bootstrap world, not their prewhitened QS kernel; (ii) the block is
   T^(1/3) chosen a priori (the Politis-White rate `monte_carlo.DEFAULT_BLOCK`
   already cites), not their calibration Algorithm 3.1, which costs K >= 1,000
   pseudo-series times the resamples and is NOT RUN. The iid delta-method
   interval with skew and kurtosis (Mertens 2002 / Opdyke 2007, as
   `deflated_sharpe` already uses the same moments) is recorded beside it as
   `iid_*`, because Ledoit & Wolf's Table 1 shows exactly where it is liberal
   (fat tails, autocorrelation); a reader sees both.
2. `trade_sequence_risk` - resample the CLOSED-TRADE list. Two schemes, both
   recorded: a PERMUTATION (every trade used once; terminal wealth is fixed, so
   the spread is order alone - the question CL-1308 asks) and a BOOTSTRAP with
   replacement (composition too, so P(loss) is defined). Exact enumeration of
   all orders when n! is no more than the paths asked for. **The assumption is
   that trades are exchangeable**, and it is the one the literature attacks
   (shuffling destroys streaks of losers, the clustering a drawdown is made
   of - the same objection `monte_carlo` raises against iid bars). So the
   record carries its own check: the lag-1 autocorrelation of the trade returns
   and a Wald-Wolfowitz runs test on win/loss signs. A small runs p says the
   order the trades came in is NOT exchangeable and the shuffled distribution
   understates clustering; it is recorded, never used to refuse.
3. `mc_p_band` and `seed_stability` - the Monte Carlo error of a p-value,
   sqrt(p(1 - p) / B), and whether the line sits inside `BAND_Z` of it
   (`straddles`). Only a straddling p is worth rerunning: `seed_stability`
   reruns the caller's own test on `rerun_seeds(base, k)` and records every p
   and whether the verdict FLIPS. **The binomial band is a FLOOR, not the
   error, for any test whose statistic is itself estimated from the draws**:
   Hansen's SPA estimates omega from the same bootstrap (`hansen_spa.py`
   spa_test), and the gate measured its p's seed spread at 1.34x and 1.35x
   the binomial se at p near 0.05 (G3(a), both seeds, B 10,000). Such a
   caller passes `always=True` and reads the reruns, not the band. **The fixed-seed verdict STANDS.** A rerun
   that could replace it would be seed shopping (Picard 2021 shows the spread
   of outcomes a seed search buys); this module never returns a "best" seed.

DETERMINISM
===========
Seeded throughout (`numpy.random.default_rng(seed)` for the bootstrap,
`random.Random(seed)` for the trade orders). No clock. Same inputs and seed,
same record.
"""
from __future__ import annotations

import itertools
import math
import random
from dataclasses import asdict, dataclass, field
from typing import Callable, Optional, Sequence

import numpy as np

#: R1 - chosen a priori: the conventional two-sided 95% level. A RECORD; no
#: verdict reads the bounds.
INTERVAL_LEVEL = 0.95
#: R1 - primary source cited: Ledoit & Wolf (2008) section 4 compute every
#: bootstrap p from M = 499 resamples and their section 3.2 asks for "as large
#: as possible"; 1,999 puts the 95% quantile on an integer order statistic
#: ((M + 1) * 0.95 = 1,900) at four times their count. Chosen a priori within
#: that guidance.
INTERVAL_RESAMPLES = 1_999
#: R1 - chosen a priori to match the hold route's own floor (`hold_route`
#: refuses fewer than 30 held bars); below it the batch-means covariance rests
#: on too few blocks.
MIN_OBSERVATIONS = 30
#: R1 - estate figure reused: `monte_carlo.path_risk`'s default ruin floor.
RUIN_THRESHOLD = 0.30
#: R1 - estate figure reused: `monte_carlo.DEFAULT_PATHS`.
TRADE_PATHS = 10_000
#: R1 - SPLIT basis. The ERROR is sourced: B^(1/2)(p_B - p) ~ N(0, p(1 - p))
#: conditional on the data (Davidson & MacKinnon 2000 s5, read in full;
#: Andrews & Buchinsky CFDP 1141R eq. 5.39). The BAND WIDTH is chosen a
#: priori: no source read gives a band rule (Gandy 2009's epsilon and D&M's
#: beta bound a flip probability, not a band on p), so the conventional
#: two-sided 95% normal quantile is used and named as a choice.
BAND_Z = 1.959963984540054
#: R1 - chosen a priori: four reruns cost four tests, and only on a straddling
#: p; enough to see a flip, never enough to search for a seed.
RERUN_SEEDS = 4
#: R1 - chosen a priori: a prime stride keeps rerun seeds distinct from the
#: estate's date-shaped seeds (20260830, 20260821) and from each other.
SEED_STRIDE = 7_919


class ResamplingMisuse(Exception):
    """A reading was asked for that cannot be answered honestly."""


# ---------------------------------------------------------------- CL-1307
@dataclass(frozen=True)
class SharpeInterval:
    """A per-bar Sharpe and mean, each with a 95% interval (a RECORD)."""

    n: int
    level: float
    block: int
    blocks: int
    resamples: int
    seed: int
    sharpe: float
    sharpe_lo: float
    sharpe_hi: float
    mean: float
    mean_lo: float
    mean_hi: float
    iid_sharpe_lo: float
    iid_sharpe_hi: float
    degenerate_resamples: int
    bars_per_year: Optional[float] = None
    method: str = ("studentised circular block bootstrap (Ledoit & Wolf 2008 "
                   "s3.2.2, one ratio); block T^(1/3) a priori, calibration "
                   "not run; batch-means SE in both worlds")
    gates: bool = False

    @property
    def annualised(self) -> Optional[dict]:
        """sqrt-time scaling of the per-bar figures; Lo (2002) shows it is
        biased under autocorrelation, so the per-bar figures are the record."""
        if not self.bars_per_year:
            return None
        k = math.sqrt(self.bars_per_year)
        return {"sharpe": self.sharpe * k, "sharpe_lo": self.sharpe_lo * k,
                "sharpe_hi": self.sharpe_hi * k,
                "basis": "per-bar x sqrt(bars_per_year); iid scaling"}

    def as_record(self) -> dict:
        d = asdict(self)
        d["annualised"] = self.annualised
        return d


def _sharpe_grad(m: float, g: float) -> tuple:
    v = g - m * m
    return (g / v ** 1.5, -0.5 * m / v ** 1.5)


def _batch_cov(x: np.ndarray, b: int) -> np.ndarray:
    """Long-run covariance of (x, x^2) from non-overlapping batch means.

    Ledoit & Wolf's bootstrap-world estimator (their s3.2.2 with footnote 9):
    l = floor(n / b) blocks, f_j = sqrt(b) * (block mean - overall mean)."""
    l = len(x) // b
    y = np.stack([x[: l * b], x[: l * b] ** 2], axis=1)
    centred = y - y.mean(axis=0)
    f = centred.reshape(l, b, 2).sum(axis=1) / math.sqrt(b)
    return (f.T @ f) / l


def _sr_and_se(x: np.ndarray, b: int) -> tuple:
    m = float(x.mean())
    g = float((x * x).mean())
    v = g - m * m
    if not v > 0:
        return None
    sr = m / math.sqrt(v)
    psi = _batch_cov(x, b)
    grad = np.array(_sharpe_grad(m, g))
    var = float(grad @ psi @ grad) / len(x)
    var_mean = float(psi[0, 0]) / len(x)
    if not var > 0 or not var_mean > 0:
        return None
    return sr, math.sqrt(var), m, math.sqrt(var_mean)


def _moments(x: np.ndarray) -> tuple:
    m = x.mean()
    s = x.std(ddof=0)
    if s == 0:
        return 0.0, 3.0
    z = (x - m) / s
    return float((z ** 3).mean()), float((z ** 4).mean())


def sharpe_interval(returns: Sequence[float], *, seed: int,
                    level: float = INTERVAL_LEVEL,
                    resamples: int = INTERVAL_RESAMPLES,
                    block: Optional[int] = None,
                    bars_per_year: Optional[float] = None) -> SharpeInterval:
    """The Sharpe and mean of `returns`, each with a symmetric studentised
    block-bootstrap interval. Per-bar, in the returns' own unit."""
    x = np.asarray([float(r) for r in returns], dtype=float)
    n = len(x)
    if n < MIN_OBSERVATIONS:
        raise ResamplingMisuse(
            f"{n} returns is too few for an interval (minimum "
            f"{MIN_OBSERVATIONS}); the batch-means covariance would rest on "
            "a handful of blocks")
    if not np.all(np.isfinite(x)):
        raise ResamplingMisuse("a return is not finite")
    if not 0 < level < 1:
        raise ResamplingMisuse(f"level {level} is not a probability")
    b = int(block) if block else max(1, int(round(n ** (1.0 / 3.0))))
    l = n // b
    if l < 2:
        raise ResamplingMisuse(f"block {b} leaves {l} block(s) of {n} returns")
    base = _sr_and_se(x, b)
    if base is None:
        raise ResamplingMisuse("the returns have no variance; a Sharpe ratio "
                               "is undefined")
    sr, se, m, se_m = base
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, size=(resamples, l))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]) % n
    samples = x[idx.reshape(resamples, l * b)]
    d_sr, d_m, bad = [], [], 0
    for s in samples:
        got = _sr_and_se(s, b)
        if got is None:
            bad += 1
            continue
        sr_s, se_s, m_s, se_ms = got
        d_sr.append(abs(sr_s - sr) / se_s)
        d_m.append(abs(m_s - m) / se_ms)
    if bad > resamples // 10:
        raise ResamplingMisuse(
            f"{bad} of {resamples} resamples had no variance; the interval "
            "would rest on the rest only")
    k = min(len(d_sr) - 1, max(0, int(math.ceil((len(d_sr) + 1) * level)) - 1))
    z_sr = float(np.sort(d_sr)[k])
    z_m = float(np.sort(d_m)[k])
    sk, ku = _moments(x)
    iid_var = max((1.0 - sk * sr + (ku - 1.0) / 4.0 * sr * sr) / (n - 1), 0.0)
    z_n = _normal_quantile(0.5 + level / 2.0)
    return SharpeInterval(
        n=n, level=level, block=b, blocks=l, resamples=resamples, seed=seed,
        sharpe=sr, sharpe_lo=sr - z_sr * se, sharpe_hi=sr + z_sr * se,
        mean=m, mean_lo=m - z_m * se_m, mean_hi=m + z_m * se_m,
        iid_sharpe_lo=sr - z_n * math.sqrt(iid_var),
        iid_sharpe_hi=sr + z_n * math.sqrt(iid_var),
        degenerate_resamples=bad, bars_per_year=bars_per_year)


def _normal_quantile(p: float) -> float:
    from statistics import NormalDist
    return NormalDist().inv_cdf(p)


# ---------------------------------------------------------------- CL-1308
@dataclass(frozen=True)
class TradeSequenceRisk:
    """The drawdown the same trades could have produced in another order."""

    n_trades: int
    paths: int
    exact: bool
    seed: int
    ruin_threshold: float
    returns_kind: str
    realised_max_drawdown: float
    realised_terminal: float
    #: permutation: each trade once, order only
    perm_maxdd_p50: float
    perm_maxdd_p95: float
    perm_maxdd_p99: float
    #: fraction of orderings no worse than the realised one; LOW = lucky
    realised_maxdd_percentile: float
    perm_prob_ruin: float
    #: bootstrap with replacement: composition as well as order
    boot_maxdd_p50: float
    boot_maxdd_p95: float
    boot_maxdd_p99: float
    boot_prob_ruin: float
    boot_prob_loss: float
    boot_terminal_p05: float
    boot_terminal_p50: float
    #: the exchangeability check the shuffle assumes (recorded, never refuses)
    lag1_autocorrelation: Optional[float]
    runs_p_value: Optional[float]
    assumption: str = ("trades are exchangeable and do not overlap in time; "
                       "a small runs_p_value says the realised order was not")
    gates: bool = False

    def as_record(self) -> dict:
        return asdict(self)


def _dd_and_terminal(logs: Sequence[float]) -> tuple:
    lvl, peak, dd = 0.0, 0.0, 0.0
    for r in logs:
        lvl += r
        if lvl > peak:
            peak = lvl
        d = 1.0 - math.exp(lvl - peak)
        if d > dd:
            dd = d
    return dd, math.exp(lvl) - 1.0


def _pct(sorted_values, q):
    return sorted_values[min(int(len(sorted_values) * q), len(sorted_values) - 1)]


def _runs_test(xs: Sequence[float]) -> Optional[float]:
    """Wald-Wolfowitz runs test on win (>0) / loss (<=0) signs, two-sided,
    normal approximation. None where one side is empty."""
    s = [1 if v > 0 else 0 for v in xs]
    n1 = sum(s)
    n2 = len(s) - n1
    if n1 == 0 or n2 == 0:
        return None
    runs = 1 + sum(1 for a, b in zip(s, s[1:]) if a != b)
    n = n1 + n2
    mu = 2.0 * n1 * n2 / n + 1.0
    var = 2.0 * n1 * n2 * (2.0 * n1 * n2 - n) / (n * n * (n - 1.0))
    if not var > 0:
        return None
    z = (runs - mu) / math.sqrt(var)
    from statistics import NormalDist
    return 2.0 * (1.0 - NormalDist().cdf(abs(z)))


def _lag1(xs: Sequence[float]) -> Optional[float]:
    if len(xs) < 3:
        return None
    m = sum(xs) / len(xs)
    den = sum((v - m) ** 2 for v in xs)
    if den == 0:
        return None
    return sum((a - m) * (b - m) for a, b in zip(xs, xs[1:])) / den


def trade_sequence_risk(trade_returns: Sequence[float], *, seed: int,
                        paths: int = TRADE_PATHS,
                        ruin_threshold: float = RUIN_THRESHOLD,
                        returns_kind: str = "simple") -> TradeSequenceRisk:
    """Distribution of maximum drawdown over re-orderings of the CLOSED trades.

    `trade_returns` is one return per closed trade on the equity it risked,
    in time order. `returns_kind="simple"` (the default: a trade's P&L over its
    entry equity) is compounded as prod(1 + r); "log" as exp(sum r). A simple
    return at or below -1 is refused: no curve continues from zero."""
    if returns_kind not in ("simple", "log"):
        raise ResamplingMisuse(f"unknown returns kind {returns_kind!r}")
    xs = [float(r) for r in trade_returns]
    if len(xs) < 2:
        raise ResamplingMisuse(
            f"{len(xs)} trade(s) has one ordering; there is no sequence to "
            "resample")
    if not all(math.isfinite(v) for v in xs):
        raise ResamplingMisuse("a trade return is not finite")
    if returns_kind == "simple":
        bad = next((v for v in xs if not v > -1.0), None)
        if bad is not None:
            raise ResamplingMisuse(f"a simple trade return of {bad} is a total "
                                   "loss or worse")
        logs = [math.log1p(v) for v in xs]
    else:
        logs = list(xs)
    n = len(logs)
    realised_dd, realised_term = _dd_and_terminal(logs)
    rng = random.Random(seed)

    exact = math.factorial(n) <= paths
    if exact:
        perm = [_dd_and_terminal(p)[0] for p in itertools.permutations(logs)]
    else:
        perm = []
        work = list(logs)
        for _ in range(paths):
            rng.shuffle(work)
            perm.append(_dd_and_terminal(work)[0])
    perm.sort()
    boot_dd, boot_term = [], []
    for _ in range(paths):
        dd, term = _dd_and_terminal([logs[rng.randrange(n)] for _ in range(n)])
        boot_dd.append(dd)
        boot_term.append(term)
    boot_dd.sort()
    boot_term.sort()
    eps = 1e-12
    return TradeSequenceRisk(
        n_trades=n, paths=len(perm), exact=exact, seed=seed,
        ruin_threshold=ruin_threshold, returns_kind=returns_kind,
        realised_max_drawdown=realised_dd, realised_terminal=realised_term,
        perm_maxdd_p50=_pct(perm, 0.50), perm_maxdd_p95=_pct(perm, 0.95),
        perm_maxdd_p99=_pct(perm, 0.99),
        realised_maxdd_percentile=(sum(1 for d in perm if d <= realised_dd + eps)
                                   / len(perm)),
        perm_prob_ruin=sum(1 for d in perm if d >= ruin_threshold) / len(perm),
        boot_maxdd_p50=_pct(boot_dd, 0.50), boot_maxdd_p95=_pct(boot_dd, 0.95),
        boot_maxdd_p99=_pct(boot_dd, 0.99),
        boot_prob_ruin=sum(1 for d in boot_dd if d >= ruin_threshold) / paths,
        boot_prob_loss=sum(1 for t in boot_term if t < 0) / paths,
        boot_terminal_p05=_pct(boot_term, 0.05),
        boot_terminal_p50=_pct(boot_term, 0.50),
        lag1_autocorrelation=_lag1(xs), runs_p_value=_runs_test(xs))


# ---------------------------------------------------------------- CL-1309
@dataclass(frozen=True)
class PBand:
    """The Monte Carlo error of one p-value against one line."""

    p: float
    draws: int
    line: float
    se: float
    half_width: float
    lo: float
    hi: float

    @property
    def straddles(self) -> bool:
        """The line lies inside the band: another seed could cross it."""
        return self.lo <= self.line <= self.hi

    def as_record(self) -> dict:
        d = asdict(self)
        d["straddles"] = self.straddles
        return d


def mc_p_band(p: float, draws: int, line: float, *, z: float = BAND_Z) -> PBand:
    """Binomial Monte Carlo error of a resampled p: sqrt(p(1 - p) / draws).

    At p = 0 or 1 the plug-in error is zero, which would claim certainty the
    draws cannot give; the error is floored at the one-exceedance step,
    1 / draws, the resolution of the count itself."""
    if draws < 1:
        raise ResamplingMisuse(f"{draws} draws")
    if not 0.0 <= p <= 1.0:
        raise ResamplingMisuse(f"p {p} is not a probability")
    se = max(math.sqrt(p * (1.0 - p) / draws), 1.0 / draws)
    hw = z * se
    return PBand(p=p, draws=draws, line=line, se=se, half_width=hw,
                 lo=max(0.0, p - hw), hi=min(1.0, p + hw))


def rerun_seeds(base_seed: int, k: int = RERUN_SEEDS) -> list:
    """The k seeds a rerun uses, fixed by the base: never searched."""
    return [int(base_seed) + SEED_STRIDE * (i + 1) for i in range(k)]


@dataclass(frozen=True)
class SeedStability:
    """The fixed-seed p, its band, and (only when it straddles) the reruns."""

    base_seed: int
    band: PBand
    reran: bool
    seeds: tuple = ()
    p_values: tuple = ()
    reject_below: bool = True
    note: str = ""
    gates: bool = False
    stands: str = "the fixed-seed verdict stands; reruns are recorded only"

    #: the caller's own rule at the line: KC4 rejects at p <= alpha
    #: (`hansen_spa.kc4_verdict`), so its record passes inclusive=True
    inclusive: bool = False

    def _rejects(self, p: float) -> bool:
        line = self.band.line
        if self.reject_below:
            return p <= line if self.inclusive else p < line
        return p >= line if self.inclusive else p > line

    @property
    def verdicts(self) -> tuple:
        return tuple(self._rejects(p) for p in self.p_values)

    @property
    def flips(self) -> Optional[bool]:
        """True when a rerun's verdict differs from the fixed seed's."""
        if not self.reran:
            return None
        base = self._rejects(self.band.p)
        return any(v != base for v in self.verdicts)

    @property
    def flip_fraction(self) -> Optional[float]:
        if not self.reran or not self.p_values:
            return None
        base = self._rejects(self.band.p)
        return sum(1 for v in self.verdicts if v != base) / len(self.p_values)

    def as_record(self) -> dict:
        return {"base_seed": self.base_seed, "band": self.band.as_record(),
                "reran": self.reran, "seeds": list(self.seeds),
                "p_values": list(self.p_values),
                "verdicts": list(self.verdicts), "flips": self.flips,
                "flip_fraction": self.flip_fraction,
                "reject_below": self.reject_below,
                "inclusive": self.inclusive, "note": self.note,
                "gates": self.gates, "stands": self.stands}


def seed_stability(p: float, *, draws: int, line: float, base_seed: int,
                   rerun: Optional[Callable[[int], float]] = None,
                   k: int = RERUN_SEEDS, reject_below: bool = True,
                   inclusive: bool = False,
                   always: bool = False) -> SeedStability:
    """Record whether a seeded p could cross its line on another seed.

    `rerun(seed) -> p` is the caller's OWN test with only the seed changed. It
    is called on `rerun_seeds(base_seed, k)` only when the band straddles the
    line (or `always`), so a clear verdict costs nothing. A rerun that raises
    is recorded in `note`; the record never raises past its caller."""
    band = mc_p_band(p, draws, line)
    if rerun is None or not (always or band.straddles):
        why = ("no rerun supplied" if rerun is None else
               "the line lies outside the band; no seed is likely to cross it")
        return SeedStability(base_seed=base_seed, band=band, reran=False,
                             reject_below=reject_below, inclusive=inclusive, note=why)
    seeds = tuple(rerun_seeds(base_seed, k))
    ps = []
    try:
        for s in seeds:
            ps.append(float(rerun(s)))
    except Exception as exc:  # a rerun failure is a record, never a crash
        return SeedStability(base_seed=base_seed, band=band, reran=bool(ps),
                             seeds=seeds[:len(ps)], p_values=tuple(ps),
                             reject_below=reject_below, inclusive=inclusive,
                             note=f"rerun stopped: {type(exc).__name__}: {exc}"[:300])
    return SeedStability(base_seed=base_seed, band=band, reran=True,
                         seeds=seeds, p_values=tuple(ps),
                         reject_below=reject_below, inclusive=inclusive,
                         note="the band straddles the line; reran on fixed seeds")


def resampling_persisted_fields(*, held_returns: Optional[Sequence[float]],
                                trade_returns: Optional[Sequence[float]],
                                seed: int,
                                bars_per_year: Optional[float] = None,
                                trade_returns_kind: str = "simple") -> dict:
    """The one shape every judged-row writer stores (as `judge.g3_persisted_fields`
    is for g3): `sharpe_interval` and `trade_sequence` blocks, each either the
    record or `{"unmeasured": reason}`. Never raises: a refusal is the reason."""
    out = {}
    try:
        if held_returns is None:
            raise ResamplingMisuse("no held-out returns supplied")
        out["sharpe_interval"] = sharpe_interval(
            held_returns, seed=seed, bars_per_year=bars_per_year).as_record()
    except Exception as exc:
        out["sharpe_interval"] = {"unmeasured": f"{type(exc).__name__}: {exc}"[:300],
                                  "gates": False}
    try:
        if trade_returns is None:
            raise ResamplingMisuse("no closed-trade returns supplied")
        out["trade_sequence"] = trade_sequence_risk(
            trade_returns, seed=seed, returns_kind=trade_returns_kind).as_record()
    except Exception as exc:
        out["trade_sequence"] = {"unmeasured": f"{type(exc).__name__}: {exc}"[:300],
                                 "gates": False}
    return out
