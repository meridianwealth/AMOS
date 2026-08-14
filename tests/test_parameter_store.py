"""R-PS-1's parameter store: two times, both binding.

**THE CENTRAL CASE IS `test_the_june_stamped_august_fitted_set_is_refused`** —
the ruling's own worked example, which a knowledge-time-only check passes and
which carries six weeks of future data. It is the reason the ruling names two
conjuncts and says neither implies the other, and it is the half addendum 61's
paraphrase of that ruling silently dropped.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.parameter_store import (
    BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP,
    ParameterSet,
    ParameterSetAbsent,
    ParameterSetAmbiguous,
    ParameterSetMalformed,
    ParameterStore,
    ParameterStoreError,
    StateCountDiagnostic,
)

JUNE = "2026-06-01T00:00:00+00:00"
JULY = "2026-07-01T00:00:00+00:00"
AUGUST = "2026-08-14T00:00:00+00:00"


def _diagnostic(selected=2, all_pass=False) -> StateCountDiagnostic:
    passed = True if all_pass else False
    return StateCountDiagnostic(
        criteria=(
            ("information_criteria", {"AIC": -1200.4, "BIC": -1180.2,
                                      "HQIC": -1192.8}, all_pass),
            ("state_occupancy", {"min_share": 0.181 if all_pass else 0.004},
             all_pass),
            ("transition_persistence", {"min_diagonal": 0.94 if all_pass
                                        else 0.51}, all_pass),
            ("economic_separation", {"mean_gap_sd": 2.1 if all_pass else 0.2},
             all_pass),
        ),
        selected=selected,
        detail={"two_state_bic": -1180.2, "three_state_bic": -1174.9},
    )


def _set(**kw) -> ParameterSet:
    base = dict(family="regime_hmm", instance_id="fit-001",
                model_version="HMM-2STATE-1",
                recorded_at=JUNE, fit_input_span_end=JUNE,
                effective_from=JUNE,
                effective_from_decided_by="Hussain",
                effective_from_decision_basis="deploy decision, addendum 62",
                state_count_diagnostic=_diagnostic(),
                window_depth_bars=500, rng_seed=20260814,
                parameters={"transition": [[0.94, 0.06], [0.07, 0.93]]},
                stated_gaps=(BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP,))
    base.update(kw)
    return ParameterSet(**base)


# ═══════════════ R-PS-1 — THE TWO CONJUNCTS


def test_the_june_stamped_august_fitted_set_is_refused():
    """**THE RULING'S OWN WORKED EXAMPLE, AND THE CENTRAL TEST OF THIS FILE.**

    A set stamped June but fitted through August: `recorded_at` is June, so a
    knowledge-time-only check — §29's `CostSchedule.covers` shape — passes it
    for a July call. It carries six weeks of the call's future.
    """
    smuggler = _set(recorded_at=JUNE, fit_input_span_end=AUGUST)

    # The knowledge-time conjunct alone would ADMIT it.
    assert smuggler.selection_lookahead_ok(JULY) is True
    # The data conjunct refuses it.
    assert smuggler.data_lookahead_ok(JULY) is False
    assert smuggler.covers(JULY) is False

    store = ParameterStore([smuggler])
    with pytest.raises(ParameterSetAbsent, match="DATA LOOKAHEAD") as exc:
        store.resolve(effective_at=JULY)
    assert "fitted on data the call cannot have seen" in str(exc.value)


def test_the_other_conjunct_catches_the_mirror_case():
    """A set fitted only through June but not RECORDED until August: the data
    conjunct passes and the selection conjunct refuses. Neither implies the
    other, in both directions."""
    late = _set(recorded_at=AUGUST, fit_input_span_end=JUNE,
                effective_from=JUNE)

    assert late.data_lookahead_ok(JULY) is True
    assert late.selection_lookahead_ok(JULY) is False
    assert late.covers(JULY) is False

    with pytest.raises(ParameterSetAbsent, match="SELECTION LOOKAHEAD"):
        ParameterStore([late]).resolve(effective_at=JULY)


def test_a_set_passing_both_conjuncts_resolves():
    """The negative control: the refusals must not refuse everything."""
    honest = _set(recorded_at=JUNE, fit_input_span_end=JUNE)
    resolved = ParameterStore([honest]).resolve(effective_at=JULY)
    assert resolved.full_id == "regime_hmm@fit-001"


def test_both_times_are_required_with_no_default():
    for missing in ("recorded_at", "fit_input_span_end", "effective_from"):
        with pytest.raises(ParameterSetMalformed, match="no default"):
            _set(**{missing: ""})


# ═══════════════ resolution posture — CostRegistry's


def test_absence_raises_and_is_not_insufficient_history():
    """**NOT a flat distribution with INSUFFICIENT_HISTORY.** That reason is
    about DATA DEPTH; using it for absent parameters would state one fault
    under another's name — the error `contracts/regime.py` already refuses
    when it rejects MIXED_OR_UNCERTAIN as a support member."""
    with pytest.raises(ParameterSetAbsent) as exc:
        ParameterStore().resolve(effective_at=JULY)

    message = str(exc.value)
    assert "INSUFFICIENT_HISTORY" in message      # named, to be disclaimed
    assert "would state one fault under another's name" in message


def test_ambiguity_raises_rather_than_tie_breaking():
    """No nearest match and no tie-break: two fitted instances may differ in
    every parameter."""
    a = _set(instance_id="fit-a")
    b = _set(instance_id="fit-b")
    with pytest.raises(ParameterSetAmbiguous, match="no tie-break"):
        ParameterStore([a, b]).resolve(effective_at=JULY)


def test_a_set_outside_its_deploy_interval_is_not_substituted():
    later = _set(effective_from=AUGUST, recorded_at=JUNE,
                 fit_input_span_end=JUNE)
    with pytest.raises(ParameterSetAbsent, match="nearest is not substituted"):
        ParameterStore([later]).resolve(effective_at=JULY)


def test_the_family_filter_narrows_without_defaulting():
    regime = _set(family="regime_hmm", instance_id="r-1")
    other = _set(family="vol_model", instance_id="v-1")
    store = ParameterStore([regime, other])

    assert store.resolve(effective_at=JULY, family="vol_model").family == "vol_model"
    with pytest.raises(ParameterSetAbsent, match="family 'absent_family'"):
        store.resolve(effective_at=JULY, family="absent_family")


# ═══════════════ identity, and the two breaks from the precedent


def test_identity_is_family_plus_instance_because_model_version_is_not_enough():
    """`model_version` names a MODEL, not a fitted instance — two refits of
    one version would otherwise be indistinguishable."""
    a = _set(instance_id="fit-a")
    b = _set(instance_id="fit-b")
    assert a.model_version == b.model_version
    assert a.full_id != b.full_id

    with pytest.raises(ParameterSetMalformed, match="fitted instance"):
        _set(instance_id="")


def test_effective_from_is_a_governance_choice_and_names_its_decider():
    """**BREAK 1 FROM THE PRECEDENT.** For a cost schedule `effective_from` is
    when the venue changed its fee — an event. Here it is when WE DECIDED TO
    DEPLOY, which is a governance act. A date nobody owns is a date nobody can
    question."""
    with pytest.raises(ParameterSetMalformed, match="date nobody owns"):
        _set(effective_from_decided_by="")

    assert _set().effective_from_decided_by == "Hussain"
    assert _set().effective_from_decision_basis


def test_stated_gaps_travel_with_the_parameters():
    """**BREAK 2.** A schedule's gaps qualify a price; a fit's gaps qualify
    every call the parameters ever produce."""
    gaps = _set().stated_gaps
    assert gaps
    assert any("Effective instruments ~1.1" in g for g in gaps)
    assert any("0.814" in g for g in gaps)
    # And the gap states WHERE it binds rather than merely existing.
    assert "STRATEGY EVIDENCE" in BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP
    assert "does not bind conformance grading" in BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP
    assert "non-crypto instrument" in BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP


# ═══════════════ the four fields with no CostSchedule analogue


def test_the_state_count_diagnostic_records_every_criterion_not_the_verdict():
    """R-EST-3: the per-criterion outcome, each conjunct's value AND verdict.

    A conclusion without its four inputs cannot be re-examined, only re-run —
    and "failed on information criteria" and "failed on state occupancy" imply
    different next steps.
    """
    diagnostic = _diagnostic()
    assert len(diagnostic.criteria) == 4
    names = {c[0] for c in diagnostic.criteria}
    assert names == {"information_criteria", "state_occupancy",
                     "transition_persistence", "economic_separation"}
    for _name, value, _passed in diagnostic.criteria:
        assert value, "a criterion recorded no value, only a verdict"


def test_three_states_cannot_be_selected_while_a_criterion_failed():
    """R-EST-3: select three only if ALL FOUR hold; failing any, take two."""
    with pytest.raises(ParameterSetMalformed, match="failing any, take two"):
        StateCountDiagnostic(criteria=_diagnostic().criteria, selected=3)

    # And three IS admissible when all four pass.
    assert _diagnostic(selected=3, all_pass=True).selected == 3


def test_a_diagnostic_missing_a_criterion_is_refused():
    with pytest.raises(ParameterSetMalformed, match="FOUR criteria"):
        StateCountDiagnostic(
            criteria=(("information_criteria", {"AIC": 1.0}, True),),
            selected=2)


def test_a_state_count_outside_two_or_three_is_refused():
    with pytest.raises(ParameterSetMalformed, match="neither 2 nor 3"):
        StateCountDiagnostic(criteria=_diagnostic().criteria, selected=4)


def test_the_window_depth_respects_r_est_5s_floor():
    """250 bars, Basel/FRTB-anchored, expressed in BARS so each timeframe
    derives its own duration."""
    assert _set(window_depth_bars=250).window_depth_bars == 250
    with pytest.raises(ParameterSetMalformed, match="floor of 250"):
        _set(window_depth_bars=249)


def test_the_rng_seed_is_required_because_reproducibility_needs_it():
    """"There was no randomness" is itself a claim — record it as seed 0."""
    with pytest.raises(ParameterSetMalformed, match="reproducible only if"):
        _set(rng_seed=None)
    assert _set(rng_seed=0).rng_seed == 0


# ═══════════════ supersession


def test_supersession_requires_a_registered_predecessor():
    with pytest.raises(ParameterStoreError, match="not registered"):
        ParameterStore([_set(instance_id="fit-2", supersedes="regime_hmm@absent")])


def test_a_superseded_set_stays_registered_and_resolves_at_its_own_time():
    """`CostRegistry` retaining Kraken v1 with `effective_to` closed."""
    first = _set(instance_id="fit-1", effective_from=JUNE, effective_to=JULY)
    second = _set(instance_id="fit-2", effective_from=JULY,
                  supersedes="regime_hmm@fit-1")
    store = ParameterStore([first, second])

    assert len(store) == 2
    mid_june = "2026-06-15T00:00:00+00:00"
    assert store.resolve(effective_at=mid_june).instance_id == "fit-1"
    assert store.resolve(effective_at=AUGUST).instance_id == "fit-2"


def test_a_duplicate_identity_is_refused():
    with pytest.raises(ParameterStoreError, match="already registered"):
        ParameterStore([_set(), _set()])


# ═══════════════ what the two stores together now enforce


def test_the_store_makes_a_refit_distinguishable_from_other_causes():
    """**WHAT COMPLETES HERE, AND WHAT DOES NOT.**

    The call store detects that a re-run diverged but cannot attribute it: a
    post-refit divergence is indistinguishable between the refit, a code
    change and a data change. With a parameter set identity recorded on the
    call, an UNCHANGED identity RULES THE REFIT OUT — which is the attribution
    the call store alone could not make.

    **It does not identify which of the remaining two it was.** Code and data
    changes remain indistinguishable from each other; that would need the code
    version and the input digest on the record, and neither is ruled.
    """
    from adaptive_apex.runtime.call_store import (
        CallRecord, InputReference, RegimeCallStore)
    from adaptive_apex.runtime.regime_assess import RegimeCall

    store = ParameterStore([_set()])
    resolved = store.resolve(effective_at=JULY)

    calls = RegimeCallStore()
    calls.append(CallRecord(
        call_id="call-1",
        call=RegimeCall(distribution={"RISK_ON_TREND": 0.7,
                                      "RISK_OFF_TREND": 0.3},
                        computed_at=JULY, effective_at=JULY),
        input_reference=InputReference("BTCUSDT_BINANCE_1D", JUNE, JULY,
                                       1237, 1237),
        recorded_at=JULY,
        parameter_set_id=resolved.full_id))

    stored = calls.get("call-1")
    assert stored.parameter_set_id == "regime_hmm@fit-001"

    # A divergence with the SAME parameter set id rules the refit out.
    replayed = RegimeCall(distribution={"RISK_ON_TREND": 0.6,
                                        "RISK_OFF_TREND": 0.4},
                          computed_at=JULY, effective_at=JULY)
    verdict = calls.compare("call-1", replayed)
    assert verdict.diverged
    assert stored.parameter_set_id == store.resolve(
        effective_at=JULY).full_id, (
        "the parameters are unchanged, so the refit is ruled out and the "
        "divergence is a code or data change")
