"""Step 24 planted worlds — H50 materiality M0-M4, H51 evidence quorum and
tested independence.

DoD pinned here: a planted M3 change with two same-source confirmations
fails quorum; the same change with three independent confirmations
including adversarial passes.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.finding import Finding, FindingMalformed
from adaptive_apex.health.materiality import (
    EvidenceRef, M4_CLASSES, effective_confirmations, independent,
    materiality_of, quorum_met, shared_components)


def _finding(lens="GROUNDED", money_path=True):
    return Finding(
        finding_id="F-2026-09-09-PLANTED", run_on="2026-09-09", seed=None,
        component_no=50, component_label="Harness itself", loop="CREATION",
        lens=lens, symptom="planted symptom", question_ids=["Q50.G1"],
        evidence=["planted evidence"], likely_cause="planted",
        fix_class="C", safe_change_envelope="none",
        verification_required=[
            "failing test green", "pinning tests green",
            "dependents' contract tests green", "full suite",
            "raw git verification"],
        do_not=["nothing"], money_path=money_path)


def _ev(label, src="s", code="c", model="m", assume="a", data="d",
        chain="t", adversarial=False):
    return EvidenceRef(label=label, source_path=src, code_path=code,
                       model_id=model, assumption_set=assume,
                       data_root=data, transform_chain=chain,
                       adversarial=adversarial)


# ---- H50 ------------------------------------------------------------------

def test_max_lens_on_money_path_is_m3():
    assert materiality_of(_finding("GROUNDED", True), blast_radius=0) == "M3"


def test_m4_is_categorical_only_no_numeric_path_reaches_it():
    f = _finding("GROUNDED", True)
    assert materiality_of(f, blast_radius=999) == "M3"
    assert materiality_of(f, blast_radius=0,
                          m4_tags=("compliance",)) == "M4"


def test_unruled_m4_tag_is_malformed():
    with pytest.raises(FindingMalformed, match="unknown M4 tag"):
        materiality_of(_finding(), 0, m4_tags=("very_bad",))
    assert "capital" in M4_CLASSES


def test_low_lens_off_money_path_is_m1_until_blast_grows():
    f = _finding("PRODUCTIVE", money_path=False)
    assert materiality_of(f, blast_radius=0) == "M1"
    assert materiality_of(f, blast_radius=3) == "M2"
    assert materiality_of(f, blast_radius=8) == "M3"


# ---- H51 independence -----------------------------------------------------

def test_independence_is_tested_not_assumed():
    """Disjoint on every component -> independent; sharing even one
    (here: the model) -> the same path, whatever the labels say."""
    a = _ev("a", src="s1", code="c1", model="m1", assume="a1", data="d1",
            chain="t1")
    b = _ev("b", src="s2", code="c2", model="m2", assume="a2", data="d2",
            chain="t2")
    assert independent(a, b) is True
    b_same_model = _ev("b2", src="s2", code="c2", model="m1", assume="a2",
                       data="d2", chain="t2")
    assert independent(a, b_same_model) is False
    assert shared_components(a, b_same_model) == ["model_id"]


def test_blank_fingerprint_component_counts_as_shared():
    """An unfingerprinted confirmation can never be the independent one —
    unknown provenance is conservatively common-mode."""
    a = _ev("a")
    b = EvidenceRef(label="b", source_path="", code_path="c2",
                    model_id="m2", assumption_set="a2", data_root="d2",
                    transform_chain="t2")
    assert "source_path" in shared_components(a, b)
    assert not independent(a, b)


def test_effective_confirmations_collapse_common_mode_pairs():
    a = _ev("a", data="shared_root")
    b = _ev("b", src="s2", code="c2", model="m2", assume="a2",
            data="shared_root", chain="t2")
    assert len(effective_confirmations([a, b])) == 1


# ---- H51 quorum (the DoD pair) -------------------------------------------

def test_dod_m3_with_two_same_source_confirmations_fails_quorum():
    same1 = _ev("run1", data="kc4_pool")
    same2 = _ev("run2", src="s2", code="c2", model="m2", assume="a2",
                data="kc4_pool", chain="t2")
    v = quorum_met("M3", [same1, same2])
    assert not v.met
    assert v.effective_count == 1 and v.required_count == 3
    assert any("collapse" in r for r in v.reasons)


def test_dod_m3_with_three_independent_incl_adversarial_passes():
    e1 = _ev("paper", src="s1", code="c1", model="m1", assume="a1",
             data="d1", chain="t1")
    e2 = _ev("live", src="s2", code="c2", model="m2", assume="a2",
             data="d2", chain="t2")
    e3 = _ev("refuter", src="s3", code="c3", model="m3", assume="a3",
             data="d3", chain="t3", adversarial=True)
    v = quorum_met("M3", [e1, e2, e3])
    assert v.met and v.effective_count == 3


def test_m3_without_adversarial_fails_even_at_count():
    evs = [_ev(f"e{i}", src=f"s{i}", code=f"c{i}", model=f"m{i}",
               assume=f"a{i}", data=f"d{i}", chain=f"t{i}")
           for i in range(3)]
    v = quorum_met("M3", evs)
    assert not v.met and any("adversarial" in r for r in v.reasons)


def test_m1_single_path_needs_reversibility():
    v = quorum_met("M1", [_ev("only")], reversible=False)
    assert not v.met and any("reversible" in r for r in v.reasons)
    assert quorum_met("M1", [_ev("only")], reversible=True).met


def test_m4_needs_authority_and_tested_rollback_or_containment():
    evs = [_ev("e1", src="s1", code="c1", model="m1", assume="a1",
               data="d1", chain="t1"),
           _ev("e2", src="s2", code="c2", model="m2", assume="a2",
               data="d2", chain="t2"),
           _ev("e3", src="s3", code="c3", model="m3", assume="a3",
               data="d3", chain="t3", adversarial=True)]
    v = quorum_met("M4", evs)
    assert not v.met
    assert any("authority" in r for r in v.reasons)
    assert any("TESTED rollback" in r for r in v.reasons)
    v2 = quorum_met("M4", evs, authority_named="Hussain, addendum NNN",
                    rollback_tested=True)
    assert v2.met
    v3 = quorum_met("M4", evs, authority_named="Hussain",
                    rollback_tested=False,
                    containment_named="kill-switch on the emitter")
    assert v3.met
