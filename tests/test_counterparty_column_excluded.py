"""Col 25 must not reach anything that computes R, V, T or U.

The column's header comment says it is "NOT AN INPUT TO R, V, T OR U". A comment
is a claim, not a guarantee — and this programme's recurring defect is exactly a
written rule that the implementation quietly contradicts (open items #25, #30,
#31). So the exclusion is proven here by mutation rather than asserted: write
arbitrary values into col 25 for all 244 rows and require every derived quantity
to come out bit-for-bit unchanged.

R's inputs were pre-registered and owner-signed before any panel or backtest
result existed. Admitting a post-hoc observational field into them would void
that pre-registration, which is why this is a test and not a note.
"""
import shutil

import pytest

from tools import scorecard_rank

pytest.importorskip("openpyxl")

pytestmark = pytest.mark.skipif(
    not scorecard_rank.WORKBOOK.exists(),
    reason="strategy scorecard workbook not present",
)

COUNTERPARTY_COL = 25
SENTINEL = "MUTATED — if this reaches a score, the exclusion is broken"


def _derived(rows):
    """Everything the screen computes, keyed by strategy."""
    return {
        row["id"]: (row["r_raw"], row["r"], row["arena_marker"], row["v"],
                    row["verdict"], row["u_testable"], row["wave1_recorded"])
        for row in rows
    }


@pytest.fixture(scope="module")
def baseline():
    _workbook, rows = scorecard_rank.load()
    return _derived(rows)


def test_the_column_exists_and_is_populated(baseline):
    import openpyxl

    sheet = openpyxl.load_workbook(scorecard_rank.WORKBOOK)[scorecard_rank.SHEET_SCORECARD]
    assert sheet.max_column >= COUNTERPARTY_COL
    header = sheet.cell(1, COUNTERPARTY_COL)
    assert "Counterparty act" in str(header.value)
    assert header.comment is not None
    assert "NOT AN INPUT TO R, V, T OR U" in header.comment.text
    assert len(baseline) == 244


def test_mutating_the_column_changes_no_derived_value(tmp_path, baseline):
    """The structural proof: if col 25 fed anything, this would diverge."""
    import openpyxl

    mutated_path = tmp_path / "mutated.xlsx"
    shutil.copy(scorecard_rank.WORKBOOK, mutated_path)

    workbook = openpyxl.load_workbook(mutated_path)
    sheet = workbook[scorecard_rank.SHEET_SCORECARD]
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, 1).value is not None:
            sheet.cell(row, COUNTERPARTY_COL).value = SENTINEL
    workbook.save(mutated_path)

    _workbook, rows = scorecard_rank.load(mutated_path)
    assert _derived(rows) == baseline
    assert scorecard_rank.verify(rows) == []


def test_the_recompute_never_reads_the_column():
    """Col 25 is not among the columns any derivation reads.

    Checked against INPUT_COLUMNS rather than every COL_* constant: the module
    also names columns it *writes* (R, V, U, and the dissent shadow), and a
    written column is not an input. The distinction is the whole point here.
    """
    assert COUNTERPARTY_COL not in scorecard_rank.INPUT_COLUMNS
    assert max(scorecard_rank.INPUT_COLUMNS) < COUNTERPARTY_COL
    assert COUNTERPARTY_COL not in set(scorecard_rank.GATE_FACTORS)


def test_t_and_u_derive_from_the_judgments_log_which_has_no_such_column():
    """T and U are panel products; the panel sheet has no counterparty-act field."""
    import openpyxl

    workbook = openpyxl.load_workbook(scorecard_rank.WORKBOOK)
    judgments = workbook[scorecard_rank.SHEET_JUDGMENTS]
    headers = [str(judgments.cell(1, col).value or "").lower()
               for col in range(1, judgments.max_column + 1)]
    assert not any("counterparty act" in h or "observed" in h for h in headers)
    # The judges also never see it: they score blind, before any run exists.
    assert judgments.max_column == 24


def test_the_post_test_outcomes_log_is_keyed_by_run_not_by_trade():
    """DR03 scopes the log to run level; trade-level linkage stays deferred."""
    import openpyxl

    sheet = openpyxl.load_workbook(scorecard_rank.WORKBOOK)["Post-test outcomes"]
    headers = [str(sheet.cell(1, col).value or "") for col in range(1, sheet.max_column + 1)]
    assert headers[1] == "run_id"
    assert any("Counterparty act" in h for h in headers)
    assert not any("trade_id" in h.lower() for h in headers)
