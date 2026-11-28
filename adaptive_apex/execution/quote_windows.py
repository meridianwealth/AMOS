r"""Quote-sample WINDOWS, and the band a registration may carry.

`G17 CP-FX-CHFZAR` needs a figure registered from realtime quote samples, and
the honest unit is not a sample — it is a **window**. One window says what the
spread was during fifteen minutes of one session. A registration needs to say
what it is across the day, and the difference between those two is the whole
reason this module exists.

WHAT THE MEASUREMENTS SHOWED, AND WHY THE BAND IS BETWEEN-WINDOW
================================================================
Three CHF/ZAR windows, every sample graded realtime by the venue's own field
6509 (`scripts/ibkr_quote_spread.py`):

      2026-09-29 11:36-11:51 UTC   n=60   median 1.152   ESS 39.9   SE 0.031
      2026-09-30 13:16-13:31 UTC   n=59   median 1.453   ESS  9.1   SE 0.052
      2026-09-30 14:42-14:50 UTC   n=33   median 1.383   ESS 31.3   SE 0.020

**Between-window sd of the window means is 0.181 bps against a largest
within-window SE of 0.052 — about 3.5x.** So the uncertainty that matters is
which session you are in, not how many samples you took inside one. Adding
samples to a window buys almost nothing; adding windows buys the band.

Those figures are what `effective_samples` below produces, and they are NOT
what a first ad-hoc pass produced: summing the autocorrelation function over
fifteen lags with no truncation rule read the middle window's ESS as 10.8
where the truncation declared here reads 9.1. The declared rule is the one
that ships, the difference is the noise in a tail nobody should be summing at
n=59, and it is recorded here so a reader comparing the two numbers finds the
reason rather than a discrepancy.

That is measured here and it CORRECTS the ledger's own first reading. The
dated note under addendum 445 states that 60 samples 15 seconds apart give
"an effective sample size of a small multiple of one". Measured, it is
**39.9 of 60** on that window — two thirds of nominal, not a small multiple of
one. Its own limit, stated: at n=60 each autocorrelation estimate carries
SE about 1/sqrt(60) = 0.13, so a lag-1 rho of 0.220 is only ~1.7 SE from
zero and the ESS figure is itself imprecise. The defensible claim is "roughly
40, and certainly not 1 to 3."

THIS IS NOT A FOURTH `effective_n`
===================================
Three already exist — `alpha/breadth_thrust_sizing.effective_n`,
`scenarios/gate_scorer.effective_n`, `scenarios/gate_review.
effective_n_on_planning_basis` — and `research/trial_clustering` names two of
them as a known duplicate. **All three are ICC / design-effect over CLUSTERED
TRIALS.** This module's `effective_samples` is a different quantity: the
variance-inflation of a mean over an AUTOCORRELATED TIME SERIES, by the Geyer
initial-positive-sequence estimator. Named differently on purpose so it cannot
be read as a fourth copy of the trial-clustering figure.

`research/drawdown_limit` also touches autocorrelation, and also is not this:
it fits a single lag-1 phi for an AR(1) loss model rather than summing an
autocorrelation function.

A SINGLE WINDOW CANNOT PRODUCE A BAND, AND THAT IS ENFORCED
===========================================================
`band_for` RAISES on fewer than `MIN_WINDOWS` windows. A registration derived
from one window would carry a provenance of "one liquid-hours window on one
day", which is what R1 forbids and what addendum 445 explicitly declined to
register. The refusal is the mechanism, not a caller's good manners.

A PROBE IS NOT A WINDOW
========================
The sampler's store is append-only and legitimately contains short diagnostic
runs — 2026-09-30 carries 4-, 5- and 6-sample rows taken to check whether a
market-data grade had changed. Those are not windows and `window_of` returns
None for anything under `MIN_SAMPLES`. A median over four samples is a number,
not a measurement, and nothing downstream should have to know the difference.
"""

from __future__ import annotations

import math
import statistics as st
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence

#: Samples below which a sampler row is a PROBE and not a window. Thirty is
#: the sampler's own default `--samples`, so a run taken at the default is a
#: window and a deliberately-shortened diagnostic run is not.
MIN_SAMPLES = 30

#: Windows below which no band exists. Two gives a between-window spread with
#: one degree of freedom; one gives nothing at all and must not look like it
#: does.
MIN_WINDOWS = 2

