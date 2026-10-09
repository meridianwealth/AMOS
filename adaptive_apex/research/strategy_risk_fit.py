"""How well the ruled throttles MANAGE one strategy — the drawdown door, transformed.

**WHY THIS EXISTS (R3, the gap named before the build).** Addendum 622 retired
`drawdown_envelope` because it tested `p95 <= max(closed_form, p95)` and could
not fail (0 of 5,462). Hussain made the retirement conditional on a re-raise
when a real loss limit was ruled; addendum 665 ruled it (L = 30% of each
venue's GBP 10,000). Asked whether the door should return, he asked instead
(2026-10-09) to **"upgrade and transform the check ... to check the thresholds
per strategy and how well do they manage"**. What the estate lacked: nothing
asked, before a strategy is admitted, whether the throttles that will govern
it — R-CL-16's calculated stop-out and addendum 151's ladder (exposure halved
at ½, quartered at ¾, zero AT the limit; `testing/risk_switches.py`) — actually
manage THIS strategy, or merely cost it money, or stop it out while its edge
is intact. The live switches act on a strategy with no record of how they
would have behaved on it.

**WHAT THE RESEARCH DECIDED** (`research/R-RISKFIT-per-strategy-throttles.md`):

* Kaminski & Lo, *When do stop-loss rules stop losses?*, J. Financial Markets
  2014 (A, read from source; **the source arguing against throttles**): under
  a random walk a stop-loss *"will always reduce the portfolio's expected
  return"*; under momentum *"the stopping premium can be positive and is
  directly proportional to the magnitude of return persistence"*. So whether
  the ladder HELPS depends on the strategy's own loss persistence — a property
  measurable per strategy, which is exactly what this module measures.
* López de Prado, *Determining Optimal Trading Rules without Backtesting*
  (2014, A): *"Calibrating a trading rule using a historical simulation ...
  contributes to backtest overfitting"*. So **no threshold is tuned here**: the
  limit is R-CL-16's calculated one and the ladder is addendum 151's. This
  module MEASURES the ruled rule on the strategy; it never searches for a
  better one.
* Bailey & López de Prado, *Drawdown-based stop-outs and the triple penance
  rule* (J. Risk 2015, A; CITED from its abstract, not quoted): ignoring serial
  correlation understates downside by as much as 70%. So the paths are a
  STATIONARY BLOCK bootstrap (the estate's own, `hansen_spa`), which keeps the
  persistence the premium depends on; an iid shuffle would erase it (planted
  and shown in `scripts/mc_strategy_risk_fit.py`).

**WHAT IT REPORTS, per strategy, on its DEVELOPMENT window only:**

* `stop_out_rate` — share of resampled forward paths in which the ladder
  drives the strategy to zero exposure (the retirement R-CL-16 hands on). For
  a strategy whose edge is real this is the ladder's false-kill rate.
* `maxdd_p95_unmanaged` / `maxdd_p95_managed` — the drawdown the ladder saves.
* `stopping_premium` — Kaminski & Lo's quantity: mean per-period return
  managed minus unmanaged, annualised, with a 95% interval across paths, and
  the `verdict` it implies: ADDS (interval above zero), COSTS (below zero) or
  NEUTRAL.
* `loss_persistence` — lag-1 autocorrelation of the dev returns, the driver
  the theory names, so a reader can see WHY the verdict came out as it did.

**SHADOW.** `gates` is the literal False. Whether any of this becomes a door,
and at what bar, is Hussain's: it re-opens R-CL-15, and R-CL-31 brings it to
him. Nothing here reads L — the strategy-level ladder runs on the strategy's
own limit, which is what the live switches use.

DETERMINISM: seeded; no clock; no I/O.
"""
from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass
from typing import Optional, Sequence

from adaptive_apex.research.hansen_spa import _stationary_bootstrap_indices
from adaptive_apex.testing.risk_switches import evaluate_risk_tier

#: The fewest development returns this measures on. REUSED, not chosen:
#: `monte_carlo.path_risk`'s own floor for a drawdown distribution.
MIN_PERIODS = 100
#: Paths. Chosen a priori for cost (the judge runs per cell); the premium's
#: interval is reported so a reader sees the resolution this buys.
DEFAULT_PATHS = 400
#: Mean block length. REUSED: `monte_carlo.DEFAULT_BLOCK` (17), the estate's
#: stationary-bootstrap default, raised to the strategy's max holding period
#: when that is longer so one trade is never cut in half by a block edge.
DEFAULT_BLOCK = 17.0
#: z for the premium's two-sided 95% interval — the estate's ruled
#: confidence (R-CL-16, PSR 0.95), reused.
Z_95 = 1.959963984540054

GATES = False


class RiskFitMisuse(Exception):
    """Asked on inputs that cannot honestly answer."""


@dataclass(frozen=True)
class RiskFit:
    limit: float
    horizon: int
    paths: int
    block_length: float
    stop_out_rate: float
    halved_rate: float
    maxdd_p95_unmanaged: float
    maxdd_p95_managed: float
    stopping_premium: float
    premium_lo: float
    premium_hi: float
    sharpe_unmanaged: Optional[float]
    sharpe_managed: Optional[float]
    loss_persistence: Optional[float]
    verdict: str
    gates: bool = GATES
    basis: str = ""

    def as_record(self) -> dict:
        return asdict(self)


def _lag1(x: Sequence[float]) -> Optional[float]:
    n = len(x)
    if n < 3:
        return None
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x)
    if v <= 0:
        return None
    return sum((x[i] - m) * (x[i - 1] - m) for i in range(1, n)) / v


