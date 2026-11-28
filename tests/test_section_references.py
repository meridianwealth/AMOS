"""No citation may name a clause that does not exist.

Built after `MILESTONE_LEDGER.md` addendum 33. "§46.5 §1.4" was constructed,
cited from itself through four documents, and reached a **ratified** amendment —
where it was relied on to permit precisely what the real clause, §46.3, forbids.
"""
import pathlib

import pytest

from adaptive_apex.scenarios.section_references import (
    EXCLUDED, QUOTE_MARKER, report, scan_repo, scan_text, scan_vault)

from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

VAULT = vault_root()                    # F100: the one resolver


def test_no_compound_section_reference_in_the_repository():
    """**The control.** Read the failure message before changing anything.

    A compound — `§46.5 §1.4` — claims a sub-clause of an ARCH-06 section.
    ARCH-06 defines no third level anywhere, so every one is unresolvable by
    construction. Resolve it against `01-architecture/` and cite the section
    that actually contains the rule.
    """
    findings = scan_repo()
    assert not findings, report(findings)


@pytest.mark.skipif(not VAULT.is_dir(), reason="vault not mounted")
def test_no_compound_section_reference_in_the_current_decision_records():
    """The ratified amendment carried six. The register carried one."""
    findings = scan_vault(VAULT)
    assert not findings, report(findings)


def test_a_compound_reference_is_detected():
    """The guard's own negative control. One that cannot fire reads as
    coverage, which is the defect F7 demonstrates elsewhere in this suite."""
    hits = scan_text("the rule is §46.5 §1.4, which is load-bearing")
    assert len(hits) == 1
    assert hits[0][1] == "§46.5 §1.4"


def test_the_spelled_out_form_is_detected_too():
    """`§46.5 section 2.2` is the same error wearing different punctuation."""
    hits = scan_text("see §46.5 section 2.2 for the base run count")
    assert len(hits) == 1


def test_a_plain_section_reference_is_not_flagged():
    """§46.3 and §46.5 are real. Only the compound form is the error, and a
    guard that flagged ordinary citations would be noise nobody reads."""
    assert scan_text("§46.3 forbids it, and §46.5 sets the floor") == []


def test_a_documents_own_internal_numbering_is_not_flagged():
    """`determinism.py` cites §3.2 of the deterministic-oracles amendment, and
    FIX documents number their own sections. The first version of this guard
    flagged 29 such references across ~250 occurrences and was rebuilt."""
    assert scan_text("§3.2 requires a standing demonstration") == []
    assert scan_text("per §5.2, reversion is automatic") == []


def test_the_quote_marker_suppresses_a_line():
    """Text that quotes the error in order to CORRECT it must not fail the
    guard. The marker is explicit rather than inferred — detecting 'this is a
    correction' from surrounding prose would be guessing."""
    line = f'ratified carrying "§46.5 §1.4", which does not exist {QUOTE_MARKER}'
    assert scan_text(line) == []


def test_the_append_only_histories_are_out_of_scope_and_say_why():
    """They carry the struck references permanently and correctly — that is
    what makes the error diagnosable. Scanning them would guarantee a
    permanent failure."""
    assert "MILESTONE_LEDGER.md" in EXCLUDED
    assert "STRATEGY_HISTORY.md" in EXCLUDED


def test_the_report_names_the_file_and_the_line():
    findings = {"x.py": [(42, "§46.5 §1.4", "some line")]}
    out = report(findings)
    assert "x.py:42" in out and "§46.5 §1.4" in out
    assert QUOTE_MARKER in out


def test_an_empty_scan_reports_cleanly():
    assert "no compound" in report({})
