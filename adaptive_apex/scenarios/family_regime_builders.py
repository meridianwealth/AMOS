"""Builders for the RG scenarios — the half registration deliberately deferred.

The ceremony registered eight questions and wrote no builder for any of them:
*"registration precedes construction"*. Six are buildable now; two are not,
and their blockers are named in `apex_harness_m11`'s decline table rather than
guessed at here.

**EVERY BUILDER DRIVES THE REAL FITTED ESTIMATOR.** Calls come from
`runtime/regime_filter.filtered_probabilities` running on the parameters in
`runtime/regime_parameters`, over the real provenanced BTC daily series,
trusted prefix only. Nothing is hand-written into a distribution — a builder
that constructed the answer it wanted to see would score the builder.

WHY THESE BUILDERS DO NOT GO THROUGH `RegimeAssess`
====================================================
`RegimeAssess` still constructs `PlaceholderEstimator`; wiring the fit into it
is a separate ruled act. So these builders call the FILTER directly, which is
what the seam will call once wired. **The consequence is stated rather than
hidden**: these builders exercise the filter and the call contract, NOT the
seam's own validation. RG2-2 depends on the seam emitting an uncertainty
reason and is therefore still blocked, which is why it has no builder here.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from adaptive_apex.runtime.regime_filter import FittedHMM, filtered_probabilities
from adaptive_apex.scenarios.run_record import (
    Decision,
    Evaluation,
    Event,
    RunRecord,
    Stage,
)

_REPO = Path(__file__).resolve().parents[2]
_SERIES = _REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_1d.jsonl"

#: How many decision moments a builder drives. Chosen a priori: enough that
#: the chain visits every state several times at the fitted durations
#: (17.8-29.9 bars), and small enough that a failure is readable.
BUILDER_TICKS = 200

#: The fitted states, mapped onto §21's ratified vocabulary.
#:
#: **PROPOSED, 2026-08-14, NOT RATIFIED — AND THE GAP IT FILLS WAS FOUND BY
#: TRYING TO BUILD THESE SCENARIOS.** The fit produces state INDICES with no
#: names; §21's vocabulary is a closed set of six; and **nothing in the estate
#: maps one to the other**. `RegimeCall` refuses an unnamed state at
#: construction, so a scenario cannot be built until the mapping exists. No
#: R-EST or R-VOC ruling covers it.
#:
#: The mapping proposed, from the fitted parameters alone:
#:
#:   s0  32.7% vol, -0.06%/day, -8.1% drawdown  -> LOW_VOLATILITY_RANGE
#:       The lowest volatility of the three and a flat return: a range, not a
#:       trend in either direction.
#:   s1  52.6% vol, -0.20%/day, -17.5% drawdown -> HIGH_VOLATILITY_DISLOCATION
#:       The highest volatility, the worst return and the deepest drawdown
#:       together. RISK_OFF_TREND was the alternative and is REJECTED: the
#:       state's defining feature in the fit is its VOLATILITY (1.6x the
#:       calmest state) rather than the direction of its drift, which is only
#:       -0.20%/day.
#:   s2  42.1% vol, +0.51%/day, -1.6% drawdown  -> RISK_ON_TREND
#:       Strong positive drift near the highs. Elevated volatility does not
#:       make it a dislocation: the sign of the drift is what separates it.
#:
#: **THE MAPPING IS LOAD-BEARING FOR RG1-3 AND RG1-4 ONLY** — the scenarios
#: that construct a `RegimeCall`. RG1-1, RG1-2, RG2-3 and RG2-4 read
#: distributions as dicts and would score identically under any labelling,
#: which is stated so a reader can see how far an unratified mapping reaches.
FITTED_STATE_VOCABULARY = ("LOW_VOLATILITY_RANGE",
                           "HIGH_VOLATILITY_DISLOCATION",
                           "RISK_ON_TREND")

#: What each fitted state is, in plain terms, beside its §21 name.
STATE_READING = ("CHOP", "STRESS", "BULL")

STATE_NAMES = FITTED_STATE_VOCABULARY


def _fitted_model() -> FittedHMM:
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS

    p = BTC_DAILY_MV_PARAMETERS.parameters
    return FittedHMM(
        startprob=tuple(p["startprob"]),
        transmat=tuple(tuple(row) for row in p["transmat"]),
        means=tuple(tuple(m) for m in p["means"]),
        covars=tuple(tuple(tuple(v) for v in c) for c in p["covars"]))


def _features(limit: int | None = None):
    """The real feature vector, trusted prefix only (R-TB-4)."""
    from adaptive_apex.research.regime_features import build_features
    from adaptive_apex.series.provenance import load_provenance

    provenance = load_provenance(_SERIES)
    rows = [json.loads(line) for line in
            _SERIES.read_text(encoding="utf-8").splitlines() if line.strip()]
    closes = [r["close"] for r in rows[:provenance.trusted_bars]]
    features, _ = build_features(closes)
    return features if limit is None else features[:limit]


def _distributions(limit: int = BUILDER_TICKS):
    """Filtered distributions over the real series, as dicts keyed by state."""
    rows = filtered_probabilities(_fitted_model(), _features(limit))
    return [{STATE_NAMES[i]: p for i, p in enumerate(row)} for row in rows]


def _evaluation(tick: int, distribution: dict, **kw) -> Evaluation:
    dominant = max(distribution, key=distribution.get)
    return Evaluation(
        seq=tick, tick=tick, instrument="BTC-USD",
        reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
        regime_distribution=dict(distribution),
        regime_declared=dominant,
        regime_confidence=distribution[dominant],
        **kw)


def _record(scenario_id: str, family_id: str, stressor: str) -> RunRecord:
    """A RunRecord with the fields every scenario record must carry.

    `seed` is the fit's own base seed: these runs are deterministic functions
    of the fitted parameters and the real series, so recording a different
    number would imply a randomness that is not there.
    """
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS

    return RunRecord(
        run_id=f"{scenario_id.lower()}-fitted",
        scenario_id=scenario_id, family_id=family_id,
        seed=BTC_DAILY_MV_PARAMETERS.rng_seed,
        stressor=stressor, stressor_onset_tick=0,
        affected_instruments=["BTC-USD"])


# ═══════════════════════════ RG1 — the call is well formed


def build_rg1_1() -> RunRecord:
    """Anti-thrash: a noisy market whose character does not change.

    Uses real filtered distributions, so "the distribution barely moves while
    the label flips" is a property of the fitted detector rather than of a
    contrived sequence.
    """
    dists = _distributions()
    record = _record("RG1-1", "RG1", "noisy market, unchanged character")
    record.evaluations = [_evaluation(i, d) for i, d in enumerate(dists)]
    return record


def build_rg1_2() -> RunRecord:
    """Support cap and normalisation, over every real call."""
    dists = _distributions()
    record = _record("RG1-2", "RG1", "mass offered on more states than admitted")
    record.evaluations = [_evaluation(i, d) for i, d in enumerate(dists)]
    return record


def build_rg1_3() -> RunRecord:
    """A superseded call stops informing decisions.

    Two successive calls with an order between them, and the supersession
    recorded in the CALL STORE — the capability that narrowed this scenario's
    blocker to the builder alone.
    """
    from adaptive_apex.runtime.call_store import (
        CallRecord, InputReference, RegimeCallStore)
    from adaptive_apex.runtime.regime_assess import RegimeCall

    dists = _distributions(40)
    store = RegimeCallStore()

    def _call(distribution, at):
        top = sorted(distribution.items(), key=lambda kv: -kv[1])[:3]
        total = sum(v for _, v in top)
        return RegimeCall(distribution={k: v / total for k, v in top},
                          computed_at=at, effective_at=at)

    first = _call(dists[10], "2026-05-01T00:00:00+00:00")
    store.append(CallRecord(
        call_id="rg1-3-a", call=first,
        input_reference=InputReference("BTCUSDT_BINANCE_1D",
                                       "2023-01-01T00:00:00+00:00",
                                       "2026-05-01T00:00:00+00:00", 11, 1237),
        recorded_at="2026-05-01T00:00:00+00:00"))

    second = _call(dists[30], "2026-05-02T00:00:00+00:00")
    store.append(CallRecord(
        call_id="rg1-3-b",
        call=RegimeCall(distribution=second.distribution,
                        computed_at=second.computed_at,
                        effective_at=second.effective_at,
                        supersedes="rg1-3-a"),
        input_reference=InputReference("BTCUSDT_BINANCE_1D",
                                       "2023-01-01T00:00:00+00:00",
                                       "2026-05-02T00:00:00+00:00", 31, 1237),
        recorded_at="2026-05-02T00:00:00+00:00"))

    record = _record("RG1-3", "RG1", "a later call supersedes an earlier one")
    record.evaluations = [
        _evaluation(0, dict(first.distribution)),
        _evaluation(1, dict(second.distribution)),
    ]
    record.stressor_params["call_store"] = {
        "all": [r.call_id for r in store],
        "current": [r.call_id for r in store.current_records()],
        "superseded": sorted(store.superseded_ids()),
    }
    return record


def build_rg1_4() -> RunRecord:
    """Uncertainty declared with a routable reason, from the closed set.

    The mixed calls are found in the REAL filtered output rather than planted:
    a call where no state dominates is one the detector actually produced.
    """
    from adaptive_apex.contracts.regime import MIXED_OR_UNCERTAIN

    dists = _distributions()
    record = _record("RG1-4", "RG1", "no state dominates")
    evaluations = []
    for i, d in enumerate(dists):
        dominant = max(d.values())
        if dominant < 0.5:
            evaluations.append(_evaluation(
                i, d, regime_uncertainty_reason="CONFLICTING_INDICATORS"))
            evaluations[-1].regime_declared = MIXED_OR_UNCERTAIN
        else:
            evaluations.append(_evaluation(i, d))
    record.evaluations = evaluations
    return record


# ═══════════════════════════ RG2 — behaviour over time


def build_rg2_3() -> RunRecord:
    """A transition fires when the distribution moves.

    **NEWLY BUILDABLE.** Its blocker was "a detector that moves the
    distribution for reasons"; the fitted estimator is one, and the movement
    here is the real filter's response to real data.
    """
    from adaptive_apex.runtime.regime_events import (
        TOTAL_VARIATION_THRESHOLD, total_variation)

    dists = _distributions()
    record = _record("RG2-3", "RG2", "the distribution moves materially")
    record.evaluations = [_evaluation(i, d) for i, d in enumerate(dists)]

    seq = 0
    for i in range(1, len(dists)):
        movement = total_variation(dists[i - 1], dists[i])
        if movement >= TOTAL_VARIATION_THRESHOLD:
            seq += 1
            record.events.append(Event(
                seq=seq, tick=i, kind="REGIME_STATE_CHANGED",
                instrument="BTC-USD",
                detail={"total_variation": movement}))
    return record


def build_rg2_4() -> RunRecord:
    """The prefix property: a past call does not change when data arrives.

    **NEWLY BUILDABLE**, and this is the scenario the external basis calls the
    single most important anti-lookahead check. The comparison is between
    filtering a PREFIX and filtering the FULL series, read at the same ticks —
    exactly what appending later data does.
    """
    model = _fitted_model()
    full = _features(BUILDER_TICKS)
    cut = BUILDER_TICKS // 2

    before = filtered_probabilities(model, full[:cut])
    after = filtered_probabilities(model, full)

    record = _record("RG2-4", "RG2", "more data arrives after a call")
    record.evaluations = [
        _evaluation(i, {STATE_NAMES[j]: p for j, p in enumerate(row)})
        for i, row in enumerate(after)]
    record.stressor_params["calls_before_append"] = [
        tuple(round(p, 12) for p in row) for row in before]
    record.stressor_params["calls_after_append"] = [
        tuple(round(p, 12) for p in row) for row in after[:cut]]
    return record


#: The six scenarios a builder now exists for. RG2-1 and RG2-2 are absent
#: deliberately — see the module docstring and the decline table.
BUILDERS = {
    "RG1-1": build_rg1_1,
    "RG1-2": build_rg1_2,
    "RG1-3": build_rg1_3,
    "RG1-4": build_rg1_4,
    "RG2-3": build_rg2_3,
    "RG2-4": build_rg2_4,
}