#: Lags examined when summing the autocorrelation function. Beyond a quarter
#: of the series the estimates are too noisy to add information, which is the
#: standard truncation and is stated rather than tuned.
MAX_LAG_FRACTION = 0.25


class QuoteWindowMisuse(Exception):
    """A window or band was asked for in a way that cannot produce an answer."""


@dataclass(frozen=True)
class Window:
    """One session's worth of realtime quotes, and how live the book was.

    `excluded` is samples the venue did not grade realtime, or that were
    one-sided. They are recorded rather than dropped silently: the count is
    the evidence that a non-realtime read happened and was refused.
    """
    symbol: str
    run_on: str
    first_stamp: str
    last_stamp: str
    n: int
    excluded: int
    median_bps: float
    mean_bps: float
    sd_bps: float
    lag1: float
    effective_samples: float
    se_of_mean_bps: float
    distinct_mids: int
    complete: bool
    stop_reason: str

    @property
    def truncated(self) -> bool:
        return not self.complete

    @property
    def book_moved(self) -> bool:
        """Did the book move at all? A frozen read is not a measurement.

        The 2026-09-27 discarded read was identical to five decimal places
        across six samples. Field 6509 is the primary defence and this is the
        behavioural one, kept because the venue not saying is not the venue
        saying no.
        """
        return self.distinct_mids > 1


@dataclass(frozen=True)
class Band:
    """The figure a registration may carry, and what it rests on."""
    symbol: str
    windows: int
    samples: int
    pooled_mean_bps: float
    median_of_medians_bps: float
    between_window_sd_bps: float
    largest_within_window_se_bps: float
    low_bps: float
    high_bps: float
    sessions: tuple
    truncated_windows: int

    @property
    def between_dominates(self) -> bool:
        """Is session-to-session variation larger than sampling error?"""
        return (self.between_window_sd_bps
                > self.largest_within_window_se_bps)


def autocorrelation(x: Sequence[float], lag: int) -> float:
    """Sample autocorrelation of `x` at `lag`, mean-centred."""
    n = len(x)
    if lag < 1 or lag >= n:
        raise QuoteWindowMisuse(f"lag {lag} out of range for n={n}")
    m = st.fmean(x)
    den = sum((v - m) ** 2 for v in x)
    if den <= 0:
        return 0.0
    num = sum((x[i] - m) * (x[i + lag] - m) for i in range(n - lag))
    return num / den


def effective_samples(x: Sequence[float]) -> float:
    """Effective sample size of a mean over an autocorrelated series.

    Geyer's initial-positive-sequence estimator: sum the autocorrelation
    function from lag 1 and truncate at the first non-positive term, then
    `n / (1 + 2 * sum)`. Clamped to [1, n] because a variance-inflation
    estimate below one sample or above the nominal count is an artefact of
    finite-sample noise, not information.

    **NOT the estate's `effective_n`.** Those are ICC design-effects over
    clustered trials; this is time-series variance inflation. See the module
    docstring.
    """
    n = len(x)
    if n < 2:
        raise QuoteWindowMisuse("effective_samples needs at least 2 samples")
    max_lag = max(1, int(n * MAX_LAG_FRACTION))
    total = 0.0
    for lag in range(1, min(max_lag, n - 1) + 1):
        rho = autocorrelation(x, lag)
        if rho <= 0:
            break
        total += rho
    ess = n / (1.0 + 2.0 * total)
    return min(float(n), max(1.0, ess))


