"""Pairing two dated series on the dates they share, and correlating them.

**MOVED HERE 2026-08-27 FROM `compliance/shortlist`, WHERE FIVE MODULES ACROSS
THREE PACKAGES WERE ALREADY REACHING FOR IT.** See the package docstring for
the measurement. Nothing about the behaviour changed in the move; the tests
that guarded it in its old home still guard it, and the callers still call the
same names.

WHY DATED KEYS ARE REQUIRED AND NOT MERELY ENCOURAGED
======================================================
A positional interface — two lists, truncated to a common length — was built
first and was WRONG. LSE and US venues keep different trading calendars and
instruments have different inception dates, so taking the last n of each pairs
observations from different days.

**Measured 2026-08-20 on the real screened universe, positional pairing
reported rho-bar 0.449 where the date-aligned figure was 0.619.** The error
flatters diversification — it makes a set look more independent than it is,
which is the direction that lets a universe through a breadth requirement it
should fail. Requiring a mapping makes the misalignment unrepresentable rather
than merely discouraged, which is why the refusal below is a hard error and
not a warning.

DETERMINISM
===========
No clock, no randomness, no I/O. Pairs are yielded in sorted key order.
"""

from __future__ import annotations

import math
from typing import Optional, Sequence


class SeriesMisaligned(ValueError):
    """A series was offered in a form that can only be aligned by position."""


def aligned_observations(series: dict, *, min_overlap: int):
    """Yield `(sym_a, sym_b, dates, a_values, b_values)` for every usable pair.

    `series` maps symbol -> {date_key: value}. Pairs sharing fewer than
    `min_overlap` dated observations are skipped silently — the caller decides
    what too-few means for its own question, and there is no default here
    precisely so that no caller inherits a floor chosen for a different
    quantity.

    Returns the OBSERVATIONS rather than a coefficient because callers do
    different things with them: `pearson` over all of them, or over the subset
    where both legs sit below a threshold. A function returning only rho has
    already discarded what the second caller needs, which is how a second
    alignment implementation gets written.
    """
    keys = sorted(series)
    for sym, obs in series.items():
        if not hasattr(obs, "keys"):
            raise SeriesMisaligned(
                f"{sym}: values must be a mapping of date -> value, not a "
                "bare sequence. A sequence can only be aligned by position, "
                "which pairs different dates across venues with different "
                "trading calendars.")
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a_all, b_all = series[keys[i]], series[keys[j]]
            shared = sorted(set(a_all) & set(b_all))
            if len(shared) < min_overlap:
                continue
            a = [float(a_all[d]) for d in shared]
            b = [float(b_all[d]) for d in shared]
            yield keys[i], keys[j], shared, a, b


def pearson(a: Sequence[float], b: Sequence[float]) -> Optional[float]:
    """Pearson correlation of two equal-length sequences, or None.

    **None, never 0.0, where either leg has zero variance.** That state is
    'not measured', and reporting it as zero would claim independence for two
    series nobody could compare — the same error class as reporting a
    correlation for a pair with three shared observations.
    """
    n = len(a)
    if n < 2:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((x - mb) ** 2 for x in b)
    if va <= 0 or vb <= 0:
        return None
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return cov / math.sqrt(va * vb)


def quantile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated quantile. Deterministic, and no numpy dependency.

    Moved here from `research/tail_correlation` in the same act: it is
    arithmetic with no opinion about trading, and leaving it beside the tail
    estimator would have made the next caller write a second one.
    """
    if not values:
        raise SeriesMisaligned("no values to take a quantile of")
    if not 0.0 <= q <= 1.0:
        raise SeriesMisaligned(f"quantile {q} is outside [0, 1]")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    k = (len(ordered) - 1) * q
    low = int(k)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (k - low)
