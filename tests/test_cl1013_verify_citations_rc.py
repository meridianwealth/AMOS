"""F45 / CL-1013: `tools/verify_citations.py` must FAIL an addendum that cites a file a clone
cannot carry, as `tests/test_addendum_citations_are_quote_verified.py`
`test_every_code_path_the_newest_addendum_names_resolves` does on the same text.

Before the fix the exit code read only `verify(a).ok`; `unresolvable_paths` was printed and
never entered the verdict (measured on addendum 1465, bare `safe_commit.py`, rc 0).
Note: research/R-CL1013-verify-citations-rc.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import verify_citations as vc  # noqa: E402
from adaptive_apex.governance.citation_check import (  # noqa: E402
    newest, unresolvable_paths, verify,
)

# A quote that literally appears in a file the addendum names, so the quote gate VERIFIES.
_QUOTE = '"Does the addendum you are about to commit cite anything real?"'
_HEAD = "## Addendum 9001 — planted for CL-1013\n\n"
_SOUND = _HEAD + f"Names `tools/verify_citations.py`, which opens {_QUOTE}.\n"
# The same addendum, plus a bare basename two code files share (addendum 1465's form).
_AMBIGUOUS = _SOUND + "It also changed `safe_commit.py`.\n"
# A path no clone carries at all.
_MISSING = _SOUND + "And `tools/no_such_file_cl1013.py`.\n"


def _run(monkeypatch, ledger: str, argv) -> int:
    monkeypatch.setattr(vc, "ledger_text", lambda: ledger)
    return vc.main(argv)


def test_plant_ambiguous_citation_fails_the_newest_gate(monkeypatch, capsys):
    """RED on HEAD: the quote gate verifies, the citation does not resolve, rc must be 1."""
    head = newest(_AMBIGUOUS)
    assert verify(head).ok                       # the quote gate alone passes it
    assert unresolvable_paths(head.text)         # the suite's node fails it
    assert _run(monkeypatch, _AMBIGUOUS, []) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out and "PASS." not in out


def test_twin_sound_addendum_passes_the_newest_gate(monkeypatch):
    """GREEN twin: the same path, every citation resolves, rc 0."""
    head = newest(_SOUND)
    assert verify(head).ok and not unresolvable_paths(head.text)
    assert _run(monkeypatch, _SOUND, []) == 0


def test_plant_missing_citation_fails_the_newest_gate(monkeypatch):
    assert _run(monkeypatch, _MISSING, []) == 1


def test_plant_ambiguous_citation_fails_by_number(monkeypatch):
    """`--number` is how drill step 19 checks an addendum named by number."""
    assert _run(monkeypatch, _AMBIGUOUS, ["--number", "9001"]) == 1


def test_twin_sound_addendum_passes_by_number(monkeypatch):
    assert _run(monkeypatch, _SOUND, ["--number", "9001"]) == 0


def test_audit_still_asserts_nothing(monkeypatch):
    """`--audit` reports over every addendum and never gates (its docstring)."""
    assert _run(monkeypatch, _AMBIGUOUS, ["--audit"]) == 0


def test_the_gate_and_the_suite_node_agree_on_the_same_text(monkeypatch):
    """R4 clause (a): two owners of one check must not contradict. For each planted text the
    gate's exit code is 0 exactly when the suite node's assertion would hold."""
    for text in (_SOUND, _AMBIGUOUS, _MISSING):
        head = newest(text)
        suite_passes = verify(head).ok and not unresolvable_paths(head.text)
        assert (_run(monkeypatch, text, []) == 0) == suite_passes
