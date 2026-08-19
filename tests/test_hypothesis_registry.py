"""§18's four mandatory fields, and the three states a field can be in.

All four had ZERO occurrences in code before this registry. The rule existed;
the instrument did not.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance.hypothesis_registry import (
    REQUIRED_FIELDS,
    Field,
    FieldState,
    Hypothesis,
    HypothesisMalformed,
    HypothesisRegistry,
    NullKind,
    opening_registry,
    populated,
    unknowable,
)


def _h(hid: str = "H1", candidate: str = "cand", **over) -> Hypothesis:
    kwargs = dict(
        hypothesis_id=hid,
        candidate=candidate,
        observations=populated(100.0),
        effective_n_planned=populated(150.0),
        detection_power=populated(0.8),
        k_eff_at_registration=populated(0.0),
        deflated_threshold=populated(2.58),
    )
    kwargs.update(over)
    return Hypothesis(**kwargs)


# ───────────────────────────── §18's four exist and are named


def test_the_four_mandatory_fields_are_the_sections_own_four():
    assert REQUIRED_FIELDS == ("effective_n_planned", "detection_power",
                               "k_eff_at_registration", "deflated_threshold")
    for name in REQUIRED_FIELDS:
        assert name in Hypothesis.__dataclass_fields__


def test_a_fully_populated_hypothesis_meets_the_sections_bar():
    assert _h().fully_populated is True


# ───────────────────────────── absence is refused, and NAMES the field


@pytest.mark.parametrize("field", REQUIRED_FIELDS + ("observations",))
def test_a_missing_field_is_refused_and_the_refusal_names_it(field):
    """**Following `ParameterSetMalformed`** — 'two different facts that must
    not share one signal'. Absent is silence; UNKNOWABLE is a finding."""
    with pytest.raises(HypothesisMalformed, match=field):
        _h(**{field: None})


def test_a_bare_number_is_refused_because_it_cannot_say_how_it_was_obtained():
    with pytest.raises(HypothesisMalformed, match="not a Field"):
        _h(detection_power=0.8)


def test_an_unnamed_hypothesis_cannot_be_counted():
    with pytest.raises(HypothesisMalformed, match="no id"):
        _h(hid="   ")


# ───────────────────────────── three states, three signals


def test_populated_unknowable_and_absent_are_three_distinct_signals():
    """The control the ruling asks for: an unknowable entry must be
    distinguishable from an absent one AND from a populated one."""
    pop = populated(0.8)
    unk = unknowable(NullKind.PERMITS_A_CLAIM, "effect size unregistered")

    assert pop.state is FieldState.POPULATED and pop.value == 0.8
    assert unk.state is FieldState.UNKNOWABLE and unk.value is None
    assert pop.state is not unk.state

    # ...and absent is neither: it does not construct at all.
    with pytest.raises(HypothesisMalformed, match="detection_power"):
        _h(detection_power=None)

    assert _h(detection_power=unk).fully_populated is False
    assert _h().fully_populated is True


def test_a_populated_field_with_no_value_is_refused():
    with pytest.raises(HypothesisMalformed, match="POPULATED"):
        Field(state=FieldState.POPULATED, value=None)


def test_an_unknowable_field_must_state_its_null_kind_and_its_reason():
    with pytest.raises(HypothesisMalformed, match="NullKind"):
        Field(state=FieldState.UNKNOWABLE, reason="because")
    with pytest.raises(HypothesisMalformed, match="why"):
        Field(state=FieldState.UNKNOWABLE,
              null_kind=NullKind.BLOCKS_A_CLAIM, reason="  ")


# ───────────────────────────── the two nulls are opposite problems


def test_the_registry_states_which_kind_of_null_each_field_is():
    """**The sharpest distinction in the act.**

    `deflated_threshold` is blocked on an UNRULED METHOD — that null BLOCKS a
    claim and is safe by construction. `detection_power` is blocked on an
    UNREGISTERED INPUT while FIX4 supplies the method in full — and because
    nothing classifies exploratory versus confirmatory, that null PERMITS a
    claim by omission.
    """
    entry = opening_registry().entries[0]

    assert entry.deflated_threshold.null_kind is NullKind.BLOCKS_A_CLAIM
    assert entry.detection_power.null_kind is NullKind.PERMITS_A_CLAIM
    assert entry.deflated_threshold.null_kind is not \
        entry.detection_power.null_kind, (
            "both nulls collapsed to one kind — a record that cannot tell a "
            "blocked claim from a permitted one reproduces the defect")

    assert "no deflation method" in entry.deflated_threshold.reason
    assert "confirmatory weight BY OMISSION" in entry.detection_power.reason


