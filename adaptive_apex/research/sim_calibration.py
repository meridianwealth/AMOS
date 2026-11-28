r"""A simulation's calibration constant, DERIVED from the measurement it claims
to reproduce and CHECKED against it — never asserted.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault row CL-139, cluster
F42-SIM-CALIBRATION-UNCHECKED: *"a simulation's calibration constant is
asserted to reproduce a real measured quantity and nothing checks it against
the measurement"*. The instance: `scripts/mc_live_edge_monitor.py` ran its
pooled book at rho 0.3 *"(CL-18 measured the book at effective breadth ~4 of
16, which rho 0.3 at N 16 reproduces)"*. What the system did in the gap's
absence: the constant was carried into a dated ledger note (addendum 530) as a
calibration to our own measurement, and nothing in the tree could say it was
not one.

**STATION 1 FOUND THE ROW'S OWN REMEDY WRONG, TWICE** (measured 2026-10-08,
`research/R-F42-sim-calibration.md`). The row's correction — rho 0.386-0.445,
the equicorrelation that reproduces CL-18's participation ratios — carries
two errors the row inherited from the line it corrects:

* **SCOPE.** CL-18 measures the 16 effect families on ONE instrument. The
  monitor pools the LIVE book, whose strategies sit on different instruments.
  A simulation is valid *"over the domain of the model's intended
  applicability"* (Sargent 2005, A) and CL-18's domain is not this one.
* **STATISTIC.** For an equal-weight pool of N streams of equal variance the
  pool's variance is EXACTLY sigma^2 (1 + (N-1) rho_bar) / N, where rho_bar
  is the MEAN PAIRWISE correlation. That is an algebraic identity, not a
  model, and it is the only property of the correlation matrix the monitor's
  pooled series depends on. A PR-matched equicorrelation reproduces the
  spectrum's breadth and, on any matrix that is not equicorrelated, a
  DIFFERENT pool variance: on `mc_breadth_rulings.py`'s own clustered book the
  two read 0.445 and 0.4125.

On the real book (the nine HOLDING_AT_T1 strategies `held_book` can replay,
frozen params, net of class cost) rho_bar is **0.0506**, 95% block-bootstrap
band [0.0377, 0.0697] (measured 2026-10-08, the gate's artifact) — about a
sixth of the asserted 0.3, and the opposite side of it from the row's remedy.
With BH-ISUS-001 included through `t0_parity`'s declared series (fault CL-147)
it reads 0.0716 [0.0596, 0.0871]. A dated figure, re-measured by every gate
run; the gate's artifact, not this docstring, is the current reading.

THE THIRD QUANTITY, AND WHY IT DOES NOT RE-OPEN R-F24-1
=========================================================
R-F24-1 (addendum 640) rules that *"the breadth statistic is PR with ENB
reported beside it and never instead"*. Mean pairwise correlation is NOT a
breadth statistic and is not offered as one: it answers *"what is the variance
of the equal-weight pool"*, which is the question a pooled-P&L simulation has
to get right. So `measure_book` reports PR and ENB beside it exactly as R-F24-1
asks, and reports the PR-equivalent rho as a RESTATEMENT labelled as such —
and `check_claim` refuses a calibration stated in any statistic other than the
one the simulation consumes (`OUT_OF_SCOPE`), which is the mechanism by which
the old error travelled.

WHAT THIS MODULE DOES THAT THE ROW'S REMEDY DOES NOT REQUIRE
=============================================================
The row asks only that one constant be corrected. This module:

* makes the constant a FUNCTION OF THE MEASUREMENT, re-taken on every run from
  the book as it stands, so the calibration goes stale visibly with the book
  rather than silently with the docstring;
* states its SAMPLING BAND (a seeded circular block bootstrap over dates), so
  "agrees" means "inside the band", not "near";
* answers the OPPOSING literature on its own data: Longin & Solnik (2001, A)
  find *"Correlation increases in bear markets, but not in bull markets"*, so
  `measure_book` splits the window by an EXOGENOUS regime the caller supplies
  (never by the book's own volatility — Forbes & Rigobon 2002, A: an
  unadjusted correlation *"is conditional on market movements"* and *"biased
  upward"* in turmoil, so conditioning on the outcome manufactures the effect);
* refuses a calibration whose statistic or scope is not the simulation's.

DETERMINISM. The bootstrap takes its seed as a parameter (numpy's PCG64
`default_rng`); no clock is read and nothing is seeded from a string hash.

LIMITS, STATED.
* The streams a caller builds are what is measured. The gate builds them GROSS
  at each family's grid candidate; a fitted parameter or the turn cost moves a
  stream's level far more than its correlation, but that is an assumption.
* Mean pairwise correlation is LINEAR. Two strategies that lose together only
  in the tail are near-independent here; `research/tail_correlation.py` is the
  estate's reader for that and this module does not duplicate it.
* The equal-variance premise of the identity is the simulation's own (every
  stream at one sigma). Where a book's streams carry unequal risk, the pool
  variance needs the full covariance; `pool_variance_ratio` is the
  equal-risk-weight case and says so.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from adaptive_apex.research import family_collinearity as fc

#: The one statistic a pooled-P&L simulation's correlation is calibrated in.
STATISTIC = "mean_pairwise_rho"

#: Bootstrap block, in bars. R1 — CHOSEN A PRIORI: one trading month, the
#: estate's monthly turnover convention (`break_cost_screen_selection.py`
#: TRIPS_PER_BAR = 1/21) and the order of the families' holding periods, so a
#: block keeps a position's serial dependence inside it. The gate reports the
#: band at 5 and 63 as well, so nothing rests on 21.
BLOCK = 21

#: Bootstrap draws. R1 — CHOSEN A PRIORI: the 2.5% / 97.5% quantiles of 400
#: draws sit on the 10th and 390th order statistics, enough that the band's
#: own Monte Carlo error is small beside its width (measured in the gate).
DRAWS = 400


class CalibrationMisuse(Exception):
    """A caller asked for a calibration the inputs cannot support."""


# --------------------------------------------------------------------------
# the identity
# --------------------------------------------------------------------------
def pool_variance_ratio(rho_bar: float, n: int) -> float:
    """Var(equal-weight mean) / Var(one stream), for N equal-variance streams
    whose mean pairwise correlation is rho_bar: (1 + (N-1) rho_bar) / N.
    Exact for any correlation matrix, not only an equicorrelated one."""
    if n < 1:
        raise CalibrationMisuse("a pool needs at least one stream")
    return (1.0 + (n - 1) * rho_bar) / n


def effective_pool_size(rho_bar: float, n: int) -> float:
    """How many INDEPENDENT streams the pool's variance is worth:
    N / (1 + (N-1) rho_bar). Bounded by 1/rho_bar as N grows, which is the
    sense in which correlation, not N, binds a large book."""
    return 1.0 / pool_variance_ratio(rho_bar, n)


def mean_pairwise_correlation(matrix: Sequence[Sequence[float]]) -> float:
    """The mean of the off-diagonal entries of a correlation matrix."""
    n = len(matrix)
    if n < 2:
        raise CalibrationMisuse("a mean pairwise correlation needs two streams")
    total = 0.0
    for i in range(n):
        if len(matrix[i]) != n:
            raise CalibrationMisuse("the matrix is not square")
        for j in range(n):
            if i != j:
                total += float(matrix[i][j])
    return total / (n * (n - 1))


# --------------------------------------------------------------------------
# alignment — streams on different calendars are joined by DATE
# --------------------------------------------------------------------------
def align_by_date(streams: Mapping[str, Mapping[str, float]]
                  ) -> Tuple[List[str], List[str], List[List[float]]]:
    """(names, common dates ascending, one row per name over those dates).

    The live book spans exchanges with different holidays, so streams are
    joined on the dates EVERY stream observes — never by position, which
    would pair one market's Monday with another's Tuesday, and never padded,
    which would read a closed market's zero as an observation
    (`family_collinearity.correlation_matrix`'s own rule, carried across).
    """
    names = sorted(streams)
    if len(names) < 2:
        raise CalibrationMisuse("a book calibration needs at least two streams")
    common = set(streams[names[0]])
    for k in names[1:]:
        common &= set(streams[k])
    dates = sorted(common)
    if len(dates) < 2:
        raise CalibrationMisuse("the streams share fewer than two dates")
    return names, dates, [[float(streams[k][d]) for d in dates] for k in names]


def _corr_np(m: np.ndarray) -> np.ndarray:
    """Pearson correlation; a constant row correlates at 0, never NaN —
    `family_collinearity._pearson`'s convention, so a strategy flat for a
    whole sub-window reads as uncorrelated rather than poisoning the mean."""
    c = m - m.mean(axis=1, keepdims=True)
    sd = np.sqrt((c * c).sum(axis=1))
    safe = np.where(sd > 0.0, sd, 1.0)
    z = c / safe[:, None]
    out = z @ z.T
    flat = sd <= 0.0
    out[flat, :] = 0.0
    out[:, flat] = 0.0
    np.fill_diagonal(out, 1.0)
    return out


def _mean_off(c: np.ndarray) -> float:
    n = c.shape[0]
    return float((c.sum() - np.trace(c)) / (n * (n - 1)))


def block_bootstrap_band(rows: Sequence[Sequence[float]], seed: int,
                         draws: int = DRAWS, block: int = BLOCK,
                         level: float = 0.95) -> Tuple[float, float]:
    """(low, high) of a circular block bootstrap of the mean pairwise
    correlation over dates. Blocks keep serial dependence inside them; the
    streams are resampled TOGETHER, so the cross-sectional structure — the
    thing measured — is never broken."""
    m = np.asarray(rows, dtype=float)
    t = m.shape[1]
    if draws < 2 or block < 1 or block > t:
        raise CalibrationMisuse(f"no bootstrap with draws={draws}, block={block}, T={t}")
    rng = np.random.default_rng(seed)
    per = t // block + 1
    vals = np.empty(draws)
    for k in range(draws):
        starts = rng.integers(0, t, per)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:t] % t
        vals[k] = _mean_off(_corr_np(m[:, idx]))
    tail = (1.0 - level) / 2.0
    lo, hi = np.quantile(vals, [tail, 1.0 - tail])
    return float(lo), float(hi)


# --------------------------------------------------------------------------
# the measurement
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class RegimeSplit:
    """Mean pairwise correlation inside and outside an EXOGENOUS regime."""
    source: str
    in_bars: int
    in_rho: Optional[float]
    out_bars: int
    out_rho: Optional[float]

    def as_dict(self) -> dict:
        r = lambda v: None if v is None else round(v, 4)  # noqa: E731
        return {"source": self.source, "in_bars": self.in_bars,
                "in_rho": r(self.in_rho), "out_bars": self.out_bars,
                "out_rho": r(self.out_rho)}


@dataclass(frozen=True)
class BookCalibration:
    """A book's correlation, measured, with everything needed to re-run it."""
    label: str
    names: Tuple[str, ...]
    n_streams: int
    n_bars: int
    start: str
    end: str
    mean_rho: float
    band_low: float
    band_high: float
    seed: int
    draws: int
    block: int
    participation_ratio: float
    effective_number_of_bets: float
    pr_equivalent_rho: Optional[float]
    regime: Optional[RegimeSplit] = None
    statistic: str = field(default=STATISTIC)

    @property
    def stress_rho(self) -> float:
        """The highest reading the record supports: the band's top or the
        regime's in-regime rho, whichever is larger. What a simulation sweeps
        to show its conclusion survives the opposing literature's case."""
        cands = [self.band_high]
        if self.regime is not None:
            cands += [v for v in (self.regime.in_rho, self.regime.out_rho) if v is not None]
        return max(cands)

    def as_dict(self) -> dict:
        return {
            "label": self.label, "statistic": self.statistic,
            "n_streams": self.n_streams, "n_bars": self.n_bars,
            "start": self.start, "end": self.end,
            "mean_rho": round(self.mean_rho, 4),
            "band": [round(self.band_low, 4), round(self.band_high, 4)],
            "bootstrap": {"seed": self.seed, "draws": self.draws, "block": self.block},
            "effective_pool_size": round(effective_pool_size(self.mean_rho, self.n_streams), 3),
            "participation_ratio": round(self.participation_ratio, 4),
            "effective_number_of_bets": round(self.effective_number_of_bets, 4),
            "pr_equivalent_rho_RESTATEMENT_NOT_A_CALIBRATION": (
                None if self.pr_equivalent_rho is None else round(self.pr_equivalent_rho, 4)),
            "regime": None if self.regime is None else self.regime.as_dict(),
            "stress_rho": round(self.stress_rho, 4),
            "names": list(self.names),
        }


def measure_book(label: str, streams: Mapping[str, Mapping[str, float]],
                 seed: int, draws: int = DRAWS, block: int = BLOCK,
                 regime: Optional[Mapping[str, bool]] = None,
                 regime_source: str = "") -> BookCalibration:
    """Calibrate a pooled-P&L simulation to a real book.

    `streams` maps a strategy name to {date: return}. `regime`, if given,
    maps a date to True inside the regime; it must be EXOGENOUS to the book
    (Forbes & Rigobon), and `regime_source` must say what it is.
    """
    names, dates, rows = align_by_date(streams)
    m = np.asarray(rows, dtype=float)
    # the matrix, PR and ENB come from the ONE implementation (R-002)
    _n, matrix, _len = fc.correlation_matrix({k: rows[i] for i, k in enumerate(names)})
    spectrum = fc.eigenvalues(matrix)
    pr = fc.participation_ratio(spectrum)
    rho_bar = mean_pairwise_correlation(matrix)
    lo, hi = block_bootstrap_band(rows, seed=seed, draws=draws, block=block)
    split = None
    if regime is not None:
        if not regime_source.strip():
            raise CalibrationMisuse("a regime split must name its exogenous source")
        mask = np.array([bool(regime.get(d, False)) for d in dates])
        known = np.array([d in regime for d in dates])
        inside, outside = mask & known, (~mask) & known
        rd = lambda sel: _mean_off(_corr_np(m[:, sel])) if sel.sum() > 2 else None  # noqa: E731
        split = RegimeSplit(source=regime_source, in_bars=int(inside.sum()),
                            in_rho=rd(inside), out_bars=int(outside.sum()),
                            out_rho=rd(outside))
    return BookCalibration(
        label=label, names=tuple(names), n_streams=len(names),
        n_bars=len(dates), start=dates[0], end=dates[-1],
        mean_rho=rho_bar, band_low=lo, band_high=hi, seed=seed, draws=draws,
        block=block, participation_ratio=pr,
        effective_number_of_bets=fc.effective_number_of_bets(spectrum),
        pr_equivalent_rho=fc.equicorrelation_for(pr, len(names)),
        regime=split)


# --------------------------------------------------------------------------
# the claim check
# --------------------------------------------------------------------------
AGREE, DISAGREE, OUT_OF_SCOPE = "AGREE", "DISAGREE", "OUT_OF_SCOPE"


@dataclass(frozen=True)
class CalibrationClaim:
    """What a simulation says about one of its constants.

    `statistic` is the quantity the constant is stated in; `scope` is the
    book the measurement it cites was taken on. Both are compared, because
    the CL-139 error travelled through each of them.
    """
    constant: str
    value: float
    statistic: str
    scope: str
    cites: str


@dataclass(frozen=True)
class ClaimVerdict:
    state: str
    constant: str
    value: float
    measured: float
    band: Tuple[float, float]
    reason: str

    def as_dict(self) -> dict:
        return {"state": self.state, "constant": self.constant,
                "value": self.value, "measured": round(self.measured, 4),
                "band": [round(self.band[0], 4), round(self.band[1], 4)],
                "reason": self.reason}


def check_claim(claim: CalibrationClaim, cal: BookCalibration) -> ClaimVerdict:
    """AGREE only when the claim is in the simulation's statistic, about the
    measured book, and inside the measured band. Anything else is named."""
    band = (cal.band_low, cal.band_high)
    base = dict(constant=claim.constant, value=claim.value,
                measured=cal.mean_rho, band=band)
    if claim.statistic != STATISTIC:
        return ClaimVerdict(state=OUT_OF_SCOPE, reason=(
            f"stated in {claim.statistic!r}; a pooled simulation's correlation "
            f"is calibrated in {STATISTIC!r} (the pool-variance identity)"), **base)
    if claim.scope != cal.label:
        return ClaimVerdict(state=OUT_OF_SCOPE, reason=(
            f"measured on {claim.scope!r}, simulating {cal.label!r}"), **base)
    if band[0] <= claim.value <= band[1]:
        return ClaimVerdict(state=AGREE, reason="inside the measured band", **base)
    side = "above" if claim.value > band[1] else "below"
    return ClaimVerdict(state=DISAGREE, reason=(
        f"{claim.value:g} is {side} the measured band "
        f"[{band[0]:.4f}, {band[1]:.4f}]"), **base)


def derived_claim(cal: BookCalibration, constant: str = "rho") -> CalibrationClaim:
    """The claim a simulation makes when it takes its constant FROM the
    measurement — the only form that cannot drift from it."""
    return CalibrationClaim(constant=constant, value=cal.mean_rho,
                            statistic=STATISTIC, scope=cal.label,
                            cites=f"measure_book({cal.label!r}) {cal.start}..{cal.end}")


def realised_mean_rho(rows: Sequence[Sequence[float]]) -> float:
    """The mean pairwise correlation a simulation's OWN generator realised —
    the operational-validity check (Sargent: the model's output behaviour,
    compared with the system's)."""
    m = np.asarray(rows, dtype=float)
    return _mean_off(_corr_np(m))


def pool_identity_residual(rows: Sequence[Sequence[float]]) -> float:
    """|Var(mean of standardised streams) - (1 + (N-1) rho_bar) / N|: zero to
    rounding on ANY data, which is what makes mean pairwise correlation the
    statistic of a pooled simulation and not a modelling choice."""
    m = np.asarray(rows, dtype=float)
    sd = m.std(axis=1, keepdims=True)
    if np.any(sd <= 0.0):
        raise CalibrationMisuse("a constant stream has no standardised form")
    z = (m - m.mean(axis=1, keepdims=True)) / sd
    rho = _mean_off(_corr_np(m))
    return abs(float(z.mean(axis=0).var()) - pool_variance_ratio(rho, m.shape[0]))


__all__ = [
    "AGREE", "BLOCK", "DISAGREE", "DRAWS", "OUT_OF_SCOPE", "STATISTIC",
    "BookCalibration", "CalibrationClaim", "CalibrationMisuse", "ClaimVerdict",
    "RegimeSplit", "align_by_date", "block_bootstrap_band", "check_claim",
    "derived_claim", "effective_pool_size", "mean_pairwise_correlation",
    "measure_book", "pool_identity_residual", "pool_variance_ratio",
    "realised_mean_rho",
]
