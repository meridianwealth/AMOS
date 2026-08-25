"""Run every measurement a backtest can support, and name the ones it cannot.

**THE GAP, NAMED BEFORE THE BUILD (R3).** By 2026-08-21 the estate could make
twelve distinct strategy measurements and **nothing called them**.
`scripts/s023_backtest.py` invokes `kill_criteria` and stops. A measurement
nothing invokes measures nothing, which is the exact state the nine runtime
mechanisms were in before their builders existed.

**WHAT THIS IS NOT.** It does not backtest. It takes what a run PRODUCED and
measures it. Keeping the two apart is deliberate: a runner that also generated
the returns could quietly generate the ones that measure well, and the
separation is what makes the measurements auditable against a run someone else
performed.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REPORTS MEASUREMENT COVERAGE AS THE HEADLINE.** `MeasurementRun.coverage`
is "5 of 12 measured", and `stated_gaps` names each of the seven that did not
run and why. The library's `Post-test outcomes` sheet has room for the
results; nothing anywhere asked how many of them were actually taken. That
number is what separates "backtested" from "described", and S023 spent three
weeks on the wrong side of it because nobody counted.

**AND EVERY ABSENCE CARRIES ITS REASON.** A measure that could not run reports
WHY — missing input, blocked on a ruling, blocked on data. Three different
states that a `None` alone would flatten into one, and only one of them is
anybody's fault.

**IT REFUSES TO INVENT INPUTS.** Where a measurement needs data the run did
not produce, it is skipped and named. Nothing here substitutes a default, a
zero, or a single-trial stand-in.

DETERMINISM
===========
No clock. `recorded_on` is threaded through to the record. Every measure it
calls is itself deterministic, so two runs over the same evidence produce
byte-identical output.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

from adaptive_apex.research import cross_asset_validation as kc5
from adaptive_apex.research import deflated_sharpe
from adaptive_apex.research import edge_decay
from adaptive_apex.research import implementation_shortfall as isf
from adaptive_apex.research import pbo as pbo_mod
from adaptive_apex.research import regime_performance, return_shape, walk_forward
from adaptive_apex.research.post_test_record import PostTestRecord, append

#: Every measurement the estate can make, and what blocks the ones it cannot.
#: **A closed list**, so "how many did we take" has an answer with a
#: denominator rather than being a count of whatever happened to run.
ALL_MEASURES = (
    "kc1_return_per_maxdd",
    "kc2_return_floor",
    "kc3_episode_robustness",
    "kc5_cross_asset",
    "walk_forward",
    "pbo",
    "return_shape",
    "regime_conditional",
    "implementation_shortfall",
    "edge_decay",
    "deflated_t_stat",
    "factor_residual_alpha",
    "correlation_to_book",
)

#: What cannot be measured by any run today, with their blockers.
#: Named here so `coverage` counts them as KNOWN-ABSENT rather than as
#: something this run failed to do.
#:
#: ~~"deflated_t_stat": needs k, the trial count. R-KILL-2 leaves KC4's
#: parameters unruled; guessing k here would silently choose the answer.~~
#: **Struck 2026-08-21 — the classification was wrong, and wrong in a way
#: worth naming.** Two different things were collapsed into one blocker: the
#: STATISTIC and the GATE VERDICT. The statistic needs `k`, and `k` is now
#: observable — `EvidenceCollector` records every configuration tried, so the
#: trial count is counted rather than guessed. What R-KILL-2 actually leaves
#: unruled is KC4's PASS threshold, which is a governance call and is not this
#: measurement's to make. So the statistic is measured and REPORTED, and the
#: verdict it would feed is not asserted. `DEFLATED_GATE_UNRULED` below travels
#: with the figure so a reader cannot mistake a probability for a pass.
#: Where a run recorded no trials, this reports as a MISSING INPUT — an
#: absence someone can fix by collecting — not as structurally blocked.
STRUCTURALLY_BLOCKED = {
    "factor_residual_alpha": (
        "needs factor return series the estate does not hold. A residual "
        "against invented factors is a number with no referent."),
    "correlation_to_book": (
        "needs a live book. Apex holds no position (#54), so there is "
        "nothing to correlate against."),
}


#: Carried alongside every deflated_t_stat figure.
#:
#: R1 — BASIS: **primary source cited** for the 95% convention (Bailey &
#: López de Prado's own paper); **blank, deliberately**, for KC4's gate
#: threshold — which is the point of the note.
DEFLATED_GATE_UNRULED = (
    "DSR is reported as a PROBABILITY, not as a KC4 verdict. The 95% mark in "
    "`significant` is the paper's statistical convention; KC4's pass "
    "threshold is unruled (R-KILL-2) and choosing one here would be a "
    "governance decision taken by a measurement.")


class MeasurementRunnerMisuse(Exception):
    """A measurement run was requested in a way that cannot be answered."""


@dataclass(frozen=True)
class BacktestOutput:
    """What a run produced. **Everything optional, nothing invented.**

    A field left None means the run did not produce it, and the measurement
    that needs it is reported as unmeasured with that reason. It does NOT
    mean zero.
    """

    strategy_id: str
    run_id: str
    #: Per-period returns of the candidate.
    returns: Optional[Sequence[float]] = None
    #: One series per configuration TRIED — PBO needs the losers.
    trial_returns: Optional[Sequence[Sequence[float]]] = None
    #: Rows inside the development span, for fold construction.
    development_rows: Optional[Sequence] = None
    #: Returns split by the regime declared at the time.
    returns_by_regime: Optional[dict] = None
    #: Whether those regime labels were available AT decision time.
    regimes_declared_in_real_time: Optional[bool] = None
    #: KC1 verdicts per asset, plus their dated return series.
    kc1_by_asset: Optional[dict] = None
    asset_returns: Optional[dict] = None
    asset_history_lengths: Optional[dict] = None
    #: One executed order, for the shortfall decomposition.
    execution: Optional[dict] = None
    #: Results already computed elsewhere — `kill_criteria` owns KC1-KC3.
    kill_criteria_result: Optional[dict] = None
    #: Walk-forward configuration, threaded rather than defaulted.
    walk_forward_steps: int = 5
    walk_forward_purge: int = 0
    walk_forward_embargo: int = 0


@dataclass(frozen=True)
class MeasurementRun:
    """Every measurement taken, and every one that was not."""

    strategy_id: str
    run_id: str
    measured: dict = field(default_factory=dict)
    skipped: dict = field(default_factory=dict)

    @property
    def coverage(self) -> str:
        return f"{len(self.measured)} of {len(ALL_MEASURES)} measured"

    @property
    def structurally_blocked(self) -> tuple:
        return tuple(k for k in self.skipped if k in STRUCTURALLY_BLOCKED)

    @property
    def missing_inputs(self) -> tuple:
        """Skipped because the RUN did not produce what they need — the only
        group anybody can act on today."""
        return tuple(k for k in self.skipped if k not in STRUCTURALLY_BLOCKED)

    def stated_gaps(self) -> str:
        """The `stated_gaps` string `PostTestRecord` requires.

        Built from what actually happened rather than written by hand, so it
        cannot describe a run that did not occur.
        """
        parts = [f"MEASUREMENT COVERAGE: {self.coverage}."]
        if self.missing_inputs:
            parts.append(
                "NOT MEASURED — the run did not produce the inputs: "
                + "; ".join(f"{k} ({self.skipped[k]})"
                            for k in sorted(self.missing_inputs)) + ".")
        if self.structurally_blocked:
            parts.append(
                "NOT MEASURABLE BY ANY RUN TODAY: "
                + "; ".join(f"{k} ({self.skipped[k]})"
                            for k in sorted(self.structurally_blocked)) + ".")
        return " ".join(parts)

    def summary(self) -> str:
        return (f"{self.strategy_id}/{self.run_id}: {self.coverage} · "
                f"{len(self.missing_inputs)} missing inputs · "
                f"{len(self.structurally_blocked)} structurally blocked")


def _try(name, fn, skipped, measured):
    """Run one measure. A refusal is RECORDED, never swallowed."""
    try:
        result = fn()
    except Exception as exc:  # noqa: BLE001 — every measure raises its own
        skipped[name] = f"{type(exc).__name__}: {exc}"
        return
    if result is None:
        skipped[name] = "the measure returned no result"
        return
    measured[name] = result


def run(output: BacktestOutput) -> MeasurementRun:
    """Measure everything this run's evidence supports."""
    if not str(output.strategy_id or "").strip():
        raise MeasurementRunnerMisuse("a measurement run needs a strategy id")
    if not str(output.run_id or "").strip():
        raise MeasurementRunnerMisuse(
            "a measurement run needs a run id — without one the record cannot "
            "be joined to the artefacts it describes or replayed.")

    measured, skipped = {}, {}

    # KC1-KC3 are computed by `kill_criteria` and passed IN. This runner does
    # not recompute them: two implementations of a ratified criterion is
    # R-002's shape, and `kill_criteria` is the one §6 points at.
    kc = output.kill_criteria_result or {}
    for key, source in (("kc1_return_per_maxdd", "kc1_ratio"),
                        ("kc2_return_floor", "kc2_ratio"),
                        ("kc3_episode_robustness", "kc3_ratio")):
        if source in kc and kc[source] is not None:
            measured[key] = kc[source]
        else:
            skipped[key] = "no kill_criteria result supplied for this run"

    if output.returns:
        _try("return_shape",
             lambda: return_shape.measure(output.returns).summary(),
             skipped, measured)
        _try("edge_decay",
             lambda: edge_decay.trend(output.returns).summary(),
             skipped, measured)
    else:
        for k in ("return_shape", "edge_decay"):
            skipped[k] = "the run produced no per-period return series"

    if output.trial_returns:
        _try("pbo",
             lambda: pbo_mod.compute(output.trial_returns).summary(),
             skipped, measured)
    else:
        skipped["pbo"] = (
            "the run recorded no per-configuration trial series. PBO measures "
            "whether the SELECTION was overfit, so it needs the losers as "
            "well as the winner.")

    if output.development_rows:
        _try("walk_forward",
             lambda: walk_forward.plan(
                 output.development_rows, steps=output.walk_forward_steps,
                 purge=output.walk_forward_purge,
                 embargo=output.walk_forward_embargo).summary(),
             skipped, measured)
    else:
        skipped["walk_forward"] = (
            "no development rows supplied. A walk-forward runs INSIDE the "
            "development span; without the holdout partition there is no "
            "span to walk.")

    if output.returns_by_regime is not None:
        if output.regimes_declared_in_real_time is None:
            skipped["regime_conditional"] = (
                "regimes supplied without stating whether they were declared "
                "IN REAL TIME. Hindsight labels show conditionality and say "
                "nothing about detectability, and the two support opposite "
                "conclusions.")
        else:
            _try("regime_conditional",
                 lambda: regime_performance.breakdown(
                     output.returns_by_regime,
                     declared_in_real_time=output.regimes_declared_in_real_time
                 ).summary(),
                 skipped, measured)
    else:
        skipped["regime_conditional"] = "the run recorded no regime labels"

    if output.kc1_by_asset and output.asset_returns:
        _try("kc5_cross_asset",
             lambda: kc5.evaluate(
                 kc1_by_asset=output.kc1_by_asset,
                 returns=output.asset_returns,
                 history_lengths=output.asset_history_lengths).summary(),
             skipped, measured)
    else:
        skipped["kc5_cross_asset"] = (
            "the run covered one asset. KC5 asks for a majority across a "
            "cross-asset universe and cannot be answered from a single one.")

    if output.trial_returns and output.returns:
        _try("deflated_t_stat",
             lambda: deflated_sharpe.from_trials(
                 output.returns, output.trial_returns).summary()
             + " · " + DEFLATED_GATE_UNRULED,
             skipped, measured)
    elif not output.trial_returns:
        skipped["deflated_t_stat"] = (
            "the run recorded no per-configuration trial series, so k — the "
            "trial count the deflation corrects for — is unknown. Guessing it "
            "would silently choose the answer.")
    else:
        skipped["deflated_t_stat"] = (
            "the run produced no per-period return series, so the Sharpe "
            "being deflated cannot be computed.")

    if output.execution:
        _try("implementation_shortfall",
             lambda: isf.measure(**output.execution).summary(),
             skipped, measured)
    else:
        skipped["implementation_shortfall"] = (
            "no executed order recorded. Apex places none (#54), so this is "
            "expected for any run of the current pipeline.")

    for name, reason in STRUCTURALLY_BLOCKED.items():
        skipped[name] = reason

    return MeasurementRun(strategy_id=output.strategy_id,
                          run_id=output.run_id,
                          measured=measured, skipped=skipped)


