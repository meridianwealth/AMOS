"""The drawdown a strategy may not exceed — CALCULATED from its own moments,
never chosen.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-16 rules the drawdown limit as
*"the strategy's own maximum-loss quantile at 95%, from mean, volatility AND
serial correlation (Bailey & López de Prado stop-out framework)"* plus the
triple-penance time quantile, recomputed with every running-score update, with
broker margin as a hard floor. R-CL-19 adds the tail safety: *"every
closed-form quantile is cross-checked against a block-bootstrap quantile from
the strategy's own trades; the WORSE of the two is used."*

None of it existed. `research/monte_carlo.path_risk` supplies the bootstrap
HALF — the resampled drawdown distribution — and nothing supplied the
closed-form half, the time quantile, or the worse-of comparison. The word
"penance" appears nowhere in the estate outside the ruling's own text.

THE SOURCE, AND WHAT IS TAKEN FROM IT
======================================
Bailey & López de Prado, *"Drawdown-Based Stop-Outs and the Triple Penance
Rule"* (2014). **Grade A.** Two results are used:

* **The quantile-loss path.** Model per-period returns as AR(1) — mean mu,
  innovation sd sigma, first-lag autocorrelation phi — and take the alpha
  quantile of CUMULATIVE performance at each horizon:
  `Q_alpha(T) = E[X_T] + z_alpha * sd(X_T)`. With mu > 0 this curve falls,
  bottoms, and recovers; its minimum is **MaxQL**, the maximum quantile loss,
  and its argmin `t*` is the time taken to accumulate it.
* **The triple penance rule.** Under the framework's assumptions, recovery
  from MaxQL takes about three times as long as reaching it, so time under
  water beyond `t* + 3*t*` is *"falsified, not unlucky"* — the ruling's own
  words. The ruling states the bound as 3x and the ruling is binding as
  written; the exact zero-crossing of `Q_alpha` is also reported, because
  under serial correlation the two differ and a reader should see by how much.

**THE MOMENTS ARE COMPUTED RECURSIVELY, NOT TRANSCRIBED.** The paper gives
closed forms for `E[X_T]` and `Var(X_T)` under AR(1); transcribing them risks
a sign or an index, and a wrong closed form looks exactly like a right one.
Instead the mean recursion `E[x_t] = (1-phi)*mu + phi*E[x_(t-1)]` is iterated
directly, and the variance uses the stationary AR(1) covariance
`Cov(x_i, x_j) = var_x * phi^|i-j|` summed exactly. Both are the model's
definition rather than a derived formula, so there is nothing to mistranscribe
— and the IID special case (phi = 0) collapses to the textbook
`T*mu + z*sigma*sqrt(T)`, which the tests pin.

WHY SERIAL CORRELATION IS NOT OPTIONAL
=======================================
Positive autocorrelation makes bad runs cluster, deepening the loss quantile
beyond what IID assumes. The ruling names it because leaving it out fails in
the unsafe direction: an IID limit on autocorrelated returns is too tight a
bound on the DOWNSIDE estimate — it under-forecasts the drawdown a healthy
strategy can produce, then retires healthy strategies for ordinary luck. The
worse-of rule with the bootstrap covers the same risk from the other side.

THE DOOR, AND THE WORSE-OF RULE
================================
Gate 1's fourth door (R-CL-15): the 95th-percentile drawdown from trade-order
resampling must sit INSIDE the calculated limit. The limit itself is
`worse_of(closed_form MaxQL, bootstrap p95)` per R-CL-19 — "worse" meaning the
DEEPER loss, so the strategy is judged against the more pessimistic of the two
estimates and a thin-tailed model cannot loosen what the data already showed.

*Dated note, 2026-10-08 (F02, CL-02, addendum 622):* ~~Gate 1's fourth door~~ —
RETIRED as a door. With no `hard_floor` supplied the comparison above is
`p95 <= max(closed_form, p95)`, true by construction: 0 FAILED in 5,462
judged rows. This module is UNCHANGED and still runs on every judged row —
the limit is the live stop-out (`testing/stopout_distance.py`,
`testing/risk_switches.py`), the reading feeds F28's bad-luck dial, and it is
recorded as `robustness_gate`'s retired record so that `R-CL-31` (the re-raise
Hussain ruled, on a real loss limit for this book) has its evidence. A real
limit enters as `hard_floor`, which is the slot `door_passes` already has.

DETERMINISM
===========
No clock, no randomness here; the bootstrap half arrives as a number from
`path_risk`, which takes an explicit seed. The time grid is bounded and
stated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.research.deflated_sharpe import _norm_ppf

#: The confidence for the loss and time quantiles.
#:
#: R1 — BASIS: **primary source cited.** The 95% of Bailey & López de Prado
#: (2012, 2014), adopted, the same level as MinTRL's. *(Corrected 2026-12-02,
#: CL-106 / R-CL106-1, provisional: this comment quoted R-CL-16 as stating the
#: level; the register text of R-CL-16 states none.)*
DRAWDOWN_CONFIDENCE = 0.95

#: The penance multiple: recovery takes this many times the fall.
#:
#: R1 — BASIS: **primary source cited** — the triple penance rule (Bailey &
#: López de Prado 2014), and R-CL-16 states the bound as 3x in terms. The
#: exact zero-crossing under serial correlation is reported beside it.
PENANCE_MULTIPLE = 3.0

#: Longest horizon, in bars, the quantile path is traced over.
#:
#: R1 — BASIS: **chosen a priori.** Twenty years of daily bars. A strategy
#: whose quantile path has not bottomed within that horizon has no meaningful
#: stop-out on any evidence this estate could hold, and the refusal below says
#: so rather than extrapolating.
MAX_HORIZON_BARS = 5040


class DrawdownLimitMisuse(Exception):
    """The limit was asked for under conditions where none exists."""


@dataclass(frozen=True)
class DrawdownLimit:
    """R-CL-16's calculated limit, both halves, and the worse-of verdict."""

    #: Closed-form maximum quantile loss, as a POSITIVE fraction.
    closed_form_loss: float
    #: Bars to accumulate it.
    bars_to_loss: int
    #: The triple-penance time bound: `bars_to_loss * (1 + PENANCE_MULTIPLE)`.
    time_under_water_limit_bars: float
    #: Where `Q_alpha` actually re-crosses zero — the exact recovery horizon,
    #: which equals the penance bound only in the IID case. None where it has
    #: not recovered within MAX_HORIZON_BARS.
    exact_recovery_bars: Optional[int]
    #: The bootstrap p95 drawdown, where supplied.
    bootstrap_loss: Optional[float]
    #: **The limit the door uses**: the deeper of the two losses.
    binding_loss: float
    #: Which half was worse — "closed_form" or "bootstrap".
    binding_source: str
    #: The AR(1) moments the closed form rests on, for the record.
    mean: float
    innovation_sd: float
    autocorrelation: float

    def door_passes(self, *, resampled_p95_drawdown: float,
                    hard_floor: Optional[float] = None) -> bool:
        """Gate 1's fourth door: the resampled p95 inside the binding limit.

        `hard_floor` is broker margin — R-CL-16 calls it "a fact, not a rule"
        — and where supplied it binds if TIGHTER than the calculated limit,
        never if looser: a calculation cannot relax what the broker will
        actually do.
        """
        limit = self.binding_loss
        if hard_floor is not None:
            if hard_floor <= 0:
                raise DrawdownLimitMisuse(
                    f"a hard floor of {hard_floor} is not a loss fraction")
            limit = min(limit, hard_floor)
        return resampled_p95_drawdown <= limit