# ───────────────────────────── k_eff reads the registry's own prior state


def test_k_eff_is_stamped_from_the_registrys_state_not_from_the_caller():
    """**Constructed sequence, not the current record.** The count must
    change as rows accumulate — a stamp that ignored prior state would give
    every row the same number and no test over one registry would notice.
    """
    registry = HypothesisRegistry()
    assert registry.k_eff_now() == 0

    stamped = []
    for i in range(5):
        # The caller supplies a deliberately WRONG count every time; the
        # registry must ignore it and stamp from its own state.
        row = registry.register(_h(hid=f"H{i}", candidate=f"c{i}",
                                   k_eff_at_registration=populated(999.0)))
        stamped.append(int(row.k_eff_at_registration.value))

    assert stamped == [0, 1, 2, 3, 4], stamped
    assert registry.k_eff_now() == 5
    assert len(registry) == 5


def test_the_count_is_monotonic_and_never_resets():
    registry = HypothesisRegistry()
    counts = []
    for i in range(3):
        registry.register(_h(hid=f"A{i}"))
        counts.append(registry.k_eff_now())
    for i in range(3):
        registry.register(_h(hid=f"B{i}"))
        counts.append(registry.k_eff_now())
    assert counts == [1, 2, 3, 4, 5, 6]
    assert all(b > a for a, b in zip(counts, counts[1:]))


# ───────────────────────────── the grain: one row per evaluation


def test_a_sweep_writes_one_row_per_point_not_one_summary_row():
    """**Ruling 2.** A 45-point sweep is 45 rows. One row saying 'swept 45'
    stores a summary and loses the ability to reconstruct either the candidate
    count or the cumulative k_eff."""
    registry = opening_registry()
    sweep = [e for e in registry.entries
             if e.candidate == "S023 sizing sweep"]
    assert len(sweep) == 45
    assert len({e.hypothesis_id for e in sweep}) == 45, "ids must be distinct"

    # Both derived quantities are recoverable FROM the atom.
    assert registry.k_eff_now() == len(registry.entries)
    assert "S023 sizing sweep" in registry.candidates()


def test_the_candidate_count_is_derived_and_does_not_replace_the_evaluation_count():
    registry = opening_registry()
    assert len(registry.candidates()) == 5
    assert len(registry) == 49
    assert len(registry) != len(registry.candidates()), (
        "the two grains have collapsed — nominal counting is the whole point")


# ───────────────────────────── the backfill, and the R-002 reconciliation


def test_the_registry_opens_non_empty_with_its_priors_accounted_for():
    """**An unknowable entry recorded as unknowable is worth more than an
    absent one** — it stops the count reading as smaller than it is."""
    registry = opening_registry()
    assert len(registry) > 0

    ids = {e.hypothesis_id for e in registry.entries}
    assert "PRIOR-v1-trend-breakout" in ids
    assert "PRIOR-v2-mean-reversion" in ids
    assert "PRIOR-sma50-btc-diagnostic" in ids


def test_the_reconstructable_priors_carry_a_measured_observation_count():
    """Verified against primary sources before being written."""
    by_id = {e.hypothesis_id: e for e in opening_registry().entries}

    # §2/§3: "Exactly one parameter ... committed at 50. Frozen" / "not swept".
    sma50 = by_id["PRIOR-sma50-btc-diagnostic"]
    assert sma50.observations.state is FieldState.POPULATED
    assert sma50.observations.value == 1.0

    # 87724ee: 255 candidate entries. An OBSERVATION count, not a variant one.
    v1 = by_id["PRIOR-v1-trend-breakout"]
    assert v1.observations.value == 255.0
    assert "variant count UNKNOWABLE" in v1.note


def test_the_unknowable_priors_say_why_rather_than_being_omitted():
    by_id = {e.hypothesis_id: e for e in opening_registry().entries}

    v2 = by_id["PRIOR-v2-mean-reversion"]
    assert v2.observations.state is FieldState.UNKNOWABLE
    assert "no commit, no artifact" in v2.observations.reason

    v3 = by_id["PRIOR-v3-sma200-regime"]
    assert v3.observations.state is FieldState.UNKNOWABLE
    assert v3.observations.reason.strip()


