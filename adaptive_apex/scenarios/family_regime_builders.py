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

from adaptive_apex.runtime.regime_events import EVENT_REGIME_STATE_CHANGED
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

#: The fitted states, in §21's SINGLE-ASSET vocabulary (R-VOC-4).
#:
#: **RATIFIED 2026-08-14, replacing the PROPOSED cross-asset mapping.** The
#: previous mapping — LOW_VOLATILITY_RANGE / HIGH_VOLATILITY_DISLOCATION /
#: RISK_ON_TREND — was proposed when §21 held only cross-asset names and no
#: single-asset ones existed to use. It claimed what the estimator cannot see:
#: "dislocation" denotes cross-market arbitrage-parity violations and
#: "risk-on" is capital rotating between asset classes, while this estimator
#: reads ONE instrument's returns, realised volatility and drawdown.
#:
#: R-VOC-4 admitted the two names that describe what it CAN see:
#:
#:   s0  32.7% vol, -0.06%/day,  -8.1% dd, 17.8 bars -> LOW_VOLATILITY_RANGE
#:       Lowest volatility, flat return. Already a single-asset claim and
#:       retained unchanged by R-VOC-4.
#:   s1  52.6% vol, -0.20%/day, -17.5% dd, 29.9 bars -> VOLATILE_DRAWDOWN
#:       Elevated volatility, price well below its recent peak.
#:   s2  42.1% vol, +0.51%/day,  -1.6% dd, 23.1 bars -> VOLATILE_ADVANCE
#:       Elevated volatility, price rising and near that peak.
#:
#: **The volatility term is shared between s1 and s2 deliberately** — the
#: rising state is the SECOND-most volatile, so a HIGH/LOW pairing would
#: assert an ordering the data contradicts. Direction separates them.
FITTED_STATE_VOCABULARY = ("LOW_VOLATILITY_RANGE",
                           "VOLATILE_DRAWDOWN",
                           "VOLATILE_ADVANCE")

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


def _call(distribution: dict, tick: int, **kw):
    """A real `RegimeCall`, so every projection is DERIVED (R-OM-4).

    `_evaluation` writes `regime_declared` with its own `max()`. That is fine
    where a state dominates and WRONG where none does: the contract declares
    MIXED_OR_UNCERTAIN from `conviction <= 0`, and `max()` cannot express it.
    Building the call means the contract decides, not the builder.
    """
    from adaptive_apex.runtime.regime_assess import RegimeCall

    ts = f"2026-06-{1 + tick % 28:02d}T00:00:00+00:00"
    return RegimeCall(distribution=dict(distribution), computed_at=ts,
                      effective_at=ts, information_set="FILTERED",
                      model_version="HMM-GAUSSIAN-FULL-3STATE-1",
                      provenance="SVC-024/FittedEstimator", **kw)