def ar1_moments(returns: Sequence[float]) -> tuple:
    """(mean, innovation sd, lag-1 autocorrelation) of a return series."""
    n = len(returns)
    if n < 100:
        raise DrawdownLimitMisuse(
            f"{n} periods is too few to estimate serial correlation; the "
            "same floor path_risk applies, for the same reason — a phi from "
            "thirty points is noise wearing a parameter's name.")
    mu = sum(returns) / n
    dev = [r - mu for r in returns]
    var = sum(d * d for d in dev) / (n - 1)
    if var <= 0:
        raise DrawdownLimitMisuse(
            "zero variance: a constant series has no drawdown distribution "
            "and no limit is derivable from it")
    cov1 = sum(dev[i] * dev[i + 1] for i in range(n - 1)) / (n - 1)
    phi = max(-0.99, min(0.99, cov1 / var))
    innovation_var = var * (1.0 - phi * phi)
    return mu, math.sqrt(max(innovation_var, 1e-18)), phi


def quantile_loss_path(*, mean: float, innovation_sd: float,
                       autocorrelation: float,
                       confidence: float = DRAWDOWN_CONFIDENCE,
                       max_horizon: int = MAX_HORIZON_BARS) -> tuple:
    """(MaxQL as a positive fraction, bars to reach it, exact recovery bars).

    Traces `Q_alpha(T) = E[X_T] + z_alpha * sd(X_T)` under AR(1), iterating
    the model's own recursions. Refuses a non-positive mean: with mu <= 0 the
    quantile path never recovers, no maximum loss exists short of everything,
    and a "limit" reported from it would be an arbitrary point on a falling
    line.
    """
    if not 0.0 < confidence < 1.0:
        raise DrawdownLimitMisuse(f"confidence {confidence} is not in (0, 1)")
    if mean <= 0:
        raise DrawdownLimitMisuse(
            f"mean {mean:.6f} is not positive: the quantile path never "
            "recovers, so no maximum quantile loss exists — 'never', not a "
            "deep limit.")
    z = _norm_ppf(1.0 - confidence)          # negative tail, e.g. -1.645
    phi = autocorrelation
    var_x = innovation_sd ** 2 / (1.0 - phi * phi)

    # E[X_T] by iterating E[x_t] = (1-phi)*mu + phi*E[x_{t-1}], seeded at mu.
    # Var(X_T) = var_x * [T + 2 * sum_{k=1}^{T-1} (T-k) * phi^k], accumulated
    # incrementally so the loop stays linear.
    expected_step = mean
    cum_mean = 0.0
    phi_pow_sum = 0.0        # sum_{k=1}^{T-1} phi^k
    weighted_sum = 0.0       # sum_{k=1}^{T-1} (T-k) phi^k, updated per step
    lowest = 0.0
    lowest_at = 0
    recovery = None
    for t in range(1, max_horizon + 1):
        expected_step = (1.0 - phi) * mean + phi * expected_step
        cum_mean += expected_step
        if t > 1:
            phi_pow_sum = phi * (phi_pow_sum + 1.0)
            weighted_sum += phi_pow_sum
        cum_var = var_x * (t + 2.0 * weighted_sum)
        q = cum_mean + z * math.sqrt(cum_var)
        if q < lowest:
            lowest, lowest_at = q, t
        elif lowest_at and q >= 0.0 and recovery is None:
            recovery = t
            break
    if lowest_at == 0:
        raise DrawdownLimitMisuse(
            "the quantile path never went below zero — the confidence and "
            "moments imply no loss at all, which no real strategy exhibits; "
            "check the inputs' units.")
    if lowest_at == max_horizon:
        raise DrawdownLimitMisuse(
            f"the quantile path was still falling at {max_horizon} bars; no "
            "stop-out exists on any horizon this estate could hold.")
    return -lowest, lowest_at, recovery


