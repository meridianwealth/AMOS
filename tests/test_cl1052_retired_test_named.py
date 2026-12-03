"""F38 / CL-1052: check T reads a test file the build DELETED as a retired name, never a wrong one.

Since CL-1000 (c499d622), `_files_line_tests` reads a `FILES.` line too. Addendum 1237 (F38 / CL-724) names
`tests/test_cl135_dial_seed.py` "(deleted)", which f9f3313c retired on purpose. T then read it as *"declared test
file(s) that do not exist"*, and the nightly REOPENED F38 on 2026-12-01 on a reading that is not true. The
addendum is append-only, so the record could never cure it.

The mechanism: a selected test file that is absent from disk, and whose deletion git records in HEAD's history, is
RETIRED. It is dropped from the selection (pytest cannot run a deleted file) and named in T's detail with the
deleting commit. A name git never knew stays a WRONG name and still fails T, as the docstring of `_tests_static`
asks.
"""
from __future__ import annotations

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import handoff_check as HC

RETIRED = "tests/test_cl135_dial_seed.py"        # deleted by f9f3313c (F38 / CL-724), addendum 1237
TYPO = "tests/test_cl135_dial_sed.py"            # a name git never knew
KEPT = "tests/test_cl724_rejudge_dial_retired.py"


def _verify(sel, **kw):
    a = AS.Assignment(cluster="F1-X", session="S", handed_on="2026-11-01", handed_by="t", rows=[], number=1)
    c = type("C", (), {"rows": [], "files": ["scripts/counterfactual_cost_rejudge.py"]})()
    return HC.verify("F1-X", state={"F1-X": [a]}, clusters={"F1-X": c}, open_rows=set(), known_cl=lambda x: True,
                     ledger="", head="h", handoff_rows=[], select_f=lambda f, extra=(): list(sel),
                     at_head_f=lambda fs: (True, []), run_tests=False, static_tests=True, **kw)


def test_plant_a_test_file_the_build_deleted_is_not_read_as_a_wrong_name():
    """Addendum 1237's case, read through the real git history: RED before CL-1052 on 'do not exist'."""
    v = _verify([KEPT, RETIRED])
    ok, why = v["checks"]["T"]
    assert "do not exist" not in why, why
    assert RETIRED not in v["tests"] and KEPT in v["tests"]


def test_plant_the_retired_file_is_named_with_the_commit_that_deleted_it():
    v = _verify([KEPT, RETIRED])
    assert set(v.get("retired_tests", {})) == {RETIRED}
    assert v["retired_tests"][RETIRED].startswith("f9f3313c")
    assert RETIRED in v["checks"]["T"][1] and "retired" in v["checks"]["T"][1]


def test_twin_a_name_git_never_knew_still_fails_t_as_a_wrong_name():
    v = _verify([KEPT, TYPO])
    ok, why = v["checks"]["T"]
    assert ok is False and "do not exist" in why and TYPO in why
    assert not v.get("retired_tests")


def test_a_selection_of_retired_files_only_verifies_nothing_and_says_so():
    """Dropping a retired file never turns an empty selection into a pass."""
    v = _verify([RETIRED])
    ok, why = v["checks"]["T"]
    assert ok is False and "no test reaches" in why


def test_retired_tests_reads_the_deletion_only_for_a_file_absent_from_disk():
    seen = []
    kept, retired = HC.retired_tests([KEPT, RETIRED, TYPO], exists_f=lambda t: t == KEPT,
                                     deleted_f=lambda t: seen.append(t) or ("abc1234" if t == RETIRED else None))
    assert kept == [KEPT, TYPO] and retired == {RETIRED: "abc1234"} and seen == [RETIRED, TYPO]
