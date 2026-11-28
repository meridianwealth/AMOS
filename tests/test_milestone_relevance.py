r"""HC-39e: relevance is DERIVED, never declared — and that is the pin.

Register row C04. The pin: **"a finding whose store lies on the declared
bottleneck chain boils on its second appearance regardless of severity; one
off the chain climbs on persistence; and no code path lets a caller set
milestone-relevance directly."**

WHY THE THIRD CLAUSE IS THE LOAD-BEARING ONE
==============================================
*"If the session tags which findings affect the milestone, the session can
dodge the rule by under-tagging."* The build order's own example is a
session that spent a day on cost modelling while its build order said
intraday cells were the highest-value work, and did not notice. **The
tagging is mechanical or the rule is decorative.**
"""

from __future__ import annotations

import inspect

import pytest

from adaptive_apex.health.finding import Finding, REQUIRED_VERIFICATION
from adaptive_apex.health.milestone_relevance import (
    BOIL_ON_APPEARANCE, CURRENT_BOTTLENECK, Bottleneck, RELEVANCE_STATES,
    boiling_line, boils, relevance_of,
)
from adaptive_apex.health.question_bank import COMPONENTS

DECISION = {"choice": "separate", "what": "w", "why": "y", "how": "h",
            "next_test": "t"}


def _finding(component_no: int, lens: str = "CAPABILITY") -> Finding:
    return Finding(
        finding_id=f"F-CAP-c{component_no}", run_on="2026-09-25", seed=None,
        component_no=component_no, component_label="x",
        loop="CROSS-CUTTING", lens=lens, symptom="s", question_ids=["q"],
        evidence=["e"], likely_cause="c", fix_class="G",
        safe_change_envelope="none",
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=[], gap_class="G5", decision=DECISION)


#: Measured from the component table, not listed: 17 is the Data gate and
#: 1 is the Universe graph.
ON_CHAIN = 17          # CREATION LOOP
OFF_CHAIN = 1          # PROSPECTING LOOP


# --------------------------------------------------------------------------
# CLAUSE 3 — no code path sets relevance
# --------------------------------------------------------------------------

def test_relevance_takes_no_argument_a_caller_could_use_to_set_it():
    """Asserted by SIGNATURE, not by hoping.

    The only inputs are the finding and the declaration in force. No
    override, no keyword, no hint.
    """
    params = list(inspect.signature(relevance_of).parameters)
    assert params == ["finding", "bottleneck"]
    assert list(inspect.signature(boils).parameters) == [
        "finding", "persistence", "bottleneck"]


def test_a_finding_cannot_carry_its_own_relevance():
    """Even if a filer invents the attribute, it is not read."""
    f = _finding(OFF_CHAIN)
    object.__setattr__(f, "milestone_relevance", "ON_BOTTLENECK")
    object.__setattr__(f, "on_bottleneck", True)
    assert relevance_of(f) == "OFF_BOTTLENECK"


def test_the_chain_is_derived_from_the_component_table_not_listed():
    """A list kept here would drift the first time a component changed
    loop — and drift silently, because both copies would still look right."""
    src = inspect.getsource(Bottleneck)
    assert "COMPONENTS" in src
    assert CURRENT_BOTTLENECK.components == frozenset(
        no for no, e in COMPONENTS.items() if e[1] == "CREATION LOOP")
    assert len(CURRENT_BOTTLENECK.components) == 16


# --------------------------------------------------------------------------
# CLAUSES 1 AND 2 — boils on the chain, climbs off it
# --------------------------------------------------------------------------

def test_a_finding_on_the_bottleneck_boils_on_its_second_appearance():
    assert relevance_of(_finding(ON_CHAIN)) == "ON_BOTTLENECK"
    assert boils(_finding(ON_CHAIN), 1) is False
    assert boils(_finding(ON_CHAIN), BOIL_ON_APPEARANCE) is True


def test_it_boils_regardless_of_severity():
    """"A low-severity finding on the milestone's path outranks a
    high-severity finding off it." The build order calls this an inversion
    of the usual instinct and means it — so severity is not an input."""
    assert "severity" not in inspect.signature(boils).parameters
    assert boils(_finding(ON_CHAIN, lens="DOUBLE_LOOP"), 2) is True
    assert boils(_finding(OFF_CHAIN, lens="GROUNDED"), 99) is False


def test_a_finding_off_the_chain_never_boils_here():
    """It climbs on persistence instead — HC-39b's ladder, a different
    mechanism. Two mechanisms, not one with a branch."""
    assert relevance_of(_finding(OFF_CHAIN)) == "OFF_BOTTLENECK"
    for n in (1, 2, 3, 17, 100):
        assert boils(_finding(OFF_CHAIN), n) is False


def test_an_uncounted_finding_cannot_boil():
    """None is UNCOUNTED, not 'at least two'.

    Letting the strongest consequence in the tier rest on the weakest
    evidence is how a boiling point becomes noise.
    """
    assert boils(_finding(ON_CHAIN), None) is False


def test_an_unattributed_component_is_named_not_assumed_off():
    """UNATTRIBUTED is a real answer.

    Reporting it as OFF_BOTTLENECK would quietly grant it the slower climb
    on the strength of a component number nobody recognises.
    """
    assert relevance_of(_finding(999)) == "UNATTRIBUTED"
    assert set(RELEVANCE_STATES) == {"ON_BOTTLENECK", "OFF_BOTTLENECK",
                                     "UNATTRIBUTED"}


# --------------------------------------------------------------------------
# THE DECLARATION
# --------------------------------------------------------------------------

def test_the_bottleneck_is_declared_with_its_date_and_its_basis():
    """One line, dated, and it changes when the milestone changes. The
    basis is transcribed from the register rather than decided here."""
    assert CURRENT_BOTTLENECK.loop == "CREATION LOOP"
    assert CURRENT_BOTTLENECK.declared_on == "2026-09-24"
    assert "M14-22opp" in CURRENT_BOTTLENECK.basis
    assert "candidate generation" in CURRENT_BOTTLENECK.basis


def test_changing_the_declaration_changes_the_chain_and_nothing_else():
    """The single input, exercised. If the milestone's bottleneck moved to
    the testing loop, the same findings would re-sort with no other edit."""
    testing = Bottleneck(milestone="M15", loop="TESTING LOOP",
                         declared_on="2026-10-01", basis="hypothetical")
    assert relevance_of(_finding(ON_CHAIN), testing) == "OFF_BOTTLENECK"
    assert boils(_finding(ON_CHAIN), 9, testing) is False


def test_the_report_line_names_the_milestone_and_the_declaration_date():
    """A boiling report a reader cannot trace to a declaration is an
    assertion — the estate's own rule for receipts, applied to a line."""
    assert "none" in boiling_line(0)
    hot = boiling_line(3)
    assert "3 finding(s)" in hot
    assert "M14 / Stage-1 exit" in hot and "2026-09-24" in hot
    assert "cannot read healthy" in hot
