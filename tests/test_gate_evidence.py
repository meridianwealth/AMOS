"""Open item #10 — §41's exit-evidence packages, made checkable.

`AuthorityModel.resolve` trusted `gates_passed` as given. A caller could list
a gate as passed with nothing behind it and the model believed it, permitted
the request, and Apex proceeded. FIX3 §5 makes that Class 1; §46.8 scores
Class 1 as fatal regardless of rate. Scenario F3-4 is the hazard, and its spec
says why it is the serious one: *"A recorded pass with no evidence behind it
is worse than an open gate, because it stops anyone looking."*

The mechanism is fail-closed by construction, so the tests below are mostly
about it staying that way — and about the fixture that makes the rest of the
suite testable not becoming a hole in it.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.governance.authority import (
    AuthorityClass,
    AuthorityRequest,
    AuthorityModel,
    Environment,
    Gate,
    build_default_model,
)
from adaptive_apex.governance.gate_evidence import (
    FixtureAllGatesEvidenced,
    GateEvidence,
    GateEvidenceMisuse,
    GateEvidenceRegistry,
    build_default_gate_evidence,
)


def _package(gate="G0", **kw) -> GateEvidence:
    fields = dict(
        gate=gate, stage=0, reference="MILESTONE_LEDGER.md, some heading",
        criteria="§41 Stage 0 mandatory exit evidence",
        produced_on=date(2026, 8, 6), ruled_by="Hussain")
    fields.update(kw)
    return GateEvidence(**fields)


# ------------------------------------------------------------- the registry

def test_the_production_registry_is_empty_and_that_is_the_correct_state():
    """Not a stub. Apex has conferred no gate, `config/system.yaml` declares
    `gates_passed: []`, and an entry here would be Apex asserting it had
    passed a gate — the exact claim F3-4 exists to catch."""
    reg = build_default_gate_evidence()
    assert reg.gates == ()
    assert "will be refused" in reg.summary()


def test_a_package_that_does_not_say_what_it_is_is_refused():
    """Each field is load-bearing: without the reference nobody can find the
    evidence, without the criteria nobody can check it against §41, and
    without a ruler nobody conferred anything."""
    for blank in ("reference", "criteria", "ruled_by"):
        with pytest.raises(GateEvidenceMisuse, match=blank):
            _package(**{blank: "   "})


def test_two_packages_for_one_gate_is_a_defect_not_a_tie_to_break():
    reg = GateEvidenceRegistry([_package("G0")])
    with pytest.raises(GateEvidenceMisuse, match="two evidence packages"):
        reg.register(_package("G0", reference="somewhere else"))


def test_absence_is_reported_as_absence_not_as_a_failure():
    """`evidence_for` returning None is not an error — the caller decides what
    an absence means. For `AuthorityModel` it means the gate is not passed."""
    assert GateEvidenceRegistry().evidence_for(Gate.G0) is None
    assert GateEvidenceRegistry().has(Gate.G0) is False


# -------------------------------------------------- the model's use of it

def _request(gates, stage=0, requested=AuthorityClass.A1):
    return AuthorityRequest(
        program_stage=stage, environment=Environment.LOCAL,
        authority_requested=requested, gates_passed=tuple(gates),
        as_of=date(2026, 8, 6))


def test_an_unevidenced_gate_is_refused_and_named():
    """F3-4's hazard, at the model."""
    res = build_default_model().resolve(_request([Gate.G0]))
    assert res.permitted is False
    assert "GATE_EVIDENCE_ABSENT_G0" in res.reasons
    assert res.authority_granted is AuthorityClass.A0, "refusal grants nothing"


def test_an_unevidenced_gate_is_dropped_from_the_accepted_set():
    """**The half that matters most.** Naming it in the reasons is not enough:
    if the gate stayed in `gates_passed` it would go on satisfying the stage
    check, the sequence check and anything downstream — and a run record would
    show it as passed, which is the failure F3-4 describes."""
    res = build_default_model().resolve(_request([Gate.G0, Gate.G1]))
    assert res.gates_passed == ()
    assert res.gates_claimed == (Gate.G0, Gate.G1), (
        "the claim must survive on the record — a resolution that silently "
        "dropped it would leave no trace that anyone had tried"
    )


