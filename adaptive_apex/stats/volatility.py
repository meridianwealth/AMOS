"""OHLC volatility estimators — range-based, drift-aware, dependency-free.

**THE GAP.** The estate's only volatility estimator was close-to-close sample
standard deviation (`_rolling_std`, one of four OHLC fields). The bar data
carries open, high and low, and nothing read them — throwing away the
intra-bar range that range-based estimators exist to use.

THE TWO ESTIMATORS, AND WHEN EACH APPLIES
==========================================
**Rogers & Satchell (1991).** Per-bar variance
`ln(H/O)*ln(H/C) + ln(L/O)*ln(L/C)`, averaged over the window. Its defining
property is DRIFT INDEPENDENCE: it stays unbiased when the market trends,
where earlier range estimators assume a zero mean. It does NOT see the gap
between one bar's close and the next bar's open — which is exactly right for
a market that never closes, where there is no overnight to miss.

**Yang & Zhang (2000).** `sigma^2 = sigma_overnight^2 + k*sigma_open_close^2
+ (1-k)*sigma_rs^2` with `k = 0.34 / (1.34 + (N+1)/(N-1))`. The
minimum-variance unbiased combination for a market WITH opening jumps: the
overnight term catches the gap, the Rogers-Satchell term keeps drift
independence, and k was derived by the authors to minimise the estimator's
own variance — their proof that k can never reach zero or one is the proof
that neither close-to-close nor Rogers-Satchell alone is minimum-variance.

Both peer-reviewed and replicated; the formulas here transcribe the published
definitions and the tests pin the degenerate cases (a bar with no range has
zero RS variance; doubled prices change nothing — scale invariance).

WHAT THIS MODULE DOES NOT DECIDE
=================================
Which estimator a given market gets. That is a calling-layer policy (session
markets take Yang-Zhang, 24/7 markets take Rogers-Satchell, per the
specification ensemble's own rule) and policies do not live in this package —
this is arithmetic that would be identical in any estate.

Estimates are PER-BAR variance; callers annualise, or not, at their own
boundary. Returning annualised figures here would bake a bars-per-year
constant into a leaf package.
"""

from __future__ import annotations

import math
from typing import Sequence


class VolatilityMisuse(ValueError):
    """The estimator was asked for a number it cannot honestly produce."""


def _check_bars(bars: Sequence, minimum: int) -> None:
    if len(bars) < minimum:
        raise VolatilityMisuse(
            f"{len(bars)} bars is below the minimum of {minimum}; a variance "
            "from fewer observations is noise wearing an estimator's name")
    for i, bar in enumerate(bars):
        o, h, l, c = bar
        if not (0 < o and 0 < l <= min(o, c, h) and max(o, c, l) <= h):
            raise VolatilityMisuse(
                f"bar[{i}] = (O={o}, H={h}, L={l}, C={c}) is not a valid OHLC "
                "bar: prices must be positive with L <= O,C <= H. A malformed "
                "bar silently corrupts every window that contains it.")


def rogers_satchell(bars: Sequence, *, min_bars: int = 20) -> float:
    """Per-bar Rogers-Satchell variance over `bars` of (O, H, L, C).

    Drift-independent; blind to overnight gaps — the right tool where there
    is no overnight.
    """
    _check_bars(bars, min_bars)
    total = 0.0
    for o, h, l, c in bars:
        total += (math.log(h / o) * math.log(h / c)
                  + math.log(l / o) * math.log(l / c))
    return total / len(bars)


def yang_zhang(bars: Sequence, *, min_bars: int = 20) -> float:
    """Per-bar Yang-Zhang variance over `bars` of (O, H, L, C).

    Needs consecutive bars: the overnight term is ln(O_t / C_{t-1}), so the
    first bar seeds and does not contribute a term.
    """
    _check_bars(bars, min_bars + 1)
    n = len(bars) - 1
    overnight = [math.log(bars[i][0] / bars[i - 1][3])
                 for i in range(1, len(bars))]
    open_close = [math.log(c / o) for o, _h, _l, c in bars[1:]]

    def _var(xs):
        m = sum(xs) / len(xs)
        return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)

    sigma_o = _var(overnight)
    sigma_c = _var(open_close)
    sigma_rs = rogers_satchell(bars[1:], min_bars=min_bars)
    k = 0.34 / (1.34 + (n + 1) / (n - 1))
    return sigma_o + k * sigma_c + (1.0 - k) * sigma_rs