def _sharpe(x: Sequence[float]) -> Optional[float]:
    n = len(x)
    if n < 2:
        return None
    m = sum(x) / n
    v = sum((a - m) ** 2 for a in x) / (n - 1)
    return m / math.sqrt(v) if v > 0 else None


def manage(returns: Sequence[float], *, limit: float) -> tuple:
    """Run the ruled ladder over one path of LOG returns.

    Exposure for bar t is decided from the managed equity's drawdown at the
    END of bar t-1 — the live switch's information, never the bar it trades
    on. Returns (managed returns, stopped, ever_halved). Once the ladder reaches
    zero the strategy is stopped for the rest of the path: zero is R-CL-16's
    retirement, not a pause.
    """
    lvl, peak, mult = 1.0, 1.0, 1.0
    out, stopped, halved = [], False, False
    for r in returns:
        if stopped:
            out.append(0.0)
            continue
        g = mult * r
        out.append(g)
        lvl *= math.exp(g)
        peak = max(peak, lvl)
        dd = (peak - lvl) / peak if peak > 0 else 0.0
        mult = evaluate_risk_tier(book_drawdown=dd, ruled_dd_limit=limit,
                                  es_used_fraction=0.0).multiplier
        halved = halved or mult < 1.0
        if mult == 0.0:
            stopped = True
    return out, stopped, halved


def _maxdd(x: Sequence[float]) -> float:
    lvl, peak, dd = 1.0, 1.0, 0.0
    for r in x:
        lvl *= math.exp(r)
        peak = max(peak, lvl)
        dd = max(dd, (peak - lvl) / peak)
    return dd


def measure(dev_returns: Sequence[float], *, limit: float, horizon: int,
            periods_per_year: float, seed: int,
            paths: int = DEFAULT_PATHS,
            block_length: float = DEFAULT_BLOCK) -> RiskFit:
    """The ruled ladder on `paths` resampled forward paths of `horizon` bars.

    `limit` is the strategy's OWN calculated stop-out (R-CL-16's
    `binding_loss`), as the live switches use it.
    """
    rets = [float(r) for r in dev_returns]
    if len(rets) < MIN_PERIODS:
        raise RiskFitMisuse(f"{len(rets)} development returns; a drawdown "
                            f"distribution needs {MIN_PERIODS}")
    if not (limit > 0 and math.isfinite(limit)):
        raise RiskFitMisuse(f"limit {limit!r}: the ladder needs a finite, "
                            "positive stop-out to step against")
    if horizon < 2 or paths < 20:
        raise RiskFitMisuse("horizon >= 2 and paths >= 20 are required")
    n = len(rets)
    rng = random.Random(seed)
    stops = halves = 0
    dd_u, dd_m, diffs = [], [], []
    pool_u, pool_m = [], []
    for _ in range(paths):
        idx = []
        while len(idx) < horizon:
            idx.extend(_stationary_bootstrap_indices(n, block_length, rng))
        path = [rets[i] for i in idx[:horizon]]
        man, stopped, halved = manage(path, limit=limit)
        stops += stopped
        halves += halved
        dd_u.append(_maxdd(path))
        dd_m.append(_maxdd(man))
        diffs.append((sum(man) - sum(path)) / horizon)
        pool_u.append(sum(path) / horizon)
        pool_m.append(sum(man) / horizon)
    dd_u.sort(); dd_m.sort()
    q = lambda v: v[min(len(v) - 1, int(0.95 * len(v)))]      # noqa: E731
    mean = sum(diffs) / paths
    sd = math.sqrt(sum((d - mean) ** 2 for d in diffs) / (paths - 1))
    half = Z_95 * sd / math.sqrt(paths)
    ann = periods_per_year
    lo, hi = (mean - half) * ann, (mean + half) * ann
    verdict = "ADDS" if lo > 0 else "COSTS" if hi < 0 else "NEUTRAL"
    su, sm = _sharpe(pool_u), _sharpe(pool_m)
    return RiskFit(
        limit=limit, horizon=horizon, paths=paths, block_length=block_length,
        stop_out_rate=stops / paths, halved_rate=halves / paths,
        maxdd_p95_unmanaged=q(dd_u), maxdd_p95_managed=q(dd_m),
        stopping_premium=mean * ann, premium_lo=lo, premium_hi=hi,
        sharpe_unmanaged=su, sharpe_managed=sm,
        loss_persistence=_lag1(rets), verdict=verdict,
        basis=(f"ruled ladder (addendum 151) on the strategy's own R-CL-16 "
               f"limit {limit:.4f}; {paths} stationary-block paths (mean "
               f"block {block_length:g}) of {horizon} bars from {n} dev "
               "returns; premium annualised, 95% interval across paths"))


def shadow_record(dev_returns: Sequence[float], *, limit: Optional[float],
                  horizon: int, periods_per_year: float, seed: int,
                  max_hold_bars: Optional[float] = None,
                  why_no_limit: str = "") -> dict:
    """The judged-row record: the measurement, or the reason there is none.

    Never raises — a shadow reading may not take the judge down (the F01
    rule); a refusal is RECORDED as one.
    """
    base = {"gates": GATES, "ruling": "R-CL-31 re-raise, transformed at "
            "Hussain's direction 2026-10-09; shadow until ruled"}
    if limit is None:
        return {**base, "verdict": "UNMEASURED",
                "reason": why_no_limit or "no calculated stop-out for this "
                                          "strategy, so no ladder to run"}
    block = max(DEFAULT_BLOCK, float(max_hold_bars or 0))
    try:
        fit = measure(dev_returns, limit=limit, horizon=horizon,
                      periods_per_year=periods_per_year, seed=seed,
                      block_length=block)
    except RiskFitMisuse as exc:
        return {**base, "verdict": "UNMEASURED", "reason": str(exc)}
    return {**base, **fit.as_record()}
