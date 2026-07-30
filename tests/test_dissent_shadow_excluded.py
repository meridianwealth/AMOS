"""The dissent-fraction shadow column must not reach any derived value.

Open item #34. Until 2026-07-30 the U column's verdict term was a dissent
fraction `(n - majority) / n` over the non-abstaining judges, while U1 specifies
"normalised Shannon entropy over {slot, review, reject}". The superseded measure
is retained in col 26 so the correction stays auditable — but a retained measure
that still feeds something is worse than one that was deleted, because it looks
inert while it isn't.

So the exclusion is proven by mutation rather than asserted, the same method
`test_counterparty_column_excluded` uses for col 25: write a sentinel into the
shadow column across all 244 rows and require every derived quantity — R, T, U,
the band, U_testable and V — to come out bit-for-bit unchanged.
"""
import shutil

import pytest

from tools import scorecard_rank

pytest.importorskip("openpyxl")

pytestmark = pytest.mark.skipif(
    not scorecard_rank.WORKBOOK.exists(),
    reason="strategy scorecard workbook not present",
)

SHADOW_COL = scorecard_rank.COL_U_SHADOW
SENTINEL = "MUTATED — if this reaches a score, the exclusion is broken"


def _derived(rows):
    """Every quantity the screen computes, keyed by strategy."""
    return {
        row["id"]: (row["r_raw"], row["r"], row["arena_marker"], row["verdict"],
                    row["u_verdict"], row["u_spread"], row["u"], row["u_band"],
                    row["u_testable"], row["v"], row["wave1"])
        for row in rows
    }


@pytest.fixture(scope="module")
def baseline():
    _workbook, rows = scorecard_rank.load()
    return _derived(rows)


def test_the_shadow_column_exists_and_is_populated(baseline):
    import openpyxl

    sheet = openpyxl.load_workbook(scorecard_rank.WORKBOOK)[scorecard_rank.SHEET_SCORECARD]
    assert sheet.max_column >= SHADOW_COL
    header = sheet.cell(1, SHADOW_COL)
    assert "U_verdict_dissent_shadow" in str(header.value)
    assert header.comment is not None
    assert "NOT AN INPUT TO ANYTHING" in header.comment.text
    populated = sum(1 for r in range(2, sheet.max_row + 1)
                    if sheet.cell(r, 1).value is not None
                    and sheet.cell(r, SHADOW_COL).value not in (None, ""))
    assert populated == 244
    assert len(baseline) == 244


def test_mutating_the_shadow_column_changes_no_derived_value(tmp_path, baseline):
    """The structural proof: if col 26 fed anything, this would diverge."""
    import openpyxl

    mutated = tmp_path / "mutated.xlsx"
    shutil.copy(scorecard_rank.WORKBOOK, mutated)

    workbook = openpyxl.load_workbook(mutated)
    sheet = workbook[scorecard_rank.SHEET_SCORECARD]
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, 1).value is not None:
            sheet.cell(row, SHADOW_COL).value = SENTINEL
    workbook.save(mutated)

    _workbook, rows = scorecard_rank.load(mutated)
    assert _derived(rows) == baseline
    assert scorecard_rank.verify(rows) == []


def test_no_derivation_reads_the_shadow_column():
    assert SHADOW_COL not in scorecard_rank.INPUT_COLUMNS
    assert max(scorecard_rank.INPUT_COLUMNS) < SHADOW_COL
    assert SHADOW_COL not in set(scorecard_rank.GATE_FACTORS)


def test_u_verdict_is_entropy_not_the_dissent_fraction():
    """The correction itself: U's verdict term follows U1, not the shadow.

    Dissent cannot separate a 3-2 split from a 3-1-1 split — both score 0.400 —
    where entropy gives 0.613 and 0.865. Any row where the two measures differ
    must follow the entropy, or the correction was not applied.
    """
    _workbook, rows = scorecard_rank.load()
    differing = [r for r in rows if round(r["u_verdict"], 3) != round(r["u_verdict_dissent"], 3)]
    assert differing, "expected the two measures to disagree on real rows"
    for row in differing:
        recomputed = round(0.5 * row["u_verdict"] + 0.5 * row["u_spread"], 2)
        assert row["u"] == recomputed
        by_dissent = round(0.5 * row["u_verdict_dissent"] + 0.5 * row["u_spread"], 2)
        if by_dissent != recomputed:
            assert row["u"] != by_dissent


def test_abstaining_judges_count_toward_u_verdict_but_not_toward_t():
    """T1 excludes abstainers explicitly; U1 does not, and guards against it.

    U1: "two abstentions must not read as unanimity" — which is exactly what
    excluding them would produce on a row where the remainder agree.
    """
    workbook, rows = scorecard_rank.load()
    panel = scorecard_rank.read_panel(workbook)
    with_abstentions = [r for r in rows
                        if any(j["abstain"] for j in panel[r["id"]])]
    assert len(with_abstentions) == 12

    for row in with_abstentions:
        judgments = panel[row["id"]]
        all_verdicts = [j["verdict"] for j in judgments]
        kept = [j["verdict"] for j in judgments if not j["abstain"]]
        # U counts every recorded verdict...
        assert len(all_verdicts) == 5
        assert row["u_verdict"] == pytest.approx(
            scorecard_rank.verdict_entropy(judgments))
        # ...while T's rule drops the abstainers, and >=2 forces review.
        if len(all_verdicts) - len(kept) >= 2:
            assert row["verdict"] == "review"
