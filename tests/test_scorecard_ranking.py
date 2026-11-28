"""The strategy scorecard's R and V must obey their own pre-registered spec.

Open items #25 and #27 were both instances of one shape: a rule written into the
scorecard's header comments and signed before any result was seen, then silently
contradicted by the values actually recorded (R ties broken into consecutive ranks
where the spec says averaged; rows left ranking in an arena they had moved out of).
That is the R-002 pattern — two sources for one number, one of them quietly wrong.

These tests close the loop by making the spec executable, so the contradiction
cannot reappear unnoticed the next time the book is re-ranked.
"""
from collections import Counter, defaultdict

import pytest

from tools import scorecard_rank

pytest.importorskip("openpyxl")

pytestmark = pytest.mark.skipif(
    not scorecard_rank.WORKBOOK.exists(),
    reason="strategy scorecard workbook not present",
)


@pytest.fixture(scope="module")
def rows():
    _workbook, rows = scorecard_rank.load()
    return rows


def test_every_row_is_ranked(rows):
    assert len(rows) == 244
    assert sorted(row["v"] for row in rows) == list(range(1, len(rows) + 1))


def test_r_raw_reproduces_from_the_judgments_log(rows):
    """R_raw is derived, not authored: P x G x D x C must rebuild every recorded value."""
    mismatched = [row["id"] for row in rows if row["r_raw_recomputed"] != row["r_raw"]]
    assert mismatched == []


def test_r_is_the_averaged_rank_percentile_of_its_arena(rows):
    mismatched = [(row["id"], row["r_recorded"], row["r"])
                  for row in rows if row["r"] != row["r_recorded"]]
    assert mismatched == []


def test_tied_raw_scores_share_one_averaged_r(rows):
    """The R1 spec says "Ties = averaged rank" — tied rows cannot be separated."""
    sizes = Counter(row["family"] for row in rows)
    grouped = defaultdict(list)
    for row in rows:
        arena = row["family"] if sizes[row["family"]] >= scorecard_rank.FAMILY_FLOOR else "global"
        grouped[(arena, row["r_raw"])].append(row)

    tied = [group for group in grouped.values() if len(group) > 1]
    assert tied, "expected at least one tied pair in the book"
    for group in tied:
        assert len({row["r"] for row in group}) == 1, (
            f"tied rows {[row['id'] for row in group]} carry different R values")


def test_rows_rank_in_the_arena_they_actually_belong_to(rows):
    """A family at or above the floor ranks within itself; below it, globally."""
    sizes = Counter(row["family"] for row in rows)
    for row in rows:
        expected = (f"fam n={sizes[row['family']]}"
                    if sizes[row["family"]] >= scorecard_rank.FAMILY_FLOOR
                    else "global fallback")
        assert row["arena_marker"] == expected == row["arena_marker_expected"], row["id"]


def test_v_is_verdict_tiered_then_ranked_by_conviction_times_disagreement(rows):
    mismatched = [(row["id"], row["v_recorded"], row["v"])
                  for row in rows if row["v"] != row["v_recorded"]]
    assert mismatched == []

    tiers = [scorecard_rank.VERDICT_TIERS[row["verdict"]]
             for row in sorted(rows, key=lambda row: row["v"])]
    assert tiers == sorted(tiers), "slot must precede review, which must precede reject"


def test_wave_one_is_the_top_k_of_the_queue(rows):
    flagged = {row["id"] for row in rows if row["wave1_recorded"]}
    expected = {row["id"] for row in rows if row["v"] <= scorecard_rank.WAVE_K}
    assert flagged == expected
    assert len(flagged) == scorecard_rank.WAVE_K


def test_the_workbook_on_disk_satisfies_the_pre_registered_rules(rows):
    assert scorecard_rank.verify(rows) == []