def calculate(returns: Sequence[float], *,
              bootstrap_p95: Optional[float] = None,
              confidence: float = DRAWDOWN_CONFIDENCE) -> DrawdownLimit:
    """R-CL-16's limit from the strategy's own returns, worse-of applied.

    `bootstrap_p95` is `path_risk(...).drawdown_p95` — supplied rather than
    computed here so this module stays deterministic without owning a seed,
    and so the caller cannot accidentally run two different resampling
    schemes for the two halves of the same rule.
    """
    mu, sd, phi = ar1_moments(returns)
    loss, t_star, recovery = quantile_loss_path(
        mean=mu, innovation_sd=sd, autocorrelation=phi, confidence=confidence)

    binding, source = loss, "closed_form"
    if bootstrap_p95 is not None:
        if bootstrap_p95 < 0:
            raise DrawdownLimitMisuse(
                f"a bootstrap p95 of {bootstrap_p95} is not a loss fraction")
        if bootstrap_p95 > loss:
            binding, source = bootstrap_p95, "bootstrap"

    return DrawdownLimit(
        closed_form_loss=loss, bars_to_loss=t_star,
        time_under_water_limit_bars=t_star * (1.0 + PENANCE_MULTIPLE),
        exact_recovery_bars=recovery,
        bootstrap_loss=bootstrap_p95,
        binding_loss=binding, binding_source=source,
        mean=mu, innovation_sd=sd, autocorrelation=phi)