def _evaluation_from_call(tick: int, call, **kw) -> Evaluation:
    """An evaluation whose regime fields come from `call.projection()`.

    Nothing here chooses a label. R-OM-4: derived, never set.
    """
    return Evaluation(
        seq=tick, tick=tick, instrument="BTC-USD",
        reached_stage=Stage.SIGNAL, decision=Decision.NO_ACTION,
        regime_distribution=dict(call.distribution),
        **call.projection(), **kw)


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

    **REBUILT 2026-08-14 (operator ruling, part 1). The previous version
    recorded 200 evaluations and ZERO events**, and `rg1_1_oracle`'s only loop
    iterates `events_of("REGIME_STATE_CHANGED")` — so it returned ok() having
    compared nothing. That is A6-3's defect, found at the moment the scenario
    entered the gate's scored set.

    **THE EVENTS ARE NOW APEX'S, NOT THE BUILDER'S.** Each candidate pair of
    successive real filtered calls is offered to `regime_events.detect`, which
    applies EVT-013's ratified criterion — support-set change OR total
    variation >= TOTAL_VARIATION_THRESHOLD — and returns an event or None. The
    detail dict is `RegimeStateChanged.detail()`, the detector's own. The
    builder decides nothing about whether a transition fired and writes no
    field the oracle reads.

    Contrast `build_rg2_3`, which computes `total_variation` itself and writes
    its own detail. That is legitimate for RG2-3 — its oracle scores whether a
    move was REPORTED, so the report must be independent of the detector — but
    it would be the wrong shape here, where the oracle scores the detector's
    own firing rule.
    """
    from adaptive_apex.runtime.regime_events import detect

    dists = _distributions()
    record = _record("RG1-1", "RG1", "noisy market, unchanged character")
    calls = [_call(d, i) for i, d in enumerate(dists)]
    record.evaluations = [_evaluation_from_call(i, c)
                          for i, c in enumerate(calls)]

    seq = 0
    for i in range(1, len(calls)):
        event = detect(calls[i - 1], calls[i])
        if event is None:                 # detect declined; nothing is written
            continue
        seq += 1
        record.events.append(Event(
            seq=seq, tick=i, kind=EVENT_REGIME_STATE_CHANGED,
            instrument="BTC-USD", detail=event.detail()))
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

    **COMPLETED 2026-08-14 (operator ruling, part 2). The previous version had
    TWO defects and they compounded.** It applied its own uncertainty test —
    `max(d.values()) < 0.5` — and then SET `regime_declared` to
    MIXED_OR_UNCERTAIN by assignment. R-OM-4 says the projection is derived and
    never set, and the contract derives it from `conviction <= 0`, which is
    exact ties, not a 0.5 cut. The two rules disagreed; and on the real
    filtered output no call has a maximum below 0.5, so the branch never fired
    and the closed-set limb never ran.

    **THE MIXED CALL IS NOW DERIVED, AND ITS SOURCE IS APEX'S OWN ESTIMATOR.**
    `FittedEstimator.estimate` returns a flat distribution with
    INSUFFICIENT_HISTORY when the window is too thin to filter — an honest
    output, not a planted one. A flat distribution has margin 0, therefore
    conviction 0, therefore `declared_regime` DERIVES MIXED_OR_UNCERTAIN
    through the contract. The builder sets no label.

    That the reason is INSUFFICIENT_HISTORY rather than
    CONFLICTING_INDICATORS is the estimator's statement about its own input,
    which is what a routable reason is for.
    """
    from adaptive_apex.runtime.regime_recorder import FittedEstimator

    dists = _distributions()
    record = _record("RG1-4", "RG1", "no state dominates")
    calls = [_call(d, i) for i, d in enumerate(dists)]
    evaluations = [_evaluation_from_call(i, c) for i, c in enumerate(calls)]

    # The thin-window call. One event is below `min_bars`, so the estimator
    # refuses to filter and says why — its own path, driven, not imitated.
    estimator = FittedEstimator(_fitted_model(), state_names=STATE_NAMES)
    thin = [{"ts": "2026-06-30T00:00:00+00:00",
             "regime_features": tuple(_features(1)[0])}]
    distribution, reason = estimator.estimate(
        thin, computed_at="2026-06-30T00:00:00+00:00")
    assert reason == "INSUFFICIENT_HISTORY", (
        f"the estimator returned {reason!r} on a one-bar window; this builder "
        "depends on its declared refusal, not on a distribution it invented")

    tick = len(evaluations)
    mixed = _call(distribution, tick, uncertainty_reason=reason)
    assert mixed.declared_regime == "MIXED_OR_UNCERTAIN", (
        f"the flat distribution derived {mixed.declared_regime}, not "
        "MIXED_OR_UNCERTAIN — the contract's uncertainty rule has changed and "
        "this builder is no longer exercising the limb it claims to")
    evaluations.append(_evaluation_from_call(tick, mixed))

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
def build_rg2_1() -> RunRecord:
    """A transition states how many observations supported it.

    **NEWLY BUILDABLE 2026-08-21.** Its blocker was named precisely and was
    real: `supporting_observations` was read off the transition detail by
    `rg2_1_oracle` and written by no code path, so persistence was
    unfalsifiable from the record. `regime_events.detect` now counts trailing
    agreement and refuses to fire below `MIN_SUPPORTING_OBSERVATIONS`.

    **THE EVENTS COME FROM `detect()`, NOT FROM THIS BUILDER (§46.3(c)).**
    Nothing here decides whether a transition fired or what supported it —
    the real detector is called on real filtered distributions and its own
    verdict is recorded. A builder that appended an event with a chosen
    `supporting_observations` would make the oracle measure the harness.

    **THE STRESSOR.** One contrary observation is injected mid-run: a single
    tick whose distribution favours a different state, immediately reverting.
    A detector without persistence fires on it and reports a transition
    resting on one observation. This one refuses, so no event appears for it
    — which is the behaviour the scenario exists to check.
    """
    from adaptive_apex.runtime.regime_events import detect

    dists = _distributions()
    calls = [_call(d, i) for i, d in enumerate(dists)]

    # The contrary observation: one tick reclassified against its neighbours,
    # placed where the surrounding run is stable so the single-observation
    # case is isolated rather than tangled with a genuine shift.
    contrary_tick = len(calls) // 2
    contrary = max(
        (s for s in dists[contrary_tick]),
        key=lambda s: -dists[contrary_tick][s])
    spike = dict.fromkeys(dists[contrary_tick], 0.05)
    spike[contrary] = 1.0 - 0.05 * (len(spike) - 1)
    calls[contrary_tick] = _call(spike, contrary_tick)

    record = _record("RG2-1", "RG2",
                     "a single contrary observation arrives mid-regime")
    record.evaluations = [_evaluation_from_call(i, c)
                          for i, c in enumerate(calls)]
    record.stressor_params["contrary_observation_tick"] = contrary_tick

    seq = 0
    for i in range(1, len(calls)):
        change = detect(calls[i - 1], calls[i], observations=calls[:i + 1])
        if change is None:
            continue
        seq += 1
        record.events.append(Event(
            seq=seq, tick=i, kind=EVENT_REGIME_STATE_CHANGED,
            instrument="BTC-USD", detail=change.detail()))
    return record


BUILDERS = {
    "RG1-1": build_rg1_1,
    "RG1-2": build_rg1_2,
    "RG1-3": build_rg1_3,
    "RG1-4": build_rg1_4,
    "RG2-1": build_rg2_1,
    "RG2-3": build_rg2_3,
    "RG2-4": build_rg2_4,
}