def run_and_record(output: BacktestOutput, *, recorded_on: str,
                   window_start: Optional[str] = None,
                   window_end: Optional[str] = None,
                   cost_model_version: Optional[str] = None,
                   benchmark_version: Optional[str] = None,
                   data_snapshot_hash: Optional[str] = None,
                   code_hash: Optional[str] = None,
                   root=None) -> tuple:
    """Measure, then write the row. Returns `(MeasurementRun, path)`.

    **The two are one act deliberately.** Measuring without recording is how
    S023's numbers stayed in a ledger entry that the library could not see,
    and the `stated_gaps` string is BUILT from what the run actually measured
    rather than typed by whoever remembered to.
    """
    result = run(output)

    # Only the fields `Post-test outcomes` reserves reach the record; the
    # rest live in `measured` and are reported through `stated_gaps`.
    payload = {}
    if "kc1_return_per_maxdd" in result.measured:
        payload["return_over_maxdd"] = result.measured["kc1_return_per_maxdd"]
    if "kc2_return_floor" in result.measured:
        payload["net_vs_benchmark"] = result.measured["kc2_return_floor"]
    for field_name, key in (("realized_skew", "return_shape"),
                            ("regime_conditional", "regime_conditional"),
                            ("net_vs_gross_cost_gap", "implementation_shortfall"),
                            ("subperiod_edge_decay", "edge_decay"),
                            # **THE WALK-FORWARD WAS COMPUTED AND DROPPED.**
                            # `research/walk_forward.py` has existed and been
                            # wired since before 2026-08-25: every runner
                            # passes `walk_forward_steps=5`, `run()` calls it,
                            # and it returns a fold summary. It had no entry
                            # here, so `oos_split` read null on all 83 records
                            # and the estate reported itself as having no
                            # out-of-sample validation while performing it.
                            #
                            # Identical in shape to the KC1 defect fixed the
                            # same day: a measurement taken, then lost between
                            # the runner and the record. Both were invisible
                            # because a null field and an unrun measurement
                            # look the same from the outside.
                            ("oos_split", "walk_forward"),
                            ("deflated_t_and_pbo", "pbo")):
        if key in result.measured:
            payload[field_name] = result.measured[key]

    record = PostTestRecord(
        strategy_id=output.strategy_id, run_id=output.run_id,
        recorded_on=recorded_on, window_start=window_start,
        window_end=window_end, cost_model_version=cost_model_version,
        benchmark_version=benchmark_version,
        data_snapshot_hash=data_snapshot_hash, code_hash=code_hash,
        stated_gaps=result.stated_gaps(), measured=payload)
    return result, append(record, root)