def test_v4_is_not_an_entry_because_it_consumes_no_comparison():
    """§15, ratified by Hussain 29/07/2026: v4 was never run against clean
    data, so no result was observed and no selection occurred."""
    candidates = opening_registry().candidates()
    assert not any("v4" in c for c in candidates), candidates


def test_the_ledger_prose_is_consulted_and_never_copied():
    """**THE R-002 ANSWER.** `MULTIPLE_COMPARISONS_LEDGER` already IS this
    count at the candidate grain. A registry that restated its prose would
    create the defect it exists to close, so the module imports it."""
    import inspect

    from adaptive_apex.governance import hypothesis_registry as module
    from adaptive_apex.strategy_testing.kill_criteria import (
        MULTIPLE_COMPARISONS_LEDGER)

    assert module._LEDGER_PRIORS is MULTIPLE_COMPARISONS_LEDGER

    source = inspect.getsource(module)
    for entry in MULTIPLE_COMPARISONS_LEDGER:
        assert entry not in source, (
            f"the ledger string {entry!r} is restated in this module — "
            "consult it, never copy it")


def test_the_disagreement_with_comparisons_count_is_recorded_not_fixed():
    """`comparisons_count(True) == 5` is pinned elsewhere and stands. Under
    nominal counting the evaluation total is far larger, and re-scoping the
    pin inside the act that mechanises the count is R3's shape."""
    import inspect

    from adaptive_apex.governance import hypothesis_registry as module
    from adaptive_apex.strategy_testing.kill_criteria import comparisons_count

    assert comparisons_count(True) == 5           # untouched
    assert len(opening_registry()) == 49          # the other grain

    doc = inspect.getdoc(module)
    assert "comparisons_count(True) == 5" in doc
    assert "separate act" in doc

    # The candidate grain, though, AGREES — which is what makes the two
    # reconcilable rather than contradictory.
    assert len(opening_registry().candidates()) == comparisons_count(True)


def test_evidence_recorder_cannot_hold_this_because_it_cannot_read():
    """Not because `EvidenceType` is a closed Literal — because
    `k_eff_at_registration` is a count of what came before, and a writer with
    no read path cannot compute one."""
    from adaptive_apex.evidence.evidence_recorder import EvidenceRecorder

    readers = [n for n in dir(EvidenceRecorder)
               if not n.startswith("_")
               and any(n.startswith(p) for p in ("read", "load", "all",
                                                 "entries", "iter", "get"))]
    assert readers == [], (
        f"EvidenceRecorder gained a read path ({readers}) — the ground for "
        "keeping this registry separate has changed and should be re-argued")


# ───────────────────────────── the control on the controls


def test_each_refusal_fires_on_a_constructed_case_not_on_the_record():
    """**THE CONTROL.** Every opening entry is well-formed, so the assertions
    above run over a uniform collection — the shape this estate has found four
    times. Each failing case is constructed, and the well-formed one is
    required NOT to raise."""
    _h()                                             # must not raise

    for field in REQUIRED_FIELDS + ("observations",):
        with pytest.raises(HypothesisMalformed):
            _h(**{field: None})

    with pytest.raises(HypothesisMalformed):
        Field(state=FieldState.POPULATED, value=None)
    with pytest.raises(HypothesisMalformed):
        Field(state=FieldState.UNKNOWABLE, null_kind=None, reason="x")

    # And a registry that stamped a constant would fail this:
    registry = HypothesisRegistry()
    first = registry.register(_h(hid="X1"))
    second = registry.register(_h(hid="X2"))
    assert first.k_eff_at_registration.value != \
        second.k_eff_at_registration.value


def test_the_registry_records_and_does_not_refuse_a_run():
    """A gate refuses; a record records. §18's power gate is ruled and is its
    own act. Nothing here blocks anything."""
    registry = HypothesisRegistry()
    weak = _h(hid="LOW-POWER", detection_power=populated(0.05))
    stamped = registry.register(weak)
    assert stamped.detection_power.value == 0.05
    assert len(registry) == 1, "the registry recorded it rather than refusing"