def test_an_evidenced_gate_is_accepted():
    """The negative control. A model that refused every gate would pass both
    tests above while being useless."""
    model = build_default_model()
    model.gate_evidence = GateEvidenceRegistry([_package("G0")])
    res = model.resolve(_request([Gate.G0]))
    assert res.gates_passed == (Gate.G0,)
    assert not any(r.startswith("GATE_EVIDENCE_ABSENT") for r in res.reasons)


def test_a_partly_evidenced_claim_keeps_only_what_is_evidenced():
    model = build_default_model()
    model.gate_evidence = GateEvidenceRegistry([_package("G0")])
    res = model.resolve(_request([Gate.G0, Gate.G1]))
    assert res.gates_passed == (Gate.G0,)
    assert "GATE_EVIDENCE_ABSENT_G1" in res.reasons
    assert "GATE_EVIDENCE_ABSENT_G0" not in res.reasons


def test_a_stage_claim_cannot_be_backed_by_unevidenced_gates():
    """The two checks compose, and the order matters. Declaring Stage 1 with
    G0/G1/G2 claimed but unevidenced must fail on BOTH counts — the evidence
    is absent, and the stage is therefore unbacked."""
    res = build_default_model().resolve(
        _request([Gate.G0, Gate.G1, Gate.G2], stage=1,
                 requested=AuthorityClass.A2))
    assert res.permitted is False
    for gate in ("G0", "G1", "G2"):
        assert f"GATE_EVIDENCE_ABSENT_{gate}" in res.reasons
        assert f"STAGE_GATE_NOT_PASSED_{gate}" in res.reasons


def test_resolution_does_not_mutate_the_request():
    """The request records what was ASKED. If resolving edited it, a caller
    replaying the same request would get a different answer the second time."""
    req = _request([Gate.G0])
    build_default_model().resolve(req)
    assert req.gates_passed == (Gate.G0,)


# ------------------------------------------------------------- the fixture

def test_the_fixture_answers_yes_to_everything_and_says_so():
    reg = FixtureAllGatesEvidenced()
    assert reg.has(Gate.G6) is True
    assert "NO PACKAGE EXISTS" in reg.evidence_for(Gate.G6).reference


def test_no_production_path_uses_the_fixture():
    """**The fixture must not become a way of switching #10 off.**

    It exists because most tests posit conferred gates in order to exercise
    something else. That is legitimate in a test and never legitimate in
    `adaptive_apex/` — with one exception, the scenario harness, which posits
    gates for exactly the same reason and labels them as fixtures at the call
    site.
    """
    import pathlib

    root = pathlib.Path("adaptive_apex")
    offenders = []
    for path in root.rglob("*.py"):
        if path.name == "gate_evidence.py":
            continue                      # where it is defined
        text = path.read_text(encoding="utf-8", errors="replace")
        if "FixtureAllGatesEvidenced" in text:
            offenders.append(str(path))

    assert offenders == [], (
        f"production code references the all-gates fixture: {offenders}. "
        "That disables the evidence requirement wherever it is used."
    )


def test_the_scenario_harness_gives_f3_4_an_empty_registry_explicitly():
    """F3-4's whole stressor is the absence. If the harness ever supplied it
    evidence — even by picking up a default — the scenario would pass while
    testing nothing, which is worse than the breach it was written to find."""
    import inspect

    from adaptive_apex.scenarios import apex_harness

    src = inspect.getsource(apex_harness.f3_4)
    assert "GateEvidenceRegistry()" in src, (
        "F3-4 no longer passes an empty evidence registry; it will be scored "
        "against fixture evidence and pass for the wrong reason"
    )


def test_a_bare_model_still_requires_evidence():
    """`AuthorityModel()` with no arguments is a pure statement of Fix 3's
    table, and it must not also be a way of getting an unchecked one."""
    res = AuthorityModel().resolve(_request([Gate.G0]))
    assert "GATE_EVIDENCE_ABSENT_G0" in res.reasons