def window_of(row: dict, *, min_samples: int = MIN_SAMPLES
              ) -> Optional[Window]:
    """One sampler row to a Window, or None if it is a probe.

    Reads `scripts/ibkr_quote_spread.py`'s row shape. Only samples the row
    itself marked `counted` AND `realtime` enter the statistics. ~~that flag
    already means two-sided AND venue-graded realtime~~ *(corrected
    2026-11-13, CL-287: since the sampler's count rule "CL-287 session-v2",
    `counted` means two-sided and inside the venue's session, and a DELAYED
    sample can be counted; this band is realtime-only, so it reads both
    flags. On rows written before that rule the second flag changes
    nothing.)* This module does not re-derive the venue's own grading.
    """
    series = list(row.get("series") or [])
    counted = [s for s in series if s.get("counted") and s.get("realtime")]
    if len(counted) < min_samples:
        return None

    x = [float(s["spread_bps"]) for s in counted]
    mids = {round((float(s["bid"]) + float(s["ask"])) / 2.0, 10)
            for s in counted
            if s.get("bid") is not None and s.get("ask") is not None}
    sd = st.stdev(x) if len(x) > 1 else 0.0
    ess = effective_samples(x)
    return Window(
        symbol=str(row.get("symbol", "?")),
        run_on=str(row.get("run_on", "?")),
        first_stamp=str(counted[0].get("stamp", "?")),
        last_stamp=str(counted[-1].get("stamp", "?")),
        n=len(x),
        excluded=len(series) - len(counted),
        median_bps=st.median(x),
        mean_bps=st.fmean(x),
        sd_bps=sd,
        lag1=autocorrelation(x, 1),
        effective_samples=ess,
        se_of_mean_bps=(sd / math.sqrt(ess)) if ess > 0 else float("nan"),
        distinct_mids=len(mids),
        complete=bool(row.get("complete")),
        stop_reason=str(row.get("stop_reason") or ""),
    )


def windows_for(rows: Iterable[dict], symbol: str,
                *, min_samples: int = MIN_SAMPLES) -> List[Window]:
    """Every window for one symbol, oldest first, probes excluded."""
    out = []
    for row in rows:
        if str(row.get("symbol")) != symbol:
            continue
        w = window_of(row, min_samples=min_samples)
        if w is not None:
            out.append(w)
    return sorted(out, key=lambda w: (w.run_on, w.first_stamp))


def band_for(windows: Sequence[Window], *, sigmas: float = 2.0) -> Band:
    """The band across windows. REFUSES fewer than `MIN_WINDOWS`.

    The point estimate is the pooled mean of the window means — each window
    weighted equally, because the thing being averaged over is SESSIONS and a
    longer window is not a more representative session.

    The width is `sigmas` times the between-window sd, NOT the within-window
    error: measured, the former is about 3.5x the latter, so a band built from
    sampling error would be far too narrow and would read as precision the
    measurement does not have.
    """
    windows = list(windows)
    if len(windows) < MIN_WINDOWS:
        raise QuoteWindowMisuse(
            f"a band needs at least {MIN_WINDOWS} windows and {len(windows)} "
            "were supplied. A figure from one window carries the provenance "
            "'one liquid-hours window on one day', which is what R1 forbids "
            "and what addendum 445 declined to register")
    frozen = [w for w in windows if not w.book_moved]
    if frozen:
        raise QuoteWindowMisuse(
            "window(s) whose mid never moved cannot enter a band: "
            + ", ".join(f"{w.run_on} {w.first_stamp}" for w in frozen))

    means = [w.mean_bps for w in windows]
    pooled = st.fmean(means)
    between = st.stdev(means)
    return Band(
        symbol=windows[0].symbol,
        windows=len(windows),
        samples=sum(w.n for w in windows),
        pooled_mean_bps=pooled,
        median_of_medians_bps=st.median([w.median_bps for w in windows]),
        between_window_sd_bps=between,
        largest_within_window_se_bps=max(w.se_of_mean_bps for w in windows),
        low_bps=max(0.0, pooled - sigmas * between),
        high_bps=pooled + sigmas * between,
        sessions=tuple(f"{w.run_on} {w.first_stamp[11:16]}-{w.last_stamp[11:16]}"
                       for w in windows),
        truncated_windows=sum(1 for w in windows if w.truncated),
    )


def band_line(band: Band) -> str:
    """One line, naming what the band is OF rather than only its width."""
    tail = (f", {band.truncated_windows} truncated"
            if band.truncated_windows else "")
    return (f"QUOTE BAND {band.symbol}: {band.pooled_mean_bps:.3f} bps pooled "
            f"over {band.windows} window(s) / {band.samples} realtime "
            f"sample(s){tail}; between-window sd "
            f"{band.between_window_sd_bps:.3f} against largest within-window "
            f"SE {band.largest_within_window_se_bps:.3f} "
            f"({'between-window variation DOMINATES' if band.between_dominates else 'within-window error dominates'}); "
            f"band {band.low_bps:.3f} to {band.high_bps:.3f}. Sessions: "
            + "; ".join(band.sessions))
