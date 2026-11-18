"""CL-772 (F91, HC-LEFTOVER-GATE / register I60): the close's leftover check
reads what a tag CLAIMS, not only its shape.

FIX_DRILL.md's 2026-10-13 addition (addendum 700): a leftover that needs
Hussain is a row whose "Needs a ruling" cell says so, never only a sentence in
the ledger the sitting can miss (rule 2); a FIXED leftover lands only in files
this build already changes, its own diff (rule 1(a)); an id must RESOLVE
(rule 3). Before CL-772 `check_leftovers` read the tag's shape and that its id
was issued, so a `RULING CL-n` on a row whose cell reads `no`, and a
`FIXED CL-n` whose row's files the build never touched, both passed.

Each plant has a GREEN twin on the same path. research/R-CL772-773-leftover-claims.md.
"""
from __future__ import annotations

from adaptive_apex.governance import handoff_check as HC

KNOWN = {"CL-900", "CL-901", "CL-902", "CL-903"}.__contains__
# CL-900: an OPEN row whose cell reads `no` (ruling not owed by the row)
# CL-901: an OPEN row whose cell reads `**YES** - ...` (owed)
# CL-902: a SETTLED row whose cell reads `no` (its ask is moot)
NEEDS = {"CL-900": False, "CL-901": True, "CL-902": True}
# CL-903: a row whose Where names adaptive_apex/x/fixed.py
WHERE = {"CL-903": ["adaptive_apex/x/fixed.py"], "CL-900": [], "CL-901": [], "CL-902": []}


def _check(block, *, diff=None, needs=NEEDS, where=WHERE, known=KNOWN):
    return HC.check_leftovers(block, known, ruling_f=needs.get,
                              where_f=lambda i: where.get(i, []),
                              diff_f=(lambda: diff) if diff is not None else None)


# ---------------------------------------------------------------- RULING CL-n
def test_plant_ruling_tag_on_a_row_whose_cell_asks_for_no_ruling_is_refused():
    ok, why = _check("LEFTOVERS: D1 or D2 goes to Hussain — `RULING CL-900`\n")
    assert not ok
    assert "RULING CL-900" in why and "Needs a ruling" in why


def test_twin_ruling_tag_on_a_row_whose_cell_owes_a_ruling_passes():
    ok, why = _check("LEFTOVERS: D1 or D2 goes to Hussain — `RULING CL-901`\n")
    assert ok, why


def test_twin_ruling_tag_on_a_settled_row_passes():
    """a row no longer open has no ask left to lose: the tag is moot, not wrong"""
    ok, why = _check("LEFTOVERS: the placebo window — `RULING CL-902`\n")
    assert ok, why


# ---------------------------------------------------------------- FIXED CL-n
def test_plant_fixed_tag_whose_row_files_are_outside_the_builds_diff_is_refused():
    ok, why = _check("LEFTOVERS: a stray reader — `FIXED CL-903`\n",
                     diff={"adaptive_apex/y/other.py", "MILESTONE_LEDGER.md"})
    assert not ok
    assert "FIXED CL-903" in why and "diff" in why


def test_twin_fixed_tag_whose_row_file_is_in_the_builds_diff_passes():
    ok, why = _check("LEFTOVERS: a stray reader — `FIXED CL-903`\n",
                     diff={"adaptive_apex/x/fixed.py", "MILESTONE_LEDGER.md"})
    assert ok, why


def test_plant_fixed_tag_on_a_row_naming_no_file_is_refused():
    """a row whose Where names no path cannot be shown inside any diff"""
    ok, why = _check("LEFTOVERS: something — `FIXED CL-900`\n", diff={"a.py"})
    assert not ok and "names no file" in why


def test_fixed_check_is_not_applied_without_a_diff_reader():
    """the legs read the world they are given: no diff reader, no diff leg"""
    ok, why = _check("LEFTOVERS: a stray reader — `FIXED CL-903`\n", diff=None)
    assert ok, why


# ---------------------------------------------------------------- resolve
def test_plant_an_id_issued_but_struck_does_not_resolve():
    ok, why = HC.check_leftovers("LEFTOVERS:\n- CL-904: x\n", {"CL-904"}.__contains__,
                                 active_f={"CL-904": False}.get)
    assert not ok and "CL-904" in why


def test_twin_an_issued_active_id_resolves():
    ok, why = HC.check_leftovers("LEFTOVERS:\n- CL-904: x\n", {"CL-904"}.__contains__,
                                 active_f={"CL-904": True}.get)
    assert ok, why


# ---------------------------------------------------------------- the live readers
def test_live_ruling_reader_reads_the_cell_as_the_sitting_reads_it():
    """`needs_ruling` is the row OPEN with a NOT_OWED cell, read by
    alerts/rulings.ruling_cell - the one reader the sitting uses (CL-641)."""
    rows = {"CL-1": "no", "CL-2": "**YES** — which owner governs", "CL-3": "no"}
    f = HC.ruling_reader(rows.get, open_rows={"1", "2"})
    assert f("CL-1") is False          # open, not owed: the ask is invisible
    assert f("CL-2") is True           # open, owed
    assert f("CL-3") is True           # settled: moot


def test_build_diff_counts_the_commit_that_landed_the_addendum():
    """an addendum lands in the build's own commit and cannot cite its own sha
    (measured on the ledger at eb1510a2: of 33 FIXED tags, 27 are inside the
    cited commits' diff and 32 once the landing commit counts)"""
    files = {"aaaaaaa1": {"x.py"}, "bbbbbbb2": {"y.py", "MILESTONE_LEDGER.md"}}
    d = HC.build_diff("## Addendum 9 — cites aaaaaaa1\n", 9,
                      is_commit_f=lambda t: t in files, landing_f=lambda n: "bbbbbbb2",
                      files_f=files.__getitem__)
    assert d == {"x.py", "y.py", "MILESTONE_LEDGER.md"}


def test_where_path_form_is_the_doors_own():
    """the copy in handoff_check (the nightly may not import the door, HC-39d)
    reads exactly what the door writes"""
    from adaptive_apex.governance import fault_intake as FI
    assert HC.WHERE_PATH.pattern == FI._PATH.pattern
