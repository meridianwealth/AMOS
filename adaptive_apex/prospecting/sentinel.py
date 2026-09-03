"""L0 sentinel — cheap summary statistics on everything, zero KC4.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The attention ladder's ground
floor is "cheap summary statistics on EVERYTHING in the universe graph, on a
slow cadence" — and nothing computes a per-instrument statistical summary
that carries its own data-quality verdict. What the system does in its
absence: the fabric would rank patches on nothing, or worse, on bad ticks —
P-R30 names data errors the cheapest false anomalies.

STATISTICS ONLY. No rule touches the data here: no entry, no exit, no
threshold that would make an episode. That is the KC4 boundary (P-R7), and
this module stays on the zero side of it by construction — it returns
moments and flags, never a verdict about edge.

**Quality first (P-R30, enforced in the type):** `anomaly_flag=True` with
`quality_passed=False` cannot be constructed. A reading that failed the
probe carries its failure reasons and NO anomaly claim.

**Stated gaps over silent zeros:** the daily cache carries closes only, so
volume and spread are declared absent (`None`, with the gap named in
`gaps`), never reported as zero — the cost-registry lesson applied to
statistics.

DETERMINISM: no clock; `computed_on` is supplied. Input is a plain
[(iso_date, close), ...] series — the caller owns fetching and its cost.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional, Sequence, Tuple


class SentinelMisuse(Exception):
    pass


#: A priori floor for a meaningful volatility estimate; readings under it
#: fail quality with the reason recorded. Chosen a priori (one trading
#: year of daily bars), marked provisional until the router measures what
#: sentinel coverage actually needs.
MIN_BARS = 250

#: |log return| beyond this many sample standard deviations flags an
#: anomaly. Chosen a priori; the flag is an attention signal, not a verdict.
ANOMALY_SIGMA = 6.0

#: A single bar moving more than e^3 (~20x) is a DATA ERROR, not a market
#: event — it fails quality, it does not flag an anomaly. Chosen a priori
#: after the first live tick (2026-09-01) ranked ARB-USD top of the table on
#: vol 0.259/day that decomposed into a ±8.0 log-return SPLICE: the EODHD
#: .CC composite carries a pre-2023 series under the same ticker as
#: Arbitrum (ticker collision), and the probe could not see the seam. The
#: distinction this constant draws: an anomaly is worth attention, a splice
#: is worth a P-R9 data complaint.
SPLICE_LOG_RETURN = 3.0


@dataclass(frozen=True)
class SentinelReading:
    instrument: str
    venue: str
    computed_on: str
    bars_used: int
    first_date: Optional[str]
    last_date: Optional[str]
    #: Daily log-return standard deviation (not annualised — the consumer
    #: annualises per its own convention, stated there).
    daily_vol: Optional[float]
    #: Median |log return| — a spread-free activity proxy.
    median_abs_return: Optional[float]
    quality_passed: bool
    quality_reasons: Tuple[str, ...] = ()
    anomaly_flag: bool = False
    anomaly_note: Optional[str] = None
    #: Stage 8 (2026-09-02): computable once the OHLCV cache exists.
    #: None = the caller supplied no volumes; the gap says so.
    median_dollar_volume: Optional[float] = None
    #: Amihud-style illiquidity: median(|log return| / dollar volume).
    #: Higher = harder to trade size (Amihud 2002, grade A via P-R25's
    #: basis literature).
    amihud_illiquidity: Optional[float] = None
    #: What this reading structurally cannot see (R1: absence declared).
    gaps: Tuple[str, ...] = ("volume: not supplied by the caller",
                            "spread: no quote data at L0")

    def __post_init__(self):
        if self.anomaly_flag and not self.quality_passed:
            raise SentinelMisuse(
                f"{self.instrument}: anomaly_flag on a reading that failed "
                "the data-quality probe — P-R30 forbids chasing bad ticks, "
                "and the refusal lives in the type"
            )


def compute_sentinel(series: Sequence[Tuple[str, float]], *, instrument: str,
                     venue: str, computed_on: str,
                     min_bars: int = MIN_BARS,
                     dollar_volumes: Optional[Sequence[float]] = None
                     ) -> SentinelReading:
    """Quality probe first, then moments. Never raises on bad data — a bad
    series is a finding, and it comes back as a failed-quality reading."""
    reasons = []
    n = len(series)
    if n < min_bars:
        reasons.append(f"{n} bars < {min_bars} minimum")
    bad_values = sum(1 for _, c in series
                     if c is None or not math.isfinite(c) or c <= 0)
    if bad_values:
        reasons.append(f"{bad_values} non-positive/non-finite closes")
    dates = [d for d, _ in series]
    if dates != sorted(dates):
        reasons.append("dates not monotonic")
    if len(set(dates)) != len(dates):
        reasons.append("duplicate dates")
    if not bad_values and n >= 2:
        for i in range(1, n):
            r = math.log(series[i][1] / series[i - 1][1])
            if abs(r) > SPLICE_LOG_RETURN:
                reasons.append(
                    f"probable series splice/ticker collision: |log return| "
                    f"{r:+.2f} on {series[i][0]} exceeds "
                    f"{SPLICE_LOG_RETURN} (~{math.exp(SPLICE_LOG_RETURN):.0f}x "
                    "in one bar) — a data error, not a market event")
                break

    if reasons:
        return SentinelReading(
            instrument=instrument, venue=venue, computed_on=computed_on,
            bars_used=n,
            first_date=dates[0] if dates else None,
            last_date=dates[-1] if dates else None,
            daily_vol=None, median_abs_return=None,
            quality_passed=False, quality_reasons=tuple(reasons))

    rets = [math.log(series[i][1] / series[i - 1][1]) for i in range(1, n)]
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
    vol = math.sqrt(var)
    abs_sorted = sorted(abs(r) for r in rets)
    mid = len(abs_sorted) // 2
    med = (abs_sorted[mid] if len(abs_sorted) % 2
           else (abs_sorted[mid - 1] + abs_sorted[mid]) / 2)

    anomaly, note = False, None
    if vol > 0:
        worst = max(rets, key=abs)
        if abs(worst - mean) / vol >= ANOMALY_SIGMA:
            anomaly = True
            note = (f"|return| {worst:+.4f} is "
                    f"{abs(worst - mean) / vol:.1f} sigma from the mean "
                    f"(threshold {ANOMALY_SIGMA}, a priori)")

    median_dv = amihud = None
    gaps = ["spread: no quote data at L0"]
    usable = [v for v in (dollar_volumes or []) if v and v > 0]
    if usable:
        dv_sorted = sorted(usable)
        median_dv = dv_sorted[len(dv_sorted) // 2]
        # Align |return| with its bar's dollar volume where both exist;
        # the medians are robust to the tail mismatch of one bar.
        if len(usable) >= len(rets):
            ratios = sorted(abs(r) / v for r, v in zip(rets, usable[1:])
                            if v > 0)
            if ratios:
                amihud = ratios[len(ratios) // 2]
        else:
            gaps.append("amihud: volume series shorter than returns — "
                        "computed on the overlap only")
            ratios = sorted(abs(r) / v
                            for r, v in zip(rets[-len(usable):], usable)
                            if v > 0)
            amihud = ratios[len(ratios) // 2] if ratios else None
    else:
        gaps.insert(0, "volume: not supplied by the caller")

    return SentinelReading(
        instrument=instrument, venue=venue, computed_on=computed_on,
        bars_used=n, first_date=dates[0], last_date=dates[-1],
        daily_vol=vol, median_abs_return=med,
        quality_passed=True, anomaly_flag=anomaly, anomaly_note=note,
        median_dollar_volume=median_dv, amihud_illiquidity=amihud,
        gaps=tuple(gaps))
