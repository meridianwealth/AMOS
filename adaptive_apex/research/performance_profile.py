"""CL-49 — the performance profile a judged row carries: RECORDED, never SELECTS.

THE GAP, NAMED BEFORE THE BUILD (R3). The creation judge computes a held-out
Sharpe, the moments MinTRL consumes, a drawdown and a closed-trade ledger, and
writes none of them: its row carries a deflated score, ratios and door
verdicts. A learner that wants to compare two variants on drawdown shape,
duration or win/loss profile (CL-44) has nothing to compare, and every
measurement of the loop's output has to re-run the judge — which, on the
holdout, is a re-read.

WHAT THIS IS. One function, `profile`, over ONE window of per-bar returns,
returning the fields the graded research says a Sharpe cannot be read
without (research/R-F09-loop-record.md section 2):

  n, mean, sd            Lo 2002 (A): a Sharpe is not invertible without n,
                         and an annualised one not without rho1
  sharpe                 PER BAR, the primary figure. `sharpe_annualised` is
                         DERIVED beside it with its method named
  lag1_autocorrelation   Lo 2002 (A); Bailey & Lopez de Prado 2015 (A):
                         serial correlation dominates time under water
  skewness, kurtosis     Bailey & Lopez de Prado 2012 (A): PSR/MinTRL take
                         them. kurtosis is RAW (a Normal is 3.0) — the
                         paper's own code reads (gamma4 - 1)/4 — and the
                         convention is a field, not a comment
  max_drawdown           with n and bars_per_year BESIDE it: Magdon-Ismail
                         et al. 2004 (A) prove E[MDD] grows with T (log,
                         sqrt or linear in T by the sign of the drift), so a
                         drawdown without its window is not comparable
  time_under_water_bars  the longest stretch below a running peak
  hit_ratio, avg_win, avg_loss, avg_holding_bars   per CLOSED TRADE

NOT Sortino, Calmar or Omega: they share Sharpe's numerator and rank with it
at Spearman 0.99 and above (Ornelas, Silva Junior & Fernandes 2012, A), and
every one of them is recomputable from mean, sd and the drawdown recorded
here. Storing them is R-002's shape — a second copy of a derived number.

WHY NOTHING HERE MAY SELECT. Measured, `scripts/mc_f09_loop_record.py`: with
four ratios at rank correlation 0.99, passing on ANY of them at its own
calibrated 5% bar passes 6.4% to 6.7% of null worlds — a 30% inflation from
choice alone. Simmons, Nelson & Simonsohn 2011 (A): the less correlated the
measures, the worse — and hit ratio, holding period and time under water are
the weakly correlated ones here. So the block carries `gates: False`, and a
test holds that the judge's `final` reads nothing from it. Making any field a
gate is a ruling (CL-49's own row).

UNITS. The creation loop's returns are per-bar LOG returns, net of the
charged cost (`run_specifications.single_returns`). The drawdown is therefore
the fall of the cumulative log path from its running peak, reported as the
fraction of equity lost: 1 - exp(-fall). A trade's return is the log of its
exit fill over its entry fill, costs inside the fills (`trades_for`).

Pure: no clock, no store, no randomness.
"""
from __future__ import annotations

import math
from typing import Dict, List, Mapping, Optional, Sequence

#: The record's convention, carried on every profile so a reader never has
#: to guess which moment estimator or which kurtosis it is looking at.
CONVENTION = {
    "returns": "per-bar log returns, net of the charged cost",
    "sharpe": "mean / sample sd (ddof 1), per bar — the judge's own estimator",
    "sharpe_annualised": ("sharpe x sqrt(bars_per_year): the iid scaling, "
                          "invalid under serial correlation (Lo 2002) — read "
                          "lag1_autocorrelation beside it"),
    "moments": ("population moments (ddof 0); kurtosis RAW, a Normal is 3.0 — "
                "the convention MinTRL consumes (Bailey & Lopez de Prado 2012)"),
    "max_drawdown": ("1 - exp(-largest fall of the cumulative log path from "
                     "its running peak, the start counting as a peak); not "
                     "comparable across windows without n (Magdon-Ismail et "
                     "al. 2004)"),
    "trades": ("closed round trips entered inside the window; log(exit fill / "
               "entry fill), costs in the fills; a trade at or below zero is a "
               "loss"),
}

ROLE = ("RECORDED: describes the window; selects nothing. Making any field a "
        "gate is a ruling (CL-49)")


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs)


def _sharpe(xs: Sequence[float]) -> Optional[float]:
    """The judge's estimator exactly (`loop_background.sharpe`), except that a
    zero variance is None — the loop's 0.0 there is a stand-in, not a figure."""
    if len(xs) < 2:
        return None
    m = _mean(xs)
    v = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    return m / math.sqrt(v) if v > 0 else None


