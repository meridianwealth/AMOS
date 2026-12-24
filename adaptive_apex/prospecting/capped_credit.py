"""The capped, own-bars, confidence-weighted maturation credit (F283 / CL-1651, session A2). ~~UNWIRED.~~
*(Dated note, 2026-12-24: R-CL1651-1 RULED by Hussain, ledger addendum 2037, "yes. now weighting
and time on paper is fine". D1 is now WIRED through `maturation_legs.d1_read` alone, and it is what
the return router routes. The "unwired" text below describes the module as it was built,
before the ruling.)*

THE GAP, NAMED BEFORE THE BUILD (R3). Addendum 1994 (R-CL1137-1, RULED) sets the direction: a
handed-off strategy's outcome credits after at most two months of paper time, in its own bars, with
clustered bars discounted, weighted by the read's confidence and rising as results accrue. What runs
today is W0 (`maturation_legs.maturity`): all or nothing, once the whole window W = max(legs) has passed
(at least 704 days), so nothing credits for years. Nothing in the estate computes a per-outcome
confidence weight, a calendar cap, or a re-stated credit.

WHAT THIS IS. Pure functions for the design recommended in
`research/R-CL1651-1-two-month-credit.md` section 3 (D1) and the two alternatives the gate compares it
with (M1, M3). **Nothing on the tick's path calls this module** and `boundary_learning` is not touched:
the design returns to Hussain with its measured cost before the router's live behaviour changes
(addendum 1994's RULINGS seam). The gate `scripts/mc_r_cl1651_1_credit.py` imports it, so the gate runs
the path that would ship.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The gate's criteria read a bias, an RMSE and a rank
correlation. This module also: opens on a CALENDAR cap (so a 24/7 and a weekday series wait the same
time), counts EFFECTIVE samples through the estate's one Geyer estimator rather than raw bars, refuses
to answer below two returns rather than reading 0, and records the cross-section's method-of-moments
prior spread beside the a-priori one without letting it govern.

THE NUMBERS, WITH THEIR BASIS (R1).
  * `CAP_MONTHS = 2`: Hussain's, chosen a priori by him (addendum 1994 (1)).
  * the prior spread tau: chosen a priori so the spread of TRUE edges equals an annual Sharpe of
    `holdout_discipline.RETRY_TARGET_SHARPE_ANNUAL` = 1.0 (R-CL774-1, ratified; carried as a scope
    extension, as R-CL1134-1 carried it to the MinTRL leg). With tau = target x s / sqrt(q) the weight
    reduces to b = n_eff / (n_eff + q / target^2): it depends on the amount of evidence, never its sign.
  * the shrink itself: primary source, Efron and Morris's empirical-Bayes estimator (graded A in the
    note's step 2, S5), at a zero-centred prior (an edge is presumed absent until shown).

STATED LIMITS.
  * The prior spread is a priori, not fitted: on 2026-12-24 the cross-section's own moment estimate was
    negative (-8.5e-06, the note's step 1), so there is nothing to fit. `moment_tau2` records it.
  * `effective_samples` only ever discounts (Geyer's truncation, clamped to [1, n]); at n near 40 the
    autocorrelation it reads is itself noise (forward_exposure's own words).
  * Leaving: the caller supplies the returns. Section 3 (6) says a strategy that leaves before its cap
    credits at the cap with its missing days counted as 0, and one that leaves after keeps its last
    re-stated credit; this module computes a credit from the returns it is given and holds no state.
"""
from __future__ import annotations

import calendar
import datetime as _dt
import statistics as st
from dataclasses import dataclass
from typing import Optional, Sequence

from adaptive_apex.execution.quote_windows import effective_samples
from adaptive_apex.research.holdout_discipline import RETRY_TARGET_SHARPE_ANNUAL

#: Hussain's cap, chosen a priori by him (ledger addendum 1994 (1)): calendar months of paper time.
CAP_MONTHS = 2

RULES = ("D1", "M1", "M3")


class CappedCreditMisuse(Exception):
    """Raised rather than answered, where answering would invent a fact."""


def cap_date(first_paper: _dt.date, months: int = CAP_MONTHS) -> _dt.date:
    """The calendar date `months` after the first paper period (day clamped to the month's end)."""
    m0 = first_paper.month - 1 + months
    y, m = first_paper.year + m0 // 12, m0 % 12 + 1
    return _dt.date(y, m, min(first_paper.day, calendar.monthrange(y, m)[1]))


def opening_boundary(first_paper: _dt.date, boundaries: Sequence[_dt.date],
                     months: int = CAP_MONTHS) -> Optional[_dt.date]:
    """The first phase boundary on or after the cap; None if none is in `boundaries` yet."""
    cap = cap_date(first_paper, months)
    later = [b for b in boundaries if b >= cap]
    return min(later) if later else None


def shrink_weight(n_eff: float, bars_per_year: float,
                  target_annual: float = RETRY_TARGET_SHARPE_ANNUAL) -> float:
    """D1's weight b = n_eff / (n_eff + q / target^2) (Efron-Morris at the a-priori tau)."""
    if n_eff <= 0 or bars_per_year <= 0 or target_annual <= 0:
        raise CappedCreditMisuse("shrink_weight needs positive n_eff, bars_per_year and target")
    return n_eff / (n_eff + bars_per_year / target_annual ** 2)


def mintrl_share(n_eff: float, mintrl: float) -> float:
    """M3's weight: min(1, n_eff / MinTRL), the stiff member of D1's family (note step 1)."""
    if mintrl is None or mintrl <= 0:
        raise CappedCreditMisuse("mintrl_share needs a positive MinTRL")
    return min(1.0, n_eff / mintrl)


@dataclass(frozen=True)
class CreditRead:
    rule: str
    n: int
    n_eff: float
    mean: float
    weight: float
    credit: float
    restated: bool = True


def credit(returns: Sequence[float], bars_per_year: float, rule: str = "D1", *,
           mintrl: Optional[float] = None,
           target_annual: float = RETRY_TARGET_SHARPE_ANNUAL) -> Optional[CreditRead]:
    """A strategy's re-stated credit from ALL its own bar returns to date, under `rule`.

    D1: b x mean with b = shrink_weight(n_eff). M1: the raw mean (weight 1). M3: mintrl_share x mean.
    None below two returns: an edge read from one bar is not a number. The row it would feed is a
    SNAPSHOT (`restated`), superseding the strategy's earlier credit, never a sum with it."""
    if rule not in RULES:
        raise CappedCreditMisuse(f"unknown rule {rule!r}; rules are {RULES}")
    xs = [float(v) for v in returns]
    if len(xs) < 2:
        return None
    n_eff = effective_samples(xs)
    mean = st.fmean(xs)
    if rule == "D1":
        w = shrink_weight(n_eff, bars_per_year, target_annual)
    elif rule == "M1":
        w = 1.0
    else:
        w = mintrl_share(n_eff, mintrl)
    return CreditRead(rule, len(xs), n_eff, mean, w, w * mean)


def moment_tau2(records: Sequence[Sequence[float]]) -> Optional[float]:
    """Method-of-moments prior variance over opened strategies: var(means) - mean(s^2 / n_eff).

    RECORDED beside the a-priori tau, never governing (note step 3 (7)). None below two records."""
    rows = [[float(v) for v in r] for r in records if len(r) >= 2]
    if len(rows) < 2:
        return None
    means = [st.fmean(r) for r in rows]
    noise = [st.variance(r) / effective_samples(r) for r in rows]
    return st.variance(means) - st.fmean(noise)
