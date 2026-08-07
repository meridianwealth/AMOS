"""KC4 and KC5 — pre-registered as criteria, never pre-registered as computations.

STRATEGY_HISTORY.md §28 records both as NOT EVALUATED against S023. These tests
pin WHY, so the gap reads as a missing pre-registration rather than as
outstanding engineering — they are different things and only one of them is
work.
"""
import pytest

from adaptive_apex.strategy_testing.kill_criteria import (
    KC1_MULTIPLE, KC4_MISSING, KC5_MISSING, MULTIPLE_COMPARISONS_LEDGER,
    comparisons_count, kc4_readiness, kc5_readiness)


# ------------------------------------------------------------------ the ledger

def test_the_ledger_is_section_7s_four_counted_entries():
    """§7 lists five; §15 ratified that v4 consumes no comparison, because it
    was never run against validation data so no result was observed."""
    assert len(MULTIPLE_COMPARISONS_LEDGER) == 4
    joined = " ".join(MULTIPLE_COMPARISONS_LEDGER)
    assert "v1" in joined and "v2" in joined and "v3" in joined
    assert "SMA-50 on BTC" in joined
    assert "v4" not in joined, "§15 ratified that v4 consumes no comparison"


def test_both_readings_of_ideas_tried_so_far_are_exposed():
    """KC4 says 'the number of ideas tried so far', read when the candidate is
    judged. Whether that includes the candidate changes the bar, so both are
    reported rather than one being assumed."""
    assert comparisons_count(including_candidate=True) == 5
    assert comparisons_count(including_candidate=False) == 4


# --------------------------------------------------------------------- KC4

def test_kc4_is_not_evaluated_and_says_the_method_is_what_is_missing():
    r = kc4_readiness(3.4242)
    assert r["evaluated"] is False
    assert "no deflation method is pre-registered" in r["missing"]


def test_kc4_carries_every_input_a_ratified_method_would_consume():
    """So ratification is a one-line change, not a re-derivation."""
    r = kc4_readiness(3.4242)
    assert r["k_including_candidate"] == 5
    assert r["naive_bar"] == KC1_MULTIPLE
    assert r["kc1_margin_over_threshold"] == pytest.approx(3.4242 - 1.25)
    assert r["ledger"] == list(MULTIPLE_COMPARISONS_LEDGER)


def test_kc4_margin_is_absent_rather_than_zero_when_kc1_did_not_compute():
    """Absent and zero are different facts; a zero margin would read as a
    candidate that exactly met the naive bar."""
    assert kc4_readiness(None)["kc1_margin_over_threshold"] is None


# --------------------------------------------------------------------- KC5

def test_kc5_is_blocked_on_an_inapplicable_universe_not_on_missing_data():
    """§8's Phase 2 universe is 'qualifying top-10 coins', written when the
    candidate was v4. S023 is an equity ETF driven by S&P 500 breadth — the
    signal cannot be computed on a coin at all, so this is not a data gap that
    downloading assets would close."""
    r = kc5_readiness("ISUS")
    assert r["evaluated"] is False
    assert "top-10 coins" in r["registered_universe"]
    assert "cannot carry an S&P-500-breadth signal" in r["missing"]


def test_kc5_also_lacks_the_down_weighting_formula():
    """'fewer than one independent vote each' states a direction, not a weight."""
    assert "down-weighting has no stated formula" in KC5_MISSING


# ------------------------------------------------------- the safety property

@pytest.mark.parametrize("readiness", [kc4_readiness(2.0), kc5_readiness("ISUS")])
def test_an_unevaluated_criterion_never_reports_a_verdict(readiness):
    """**The load-bearing guard.** A criterion that was never computed must not
    carry a pass, and must not be omitted either — §6's wording is FAIL, not
    score, so a silently absent KC4 would read as three-of-five passing when it
    is three-of-three evaluated."""
    assert readiness["evaluated"] is False
    assert "pass" not in readiness
    assert readiness["missing"]


def test_the_two_reasons_are_different():
    """KC4 lacks a method; KC5 lacks a universe. Collapsing them into one
    'not evaluated' would hide that only one is fixable by choosing a formula."""
    assert KC4_MISSING != KC5_MISSING
    assert "deflation method" in KC4_MISSING
    assert "universe" in KC5_MISSING
