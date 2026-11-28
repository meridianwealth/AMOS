"""L1 light scan — predictability screening without running any rule. Zero KC4.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The ladder's L1 is
"feature-importance and predictability screens on shortlisted patches", and
nothing computes one. What the system does in its absence: patches climb from
L0 straight to L2 — a ~100x cost step — on volatility alone.

WHY THIS IS NOT A BACKTEST (P-R7, the KC4 boundary)
====================================================
No rule is run: no entries, no exits, no thresholds acted on. The screen
measures the rank association between PRE-REGISTERED features and the next
bar's return, with a seeded permutation null. That is feature-importance
exploration, already ruled non-backtest by the tier_budget node (P-R7's own
basis). The output is an attention signal for the index, never a strategy.

THE FEATURE SET IS PRE-REGISTERED (P-R25, grade E as a set)
============================================================
Adapted from the limits-to-arbitrage literature (Chen–Da–Huang; Pontiff;
Novy-Marx–Velikov on costs — grade A as literature) to what close-only data
can carry, each gap declared rather than proxied silently:

* `rolling_vol` — idiosyncratic-volatility stand-in (total vol; the
  idiosyncratic decomposition needs a factor model this estate has not
  fitted — DECLARED GAP).
* `log_price` — the low-price effect, directly computable.
* `trailing_return` — 12-bar return skipping the last bar (momentum
  convention, Jegadeesh–Titman lag structure).
* Institutional ownership, analyst coverage, short interest: NOT COMPUTABLE
  from this vendor scope — declared in `GAPS`, not proxied.

Adding a feature is a new pre-registration, not an edit: the set is a tuple
and the module says so.

DETERMINISM: permutations use a SEEDED generator supplied by the caller
(standing rule: no unseeded randomness); `computed_on` is supplied.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Sequence, Tuple

#: The pre-registered feature names — changing this tuple is a new
#: pre-registration (P-R25), and the scan refuses to run on any other set.
FEATURES = ("rolling_vol", "log_price", "trailing_return")

#: What the set structurally cannot see with this vendor scope (R1).
GAPS = ("institutional_ownership: no data source",
        "analyst_coverage: no data source",
        "short_interest: no data source",
        "idiosyncratic decomposition: no fitted factor model")

VOL_WINDOW = 20      #: bars; a priori, one trading month
MOMENTUM_LAG = 12    #: bars back, skipping the most recent (a priori)
N_PERMUTATIONS = 199 #: a priori; p-value resolution 0.005


class LightScanMisuse(Exception):
    pass


@dataclass(frozen=True)
class ScanResult:
    instrument: str
    computed_on: str
    n_observations: int
    #: Spearman rank IC per pre-registered feature, in FEATURES order.
    ics: Tuple[float, ...]
    #: Seeded permutation p-values, same order.
    p_values: Tuple[float, ...]
    #: The attention signal: max |IC| across features.
    best_abs_ic: float
    best_feature: str
    gaps: Tuple[str, ...] = GAPS


def _ranks(xs: Sequence[float]) -> list:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _spearman(a: Sequence[float], b: Sequence[float]) -> float:
    ra, rb = _ranks(a), _ranks(b)
    n = len(ra)
    ma, mb = sum(ra) / n, sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = math.sqrt(sum((x - ma) ** 2 for x in ra))
    vb = math.sqrt(sum((y - mb) ** 2 for y in rb))
    if va == 0 or vb == 0:
        return 0.0
    return cov / (va * vb)


def light_scan(series: Sequence[Tuple[str, float]], *, instrument: str,
               computed_on: str, seed: int) -> ScanResult:
    """The L1 screen. `series` is the same [(iso_date, close), ...] the
    sentinel consumed — L1 costs one order more compute, zero more data."""
    n = len(series)
    min_needed = VOL_WINDOW + MOMENTUM_LAG + 30
    if n < min_needed:
        raise LightScanMisuse(
            f"{instrument}: {n} bars < {min_needed} needed for the "
            "pre-registered features — route to P-R9, do not scan less")

    closes = [c for _, c in series]
    rets = [math.log(closes[i] / closes[i - 1]) for i in range(1, n)]

    rows_x: dict = {f: [] for f in FEATURES}
    rows_y: list = []
    for t in range(VOL_WINDOW + MOMENTUM_LAG, len(rets) - 1):
        window = rets[t - VOL_WINDOW:t]
        mean = sum(window) / len(window)
        vol = math.sqrt(sum((r - mean) ** 2 for r in window)
                        / (len(window) - 1))
        rows_x["rolling_vol"].append(vol)
        rows_x["log_price"].append(math.log(closes[t + 1]))
        rows_x["trailing_return"].append(
            sum(rets[t - MOMENTUM_LAG:t - 1]))  # skips the most recent bar
        rows_y.append(rets[t + 1])

    ics = tuple(_spearman(rows_x[f], rows_y) for f in FEATURES)

    rng = random.Random(seed)
    exceed = [0] * len(FEATURES)
    for _ in range(N_PERMUTATIONS):
        shuffled = rows_y[:]
        rng.shuffle(shuffled)
        for i, f in enumerate(FEATURES):
            if abs(_spearman(rows_x[f], shuffled)) >= abs(ics[i]):
                exceed[i] += 1
    p_values = tuple((e + 1) / (N_PERMUTATIONS + 1) for e in exceed)

    best_i = max(range(len(FEATURES)), key=lambda i: abs(ics[i]))
    return ScanResult(instrument=instrument, computed_on=computed_on,
                      n_observations=len(rows_y), ics=ics, p_values=p_values,
                      best_abs_ic=abs(ics[best_i]),
                      best_feature=FEATURES[best_i])
