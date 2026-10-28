"""F118 / CL-422 (RULED by Hussain, ledger addendum 949): the release gate's
suite comparison NAMES every new item that fails in the candidate, and the
list never moves PASS or FAIL until CL-425's suite half is ruled.
"""
from __future__ import annotations

from adaptive_apex.governance import suite_compare as SC

BASE = {"t::old_a": SC.PASSED, "t::old_b": SC.PASSED}


def test_a_new_item_that_fails_is_named_and_the_status_does_not_move():
    cand = dict(BASE, **{"t::new_ok": SC.PASSED, "t::new_red": SC.FAILED,
                         "t::new_err": SC.ERROR, "t::new_skip": SC.SKIPPED})
    r = SC.compare(BASE, cand)
    assert r["new_failing"] == ["t::new_err", "t::new_red"]
    assert r["new_items"] == ["t::new_err", "t::new_ok", "t::new_red", "t::new_skip"]
    assert r["status"] == SC.compare(BASE, dict(BASE, **{"t::new_ok": SC.PASSED}))["status"]
    assert r["regressions"] == []


def test_plant_a_failing_base_item_is_a_regression_and_never_a_new_failure():
    """The twin: an item present at base keeps the ruled regression rule."""
    cand = dict(BASE, **{"t::old_b": SC.FAILED})
    r = SC.compare(BASE, cand, cand_retry={"t::old_b": SC.FAILED})
    assert r["new_failing"] == [] and r["status"] == SC.FAIL
    assert [x["item"] for x in r["regressions"]] == ["t::old_b"]


def test_no_new_items_reads_an_empty_list_never_a_missing_key():
    r = SC.compare(BASE, dict(BASE))
    assert r["new_failing"] == [] and r["new_items"] == []
