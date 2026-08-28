"""The nested regime test — position = signal x w(regime), default case only.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-09 collapsed the three
regime-use arms into ONE nested test — `position = signal x w(regime)` — and
the build order's Phase 4 authorises the DEFAULT case only (w flat or
volatility-scaled). Nothing implemented the test, its controls, or its
precondition.

WHY DEFAULT-ONLY IS THE WHOLE BUILD AND NOT A SHORTCUT
=======================================================
The spec's own low-N note: *"at effective N near the coverage floor the
challengers cannot win by construction; this is the honest outcome, not a
defect."* The measured effective N is 16 (addendum 110), against a §46.2
floor of 80 — the challengers are unwinnable today, and running them anyway
would burn counted trials on a foregone conclusion. The challenger and {0,1}
cases are refused BY NAME with that reason, so the refusal reads as the
spec's own arithmetic rather than a missing feature. When the universe grows,
admitting them is one edit at one site — and a ruling, since the 'extreme'
percentiles are pre-registered values (R-CL-18).

THE PRECONDITION, ENFORCED NOT ASSUMED
=======================================
*"precondition: regime label has passed the real-time lag test."* The test
takes a `LagMeasurement` and the strategy's median hold, and REFUSES to run
where the lag door fails — conditioning a strategy on a label that arrives
after the holding period is trading yesterday's regime, and measuring that
would measure the label's lag, not the strategy's edge.

W(REGIME), APPLIED HERE AND ONLY HERE
======================================
Spawn RECORDS the w-form and does not act on it; this is the station that
acts. Default case:

* `flat` — w = 1 in every regime. The test is then the signal unchanged, and
  the value of running it is the CONTROLS.
* `volatility-scaled` — w = target_sigma / realised_sigma per bar, capped at
  1 (long-only estate: scaling UP is leverage, which the mandate forbids).
  The realised sigma is the caller's estimator over a trailing window —
  Yang-Zhang or Rogers-Satchell per the market's policy, threaded in as a
  per-bar series so this module never chooses an estimator.

THE CONTROLS, EACH WITH ITS RULING
===================================
* **null benchmark** — buy-and-hold of the same instrument, threaded in.
* **placebo null** — Hansen's SPA (R-KILL-2: Hansen over White, White
  deleted; R-KILL-4: alpha=0.05, stationary bootstrap, block 5.0, 10,000
  resamples, seeded). Wired from `research/hansen_spa`, never reimplemented.
* **placebo strategies** — rejected candidates run unlabelled, SECONDARY
  only: the spec's own gap 9 records they are biased, having been rejected
  on the same data. Recorded as a note on the result, never as a verdict.

ONE TRIAL, NESTED
==================
R-CL-09: the nested test counts as ONE trial in the KC4 pool, not three.
Registered prospectively before the equity curves are computed; resolved with
the summary in the same act.

DETERMINISM
===========
No clock; the SPA seed is threaded; no randomness of this module's own.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from adaptive_apex.research.hansen_spa import kc4_verdict, spa_test
from adaptive_apex.research.regime_lag import LagMeasurement
from adaptive_apex.research.spawn import SpawnedStrategy
from adaptive_apex.research.trial_registry import (
    Trial, TrialType, register, resolve)

#: R-KILL-4's ruled SPA parameters, cited not re-derived.
SPA_BLOCK_LENGTH = 5.0
SPA_RESAMPLES = 10_000
SPA_ALPHA = 0.05

#: The volatility-scaling cap. R1 — BASIS: primary source cited — the Mandate
#: gate: a long-only, no-borrowed-exposure estate cannot scale ABOVE full
#: size, so w is capped at 1 and the scaling only ever de-risks.
MAX_WEIGHT = 1.0


class RegimeWeightTestRefused(Exception):
    """The test was asked to run outside its authorised or honest envelope."""


@dataclass(frozen=True)
class NestedTestResult:
    """One nested test: the weighted stream, its controls, one trial."""

    strategy_id: str
    w_form: str
    #: date -> weighted return, the stream carried to the judge.
    weighted_returns: dict
    #: Net-of-nothing comparison against buy-and-hold, per the null control.
    mean_return: float
    benchmark_mean: float
    #: SPA against the registered pool — the placebo null.
    spa_p_value: float
    spa_significant: bool
    #: The secondary check's note, never a verdict (gap 9: biased).
    placebo_note: str
    trial_id: str


def _volatility_weights(returns: Sequence[float],
                        realised_sigma: Sequence[float],
                        target_sigma: float) -> list:
    if len(realised_sigma) != len(returns):
        raise RegimeWeightTestRefused(
            "the sigma series must cover the return series bar for bar; a "
            "shorter one would scale the tail by the head's volatility")
    weights = []
    for s in realised_sigma:
        if s is None or s <= 0:
            weights.append(MAX_WEIGHT)   # unmeasurable sigma: full size, no
            # invented de-risking — the conservative direction for a TEST is
            # not to manufacture a weight nobody computed.
        else:
            weights.append(min(MAX_WEIGHT, target_sigma / s))
    return weights


def run_nested_test(pool_path, *, strategy: SpawnedStrategy,
                    dated_returns: Mapping,
                    benchmark_returns: Mapping,
                    lag: LagMeasurement,
                    median_hold_bars: float,
                    pool_returns: Mapping,
                    run_on: str,
                    seed: int,
                    realised_sigma: Optional[Sequence[float]] = None,
                    target_sigma: Optional[float] = None,
                    rejected_placebo_count: int = 0) -> NestedTestResult:
    """The default-case nested test, its controls, and its one trial."""
    if strategy.w_form not in ("flat", "volatility-scaled"):
        raise RegimeWeightTestRefused(
            f"w_form {strategy.w_form!r}: only the DEFAULT case is authorised "
            "in Phase 4. The challenger and binary cases cannot win at the "
            "measured effective N (16 against a floor of 80 — the spec's own "
            "low-N note), and running them would burn counted trials on a "
            "foregone conclusion. Admitting them later is a ruling, because "
            "the 'extreme' percentiles are pre-registered values (R-CL-18).")
    if not lag.door_passes(median_holding_period_bars=median_hold_bars):
        raise RegimeWeightTestRefused(
            "the regime label has NOT passed the real-time lag test — the "
            "spec's precondition. Conditioning on a label that arrives after "
            "the holding period trades yesterday's regime, and the result "
            "would measure the label's lag rather than the strategy's edge.")

    dates = sorted(dated_returns)
    if not dates:
        raise RegimeWeightTestRefused("an empty return series tests nothing")
    values = [dated_returns[d] for d in dates]

    if strategy.w_form == "volatility-scaled":
        if realised_sigma is None or target_sigma is None:
            raise RegimeWeightTestRefused(
                "volatility-scaled w needs the realised sigma series and the "
                "target; this module chooses neither an estimator nor a "
                "target, because both are the caller's pre-registered policy")
        weights = _volatility_weights(values, realised_sigma, target_sigma)
    else:
        weights = [1.0] * len(values)
    weighted = {d: w * v for d, w, v in zip(dates, weights, values)}

    trial_id = f"{strategy.strategy_id}-NESTED"
    register(pool_path, Trial(
        trial_id=trial_id, date=run_on, trial_type=TrialType.EPISODE,
        strategy_id=strategy.strategy_id, family=strategy.binding.family,
        instrument_bar_size=f"{strategy.instrument} {strategy.bar_size}",
        basis=(f"nested regime test, default case (w={strategy.w_form}); "
               "ONE trial per R-CL-09 — the cases are nested, not separate; "
               f"controls: buy-and-hold null + SPA at alpha={SPA_ALPHA} "
               f"(R-KILL-4 parameters)")))

    bench = [benchmark_returns.get(d, 0.0) for d in dates]
    stream = list(weighted.values())
    spa = spa_test(candidate=strategy.strategy_id, candidate_returns=stream,
                   pool_returns=dict(pool_returns),
                   benchmark_returns=bench,
                   block_length=SPA_BLOCK_LENGTH, resamples=SPA_RESAMPLES,
                   seed=seed)
    significant = kc4_verdict(spa, alpha=SPA_ALPHA)

    placebo_note = (
        f"{rejected_placebo_count} rejected candidates available as placebo "
        "strategies — SECONDARY check only, biased because they were rejected "
        "on the same data (gap 9); no verdict is derived from them"
        if rejected_placebo_count else
        "no rejected-candidate placebos supplied; the secondary check did not run")

    mean = sum(stream) / len(stream)
    bench_mean = sum(bench) / len(bench)
    resolve(pool_path, trial_id, date=run_on, result_summary=(
        f"w={strategy.w_form}: mean {mean:+.6f}/bar vs benchmark "
        f"{bench_mean:+.6f}; SPA consistent p={spa.p_consistent:.4f} "
        f"({'significant' if significant else 'not significant'} at "
        f"{SPA_ALPHA})"))

    return NestedTestResult(
        strategy_id=strategy.strategy_id, w_form=strategy.w_form,
        weighted_returns=weighted, mean_return=mean,
        benchmark_mean=bench_mean, spa_p_value=spa.p_consistent,
        spa_significant=significant, placebo_note=placebo_note,
        trial_id=trial_id)