def _moments(xs: Sequence[float]):
    """(skewness, raw kurtosis) by population moments — `loop_background.
    moments` exactly, except a zero variance is (None, None) rather than the
    loop's (0.0, 3.0) stand-in."""
    n = len(xs)
    if n < 2:
        return None, None
    m = _mean(xs)
    v = sum((x - m) ** 2 for x in xs) / n
    if v <= 0:
        return None, None
    sd = math.sqrt(v)
    return (sum((x - m) ** 3 for x in xs) / n / sd ** 3,
            sum((x - m) ** 4 for x in xs) / n / sd ** 4)


def _lag1(xs: Sequence[float]) -> Optional[float]:
    if len(xs) < 3:
        return None
    m = _mean(xs)
    den = sum((x - m) ** 2 for x in xs)
    if den <= 0:
        return None
    return sum((xs[i] - m) * (xs[i - 1] - m) for i in range(1, len(xs))) / den


def drawdown_path(returns: Sequence[float]) -> Dict[str, object]:
    """The largest fall and the longest time under water of a log-return path.

    The start counts as a peak (equity 1.0 before the first bar), so a window
    that only ever falls has a drawdown from its first bar, not zero."""
    cum = peak = 0.0
    worst = 0.0
    worst_len = run = longest = 0
    start_of_run = 0
    for i, r in enumerate(returns):
        cum += r
        if cum >= peak:
            peak = cum
            run = 0
            continue
        if run == 0:
            start_of_run = i
        run += 1
        longest = max(longest, run)
        fall = peak - cum
        if fall > worst:
            worst = fall
            worst_len = i - start_of_run + 1
    return {"max_drawdown": 1.0 - math.exp(-worst),
            "max_drawdown_log": worst,
            "max_drawdown_bars": worst_len,
            "time_under_water_bars": longest,
            "under_water_at_end": run > 0}


def trade_stats(trade_returns: Sequence[float],
                holding_bars: Sequence[int]) -> Dict[str, object]:
    n = len(trade_returns)
    if n == 0:
        return {"trades": 0, "hit_ratio": None, "avg_win": None,
                "avg_loss": None, "avg_holding_bars": None}
    wins = [r for r in trade_returns if r > 0]
    losses = [r for r in trade_returns if r <= 0]
    return {"trades": n,
            "hit_ratio": len(wins) / n,
            "avg_win": _mean(wins) if wins else None,
            "avg_loss": _mean(losses) if losses else None,
            "avg_holding_bars": (_mean(holding_bars)
                                 if holding_bars else None)}


def trades_in_window(trades: Sequence[Mapping], dates: Sequence[str], *,
                     first: str, last: str):
    """(log returns, holding bars) of the trades ENTERED inside [first, last].

    `trades` are `run_specifications.trades_for` rows, whose indexes point
    into the series whose dates are `dates`. A trade entered inside the
    window and closed after it is kept whole: the window chose to enter it."""
    rets: List[float] = []
    holds: List[int] = []
    for t in trades:
        i, j = int(t["entry_bar_index"]), int(t["exit_bar_index"])
        if not (0 <= i < len(dates)) or not (first <= dates[i] <= last):
            continue
        e, x = float(t["entry_fill_price"]), float(t["exit_fill_price"])
        if e <= 0 or x <= 0:
            continue
        rets.append(math.log(x / e))
        holds.append(j - i)
    return rets, holds


def profile(returns: Sequence[float], *, bars_per_year: float,
            interval: Optional[str] = None,
            trade_returns: Optional[Sequence[float]] = None,
            holding_bars: Optional[Sequence[int]] = None,
            window: str = "") -> Dict[str, object]:
    """The profile of ONE window. Every figure that cannot be computed is None
    with the window's n beside it, never a stand-in value."""
    xs = [float(r) for r in returns]
    n = len(xs)
    out: Dict[str, object] = {"window": window, "n": n,
                              "bars_per_year": bars_per_year,
                              "interval": interval}
    if n == 0:
        out["empty"] = True
        return out
    mean = _mean(xs)
    sd = (math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1))
          if n > 1 else None)
    sr = _sharpe(xs)
    skew, kurt = _moments(xs)
    out.update({
        "mean": mean, "sd": sd, "sharpe": sr,
        "sharpe_annualised": (sr * math.sqrt(bars_per_year)
                              if sr is not None else None),
        "lag1_autocorrelation": _lag1(xs),
        "skewness": skew, "kurtosis": kurt, "kurtosis_convention": "raw",
    })
    out.update(drawdown_path(xs))
    if trade_returns is not None:
        out.update(trade_stats(list(trade_returns), list(holding_bars or [])))
    return out


def record(*, development: Mapping, holdout: Mapping) -> Dict[str, object]:
    """The block a judged row carries."""
    return {"role": ROLE, "gates": False, "convention": CONVENTION,
            "development": dict(development), "holdout": dict(holdout)}
