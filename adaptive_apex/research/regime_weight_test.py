"""The nested regime test — position = signal x w(regime), default case only.

WHAT CHANGED 2026-10-07 (F11, fault CL-52) — nothing below was deleted
======================================================================
**The station had zero callers.** `run_nested_test` raises on every refusal,
which makes it unsafe to place in a per-cell loop: one refused cell would
end the cell. `run_station` below is the callable a loop takes — it returns
a `StationRecord` (RAN, or REFUSED with the reason) and never raises for an
envelope refusal, carrying the spec's checklist fields for this station
(controls used, w cases run, results per case, and the cost basis the
caller states). **Its call site is in `scripts/loop_background.py`'s per-
cell stage, which fault cluster F19 holds ALONE while it extracts that
stage; the wire is registered as a row blocked on F19, not made here.**

**The refusal reason was stale AND named the wrong N.** It cited "effective
N 16 (addendum 110) against §46.2's floor of 80". §46.2's effective N is the
M14 scenario gate's — how many independent SCENARIOS bear on a gate — not
anything about one strategy's regime-conditioned test; and addendum 608
since measured it at 50.7-147 (planning basis exactly 80.0). The N that
decides whether a challenger can win is the count in the conditioned CELLS
of the strategy's own series, which `research/data_gate`'s per-cell
"cannot test" verdict already owns. The message now says so, quoting the
old figure as superseded. The challenger stays refused: Phase 4 authorises
the default case only (build order, line 4), and that authorisation is not
this fold's to widen.

**The precondition is real code and gates nothing today.** `door_passes`
compares the label's median lag with the median hold, and fault CL-03 found
that median 0.0 on every class while 16-29% of transitions are never caught.
The station does not re-rule that door (fault cluster F02 owns it, and a
statistic choice is a ruling); `StationRecord.lag_evidence` carries the
unresolved share beside the verdict so the vacuity is visible where the
verdict is read.

**THE RULINGS CL-52 NAMED — SELF-RESOLVED under Hussain's delegation of
2026-10-01 (addendum 477), each standing on his confirm:**

* *Regime-weight scaling* (default `volatility-scaled` case):
  w_t = min(1, target_t / sigma_t), sigma_t the realised volatility of the
  `VOL_LOOKBACK_BARS` bars strictly before t, target_t the MEDIAN of every
  sigma strictly before t, none until `TARGET_MIN_HISTORY` exist (full size
  until then). Moreira & Muir (2017, J. Finance) scale by the previous
  month's realised variance and set their constant on the full sample,
  noting that *"the fact that we use the full sample to compute c does not
  impact our results"* — true uncapped, false under this estate's cap at 1,
  where a full-sample target is look-ahead (Liu, Tang & Zhou 2019 find the
  usual construction carries a look-ahead bias). Hence the causal target.
* *Base floor:* **none (0).** No graded source sets one; every floor is a
  further unmeasured number, and under the cap the weight is already bounded
  below by target / the largest sigma seen. Chosen a priori, stated.
* *Expectation, not a ruling:* addendum 477(d) measured the vol-TIMING gain
  void under the estate's cap, and Cederburg, O'Doherty, Wang & Yan (2020,
  JFE) find real-time volatility management beats its unmanaged twin in 53
  of 103 strategies. The default case is expected to tie; the station's
  value is its controls, as the spec's `expected_by_evidence` says.
* *'Extreme' percentiles for the challenger:* **10th / 90th of the trailing
  (expanding, strictly-before-t) distribution of the same sigma**,
  pre-registered here before any challenger has run, counted once. No A or B
  source sets a percentile (Daniel & Moskowitz condition on a bear flag and
  trailing variance; Barroso & Santa-Clara scale continuously); 10/90 is the
  spec's own example and is chosen a priori. Under the cap only the upper
  cut can act — scaling up below the 10th would be leverage.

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

WHAT CHANGED 2026-12-02 (F11 / CL-782, session A1; research A5's
`research/R-CL782-regime-station-wire.md`) — nothing above was deleted
=====================================================================
The station is now CALLED, by `scripts/loop_background.py`'s
`_regime_weight_station` inside `judge_survivor`. Read against that site,
the promise above (*"Never raises for an envelope refusal"*) was not kept on
inputs the loop really produces: a strategy judged twice raised
`TrialRegistryMisuse`; an empty or misaligned pool raised `SPAMisuse` AFTER
the trial was registered, leaving it unresolved; a hold of zero raised
`RegimeLagMisuse`; and a benchmark missing a date was read as 0.0.
`run_station` now pre-checks those four cases and refuses each with a
record, registering no trial. Any misuse that still escapes is recorded as
REFUSED with its type. `StationRecord.as_record()` is the JSON form a judged
row carries; it holds no series. Whether a `-NESTED` trial is COUNTED in
`pool_deflation`'s effective N is a separate fault (CL-994, F266) and is
not touched here.

*Dated note, 2026-12-02 (F266 / CL-994, session A3; R-CL994-1 PROVISIONAL,
`research/R-CL994-1-nested-trial-count-ask.md`):* "ONE TRIAL, NESTED" above
is kept, and how the one trial is COUNTED is now stated. It is registered
once (the pool row), and `pool_deflation.read_pool` counts it at R-CL-23's
clustered weight: inside its own cell, which adds nothing where the cell is
already counted and the w is flat, and one where the w is not flat. The
registered trial now carries the registry's own `w_form` field, which the
count reads. That reading rests on `gates` False (pinned by
`tests/test_cl994_nested_trial_count.py`).

*Dated note, 2026-12-21 (F06 / CL-1469, session A13;
`research/R-CL1469-nested-trial-regime-label.md`):* the `-NESTED` trial was the
one registration the creation loop wrote WITHOUT F06's `regime_label`: CL-782
wired this station on 2026-12-02, two weeks after CL-738 had labelled every
registration path that existed, and `scripts/mc_f06_trial_slots.py`'s E twin
has read RED (46 of 48 labelled) since that day. The trial now carries the
FILTERED composition of the window its statistic reads, `dated_returns`' own
dates, joined by `trial_registry.join_regime_label` from the caller's
`regime_labels` BEFORE anything is registered. `run_station` refuses with a
record when no labels are handed in, and the join refuses a window bar with
no label, so no caller of the station can register an unlabelled look: that
is the mechanism, not the gate's count. `run_nested_test` called directly
without labels still registers as before (a module-level caller states its
own bookkeeping); every loop caller goes through `run_station`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from adaptive_apex.research.hansen_spa import SPAMisuse, kc4_verdict, spa_test
from adaptive_apex.research.regime_lag import LagMeasurement, RegimeLagMisuse
from adaptive_apex.research.spawn import SpawnedStrategy
from adaptive_apex.research.trial_registry import (
    Trial, TrialRegistryMisuse, TrialType, join_regime_label, read, register,
    resolve)

#: R-KILL-4's ruled SPA parameters, cited not re-derived.
SPA_BLOCK_LENGTH = 5.0
SPA_RESAMPLES = 10_000
SPA_ALPHA = 0.05

#: The volatility-scaling cap. R1 — BASIS: primary source cited — the Mandate
#: gate: a long-only, no-borrowed-exposure estate cannot scale ABOVE full
#: size, so w is capped at 1 and the scaling only ever de-risks.
MAX_WEIGHT = 1.0

#: SELF-RESOLVED 2026-10-07 (F11, CL-52; addendum 477's delegation). Bars of
#: realised volatility behind each weight. R1 — BASIS: primary source cited —
#: Moreira & Muir (2017) scale by the previous month's realised variance from
#: daily returns; 21 trading days is that month.
VOL_LOOKBACK_BARS = 21

#: SELF-RESOLVED, same act. Sigmas that must exist strictly before t before a
#: causal target exists; until then the weight is full size, the module's
#: existing rule for an unmeasurable sigma. R1 — BASIS: chosen a priori — one
#: trading year, the estate's standard warm-up (`data_gate`'s 252).
TARGET_MIN_HISTORY = 252

#: SELF-RESOLVED, same act: no floor. R1 — BASIS: chosen a priori, because
#: no graded source sets one and a floor is one more unmeasured number; see
#: the module's first block.
BASE_FLOOR = 0.0

#: SELF-RESOLVED, same act, PRE-REGISTERED for the challenger case, which
#: stays refused under Phase 4. Percentiles of the trailing, strictly-before-t
#: distribution of the same sigma. R1 — BASIS: chosen a priori — the spec's
#: own example; no A or B source sets a value (graded research, F11 note).
EXTREME_PERCENTILES = (10, 90)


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
                    rejected_placebo_count: int = 0,
                    regime_labels: Optional[Mapping] = None) -> NestedTestResult:
    """The default-case nested test, its controls, and its one trial.

    `regime_labels` (F06 / CL-1469) is `{date: (state, "FILTERED")}`; given,
    the trial's `regime_label` is the composition of `dated_returns`' dates,
    joined before registration, and a date without a FILTERED label refuses
    the test with nothing registered."""
    if strategy.w_form not in ("flat", "volatility-scaled"):
        raise RegimeWeightTestRefused(
            f"w_form {strategy.w_form!r}: only the DEFAULT case is authorised "
            "in Phase 4. The challenger and binary cases cannot win at the "
            "measured effective N (16 against a floor of 80 — the spec's own "
            "low-N note), and running them would burn counted trials on a "
            "foregone conclusion. Admitting them later is a ruling, because "
            "the 'extreme' percentiles are pre-registered values (R-CL-18). "
            "[CORRECTED 2026-10-07, F11: the figure quoted above is SUPERSEDED "
            "and was the wrong N — it is the M14 scenario gate's §46.2 "
            "effective N, measured 50.7-147 by addendum 608. The N that "
            "decides a challenger is the per-cell count data_gate already "
            "rules; the percentiles are now pre-registered at 10/90 "
            "(EXTREME_PERCENTILES, self-resolved). What still refuses is the "
            "Phase 4 authorisation, which is default-case only.]")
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

    regime_label = None
    if regime_labels is not None:
        try:
            regime_label = join_regime_label(regime_labels, dates)
        except TrialRegistryMisuse as exc:
            raise RegimeWeightTestRefused(
                f"the nested trial's regime label cannot be joined ({exc}); "
                "an unlabelled look is the defect F06 closed, so nothing is "
                "registered") from exc

    trial_id = f"{strategy.strategy_id}-NESTED"
    register(pool_path, Trial(
        trial_id=trial_id, date=run_on, trial_type=TrialType.EPISODE,
        strategy_id=strategy.strategy_id, family=strategy.binding.family,
        instrument_bar_size=f"{strategy.instrument} {strategy.bar_size}",
        w_form=strategy.w_form,      # F266 / CL-994: the count reads the field
        regime_label=regime_label,   # F06 / CL-1469: the window's composition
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


# =========================================================================
# ADDED 2026-10-07 (F11, CL-52): the station a loop can call.
# =========================================================================

def causal_sigma_and_target(returns: Sequence[float], *,
                            lookback: int = VOL_LOOKBACK_BARS,
                            min_history: int = TARGET_MIN_HISTORY) -> tuple:
    """Per-bar (sigma, target) using ONLY bars strictly before each one.

    sigma_t is the sample standard deviation of the `lookback` returns before
    bar t; target_t is the median of every sigma before t. Both are None
    until they can be computed, which `_volatility_weights` reads as full
    size. **This is the self-resolved scaling rule**: a target computed over
    the whole series would be look-ahead the moment the weight is capped.
    """
    sig = []
    for t in range(len(returns)):
        w = returns[max(0, t - lookback):t]
        if len(w) < lookback:
            sig.append(None)
            continue
        m = sum(w) / lookback
        sig.append(math.sqrt(sum((x - m) ** 2 for x in w) / (lookback - 1)))
    targets, seen = [], []
    for s in sig:
        if len(seen) >= min_history:
            ordered = sorted(seen)
            k = len(ordered)
            targets.append(ordered[k // 2] if k % 2 else
                           0.5 * (ordered[k // 2 - 1] + ordered[k // 2]))
        else:
            targets.append(None)
        if s is not None:
            seen.append(s)
    return sig, targets


def causal_volatility_weights(returns: Sequence[float]) -> list:
    """w_t = max(BASE_FLOOR, min(MAX_WEIGHT, target_t / sigma_t)), causal.

    Full size wherever sigma or its target does not yet exist — the module's
    standing rule that a test does not manufacture a weight nobody computed.
    """
    sig, tgt = causal_sigma_and_target(returns)
    return [MAX_WEIGHT if (s is None or t is None or s <= 0)
            else max(BASE_FLOOR, min(MAX_WEIGHT, t / s))
            for s, t in zip(sig, tgt)]


@dataclass(frozen=True)
class StationRecord:
    """What the station hands the judge — RAN or REFUSED, never an exception.

    The spec's checklist for this station (`checklist_fields_by_station`):
    *"[controls used, w cases run, net-of-cost results per case]"*. The cost
    basis is the CALLER's statement of what the returns are net of; this
    module cannot know, and a blank is refused rather than assumed net.
    """

    status: str                       # RAN | REFUSED
    reason: str
    w_cases_run: tuple
    controls_used: tuple
    cost_basis: str
    result: Optional[NestedTestResult]
    #: The lag door's own evidence beside its verdict: transitions caught,
    #: never caught, and the share never caught (fault CL-03 — the median
    #: the door reads is 0.0 while this share runs 16-29%).
    lag_evidence: Mapping

    def as_record(self) -> dict:
        """The JSON a judged row carries (CL-782). It holds the numbers and no
        series. `gates` is False because nothing reads the station into a
        verdict: R-CL782 pins that, and Hansen's warning is the reason. A
        p-value that shapes acceptance is part of the search and would have to
        be counted."""
        res = None
        if self.result is not None:
            r = self.result
            res = {"strategy_id": r.strategy_id, "w_form": r.w_form,
                   "mean_return": r.mean_return,
                   "benchmark_mean": r.benchmark_mean,
                   "spa_p_value": r.spa_p_value,
                   "spa_significant": bool(r.spa_significant),
                   "placebo_note": r.placebo_note, "trial_id": r.trial_id,
                   "bars": len(r.weighted_returns)}
        return {"status": self.status, "reason": self.reason,
                "w_cases_run": list(self.w_cases_run),
                "controls_used": list(self.controls_used),
                "cost_basis": self.cost_basis, "gates": False,
                "result": res, "lag_evidence": dict(self.lag_evidence or {})}


#: Misuse types a pre-check should already have refused. One that escapes is
#: recorded with its type (CL-782); it never ends a cell.
_BACKSTOPPED = (TrialRegistryMisuse, SPAMisuse, RegimeLagMisuse)


def _envelope_refusal(*, strategy, dated_returns, benchmark_returns,
                      median_hold_bars, pool_returns, registered_ids,
                      pool_path) -> Optional[str]:
    """The four loop inputs that used to raise, each refused BEFORE any trial
    is registered (CL-782 defects 1-3, and the benchmark read as 0.0)."""
    dates = sorted(dated_returns)
    if not pool_returns:
        return ("an empty pool: SPA has nothing to compare the stream with, "
                "and no trial is registered for a search that cannot run")
    short = sorted(k for k, v in pool_returns.items() if len(v) != len(dates))
    if short:
        return (f"pool member(s) {short[:5]} do not cover the stream bar for "
                f"bar ({len(dates)} bars); a misaligned pool is not a control")
    missing = [d for d in dates if d not in benchmark_returns]
    if missing:
        return (f"the benchmark is missing {len(missing)} of the stream's "
                f"dates (first {missing[0]!r}); a missing date is never read "
                "as a zero return")
    try:
        hold = float(median_hold_bars)
    except (TypeError, ValueError):
        hold = float("nan")
    if not (hold > 0):                      # also refuses NaN
        return (f"no measured holding period ({median_hold_bars!r}): the lag "
                "door compares the label's lag with the hold, and has no hold "
                "to compare it with")
    trial_id = f"{strategy.strategy_id}-NESTED"
    known = (set(registered_ids) if registered_ids is not None
             else {t.trial_id for t in read(pool_path)})
    if trial_id in known:
        return (f"{trial_id}: already registered (a strategy judged again); "
                "R-CL-09 allows one nested trial per strategy")
    return None


def run_station(pool_path, *, strategy: SpawnedStrategy,
                dated_returns: Mapping, benchmark_returns: Mapping,
                lag: LagMeasurement, median_hold_bars: float,
                pool_returns: Mapping, run_on: str, seed: int,
                cost_basis: str,
                rejected_placebo_count: int = 0,
                registered_ids=None,
                regime_labels: Optional[Mapping] = None) -> StationRecord:
    """The nested regime-weight station, as a loop calls it.

    * Never raises for an envelope refusal: a refused cell carries a REFUSED
      record to the judge and the loop moves on. Misuse (a blank cost basis)
      still raises, because that is a caller bug, not a cell outcome.
    * A `volatility-scaled` strategy is scaled by the SELF-RESOLVED causal
      rule (`causal_volatility_weights`); the caller supplies no sigma and no
      target, so a full-sample target cannot be passed in.
    * One trial per run, registered and resolved by `run_nested_test`
      (R-CL-09); a refusal consumes none.
    * (CL-782) `registered_ids`, when given, is the caller's set of trial ids
      already in the pool, read instead of re-reading the pool file; else the
      file is read. The four envelope refusals are checked before
      `run_nested_test` registers anything; a misuse that escapes them is
      returned as REFUSED with its type.
    * (F06 / CL-1469) `regime_labels` is the causal labeller's
      `{date: (state, "FILTERED")}` over at least the stream's dates. Absent,
      the station REFUSES with a record and registers nothing: the pool holds
      no look without its regime composition.
    """
    if not str(cost_basis).strip():
        raise RegimeWeightTestRefused(
            "cost_basis is blank: the station records results net of what "
            "the caller states, and an unstated basis would read as net")
    unresolved = getattr(lag, "unresolved", None)
    transitions = getattr(lag, "transitions", None)
    lag_evidence = {
        "median_lag": getattr(lag, "median_lag", None),
        "transitions": transitions, "unresolved": unresolved,
        "unresolved_share": (unresolved / (unresolved + transitions))
        if unresolved is not None and transitions is not None
        and (unresolved + transitions) > 0 else None,
    }
    controls = ("buy-and-hold null", f"Hansen SPA alpha={SPA_ALPHA}",
                "rejected-candidate placebos (secondary)"
                if rejected_placebo_count else
                "rejected-candidate placebos: none supplied")
    kw = {}
    if strategy.w_form == "volatility-scaled":
        dates = sorted(dated_returns)
        sig, tgt = causal_sigma_and_target([dated_returns[d] for d in dates])
        # Hand the module's existing per-bar path a sigma series whose ratio
        # to the target reproduces the causal weight; where either is
        # absent the weight is full size, as `_volatility_weights` rules.
        kw = {"realised_sigma": [None if (s is None or t is None) else s / t
                                 for s, t in zip(sig, tgt)],
              "target_sigma": 1.0}

    def _refused(reason):
        return StationRecord(status="REFUSED", reason=reason, w_cases_run=(),
                             controls_used=(), cost_basis=cost_basis,
                             result=None, lag_evidence=lag_evidence)

    why = _envelope_refusal(
        strategy=strategy, dated_returns=dated_returns,
        benchmark_returns=benchmark_returns, median_hold_bars=median_hold_bars,
        pool_returns=pool_returns, registered_ids=registered_ids,
        pool_path=pool_path)
    if why is None and regime_labels is None:
        why = ("no regime labels handed in: the nested trial is registered "
               "with the FILTERED composition of its window (F06 / CL-1469), "
               "and a look without one is not registered")
    if why is not None:
        return _refused(why)
    try:
        res = run_nested_test(
            pool_path, strategy=strategy, dated_returns=dated_returns,
            benchmark_returns=benchmark_returns, lag=lag,
            median_hold_bars=median_hold_bars, pool_returns=pool_returns,
            run_on=run_on, seed=seed,
            rejected_placebo_count=rejected_placebo_count,
            regime_labels=regime_labels, **kw)
    except RegimeWeightTestRefused as refused:
        return _refused(str(refused))
    except _BACKSTOPPED as misuse:
        return _refused(f"{type(misuse).__name__}: {misuse}")
    if registered_ids is not None and hasattr(registered_ids, "add"):
        registered_ids.add(res.trial_id)
    return StationRecord(status="RAN", reason="", w_cases_run=(strategy.w_form,),
                         controls_used=controls, cost_basis=cost_basis,
                         result=res, lag_evidence=lag_evidence)
