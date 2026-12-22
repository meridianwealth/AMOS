"""F139 / CL-1329: check T selects from what the fold CHANGED, not only from what the cluster DECLARED.

T selected its tests from `c.files`, the cluster's exclusive write claim (median 2 files), while G selected gates
from the fold's own changed paths (`close_range`, median 20). A13 measured 28 of 39 CLOSED closes leaving a
reachable test unrun, and a planted fault in `bar_completeness.py` (changed by the fold, declared by no claim)
passed T. The mechanism: `t_scope` splits the fold's changed paths into those T selects by the import closure,
as for a declared file, and the register's bookkeeping files (`role_cases.BOOKKEEPING`, whose fold edits are the
door's own lines), which T selects one step out; `verify` reads the fold through the same `close_range` G reads,
records the scope it used, and FAILS T when the fold cannot be read, never narrowing silently to the claim.
Research: research/R-F139-close-scope-and-reach.md.
"""
from __future__ import annotations

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import handoff_check as HC

DECLARED = ["adaptive_apex/governance/held_book_x.py"]
OUTSIDE = "adaptive_apex/data_vendors/bar_completeness.py"
BOOK = "adaptive_apex/governance/id_registry.py"


def _verify(fold, calls, **kw):
    a = AS.Assignment(cluster="F1-X", session="S", handed_on="2026-11-01", handed_by="t", rows=[], number=1)
    c = type("C", (), {"rows": [], "files": list(DECLARED)})()

    def select_f(files, extra=()):
        calls.append((list(files), list(extra)))
        return ["tests/test_x.py"]
    return HC.verify("F1-X", state={"F1-X": [a]}, clusters={"F1-X": c}, open_rows=set(), known_cl=lambda x: True,
                     ledger="", head="h", handoff_rows=[], select_f=select_f, fold_f=fold,
                     book_f=lambda fs: [f"tests/test_book_{len(fs)}.py"] if fs else [],
                     at_head_f=lambda fs: (True, []), run_tests=False, static_tests=True, **kw)


def test_plant_a_library_file_the_fold_changed_outside_the_claim_is_selected():
    """RED on HEAD: T selected from DECLARED alone, so OUTSIDE's tests were never run."""
    calls = []
    v = _verify(lambda: [OUTSIDE, BOOK, *DECLARED], calls)
    files, extra = calls[-1]
    assert OUTSIDE in files and set(DECLARED) <= set(files), files
    assert BOOK not in files and "tests/test_book_1.py" in extra
    assert v["t_scope"]["fold_only"] == [OUTSIDE] and v["t_scope"]["bookkeeping"] == [BOOK]


def test_twin_a_fold_inside_its_claim_selects_what_it_did_before():
    """GREEN twin: a fold that changed only its declared files and the door's lines selects the claim as before."""
    calls = []
    v = _verify(lambda: [*DECLARED, BOOK], calls)
    assert calls[-1][0] == DECLARED
    assert v["t_scope"]["fold_only"] == []


def test_plant_an_unread_fold_fails_t_and_never_narrows_to_the_claim():
    def boom():
        raise RuntimeError("git log failed")
    v = _verify(boom, [])
    ok, why = v["checks"]["T"]
    assert ok is False and "fold" in why and "git log failed" in why, why


def test_t_scope_splits_without_reading_git():
    scope = HC.t_scope(DECLARED, [OUTSIDE, BOOK, "research/R-x.md", *DECLARED])
    assert scope["closure"] == sorted(set(DECLARED) | {OUTSIDE, "research/R-x.md"})
    assert scope["bookkeeping"] == [BOOK]
    assert scope["fold_only"] == sorted({OUTSIDE, "research/R-x.md"})
