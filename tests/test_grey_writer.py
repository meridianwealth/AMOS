"""The single-writer boundary: the tester's ink is grey, and only grey.

The traps these tests pin (R-CL-17/20, T-R10; build order P1's DoD):

* **A non-grey field is refused BY NAME** — there is no (row, column)
  API to smuggle a recipe or judge write through.
* **Every non-grey cell is byte-identical after a full grey update** —
  the boundary proven on the sheet, not asserted in prose.
* **Status stays inside the ratified vocabulary** via the scorecard
  writer's own check (reused, not re-implemented).
* **The tester never creates rows** — a missing row routes back through
  intake, not around it.
"""

import openpyxl
import pytest

from adaptive_apex.reporting.scorecard_writer import SHEET_SCORECARD
from adaptive_apex.testing.grey_writer import GreyBoundary, write_grey

HEADERS = ["Strategy ID & version", "E9 · Entry trigger",
           "F24 · Creation score (frozen)",
           "F26 · Status (shadow | passed | failed | parked | retired)",
           "F26 · Status reason",
           "F23 · Judge summary",
           "F25 · Running score (forward only; paper < live)",
           "Counterparty act — observed (forward)"]


def _book(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET_SCORECARD
    ws.append(HEADERS)
    ws.append(["S-T-1", "trailing 252-bar return > 0", 0.97,
               "passed", "judge passed", "G1 PASS x8", None, None])
    p = tmp_path / "book.xlsx"
    wb.save(p)
    return p


class TestBoundary:
    def test_a_non_grey_field_is_refused_by_name(self, tmp_path):
        p = _book(tmp_path)
        with pytest.raises(GreyBoundary, match="creation loop's ink"):
            write_grey(p, "S-T-1", {"running_score": 0.1,
                                    "creation_score": 0.5})

    def test_non_grey_cells_are_byte_identical_after_a_full_update(self, tmp_path):
        p = _book(tmp_path)
        write_grey(p, "S-T-1", {
            "status": "passed:T1",
            "status_reason": "promoted to paper; parity streak 20 bars",
            "running_score": 0.042,
            "counterparty_act": "none observed"})
        ws = openpyxl.load_workbook(p)[SHEET_SCORECARD]
        row = [c.value for c in ws[2]]
        assert row[1] == "trailing 252-bar return > 0"   # E9 untouched
        assert row[2] == 0.97                            # F24 untouched
        assert row[5] == "G1 PASS x8"                    # F23 untouched
        assert row[3] == "passed:T1"
        assert row[6] == 0.042

    def test_status_stays_inside_the_ratified_vocabulary(self, tmp_path):
        p = _book(tmp_path)
        with pytest.raises(Exception, match="ratified vocabulary"):
            write_grey(p, "S-T-1", {"status": "vibing"})

    def test_the_tester_never_creates_rows(self, tmp_path):
        p = _book(tmp_path)
        with pytest.raises(GreyBoundary, match="never CREATES"):
            write_grey(p, "S-GHOST", {"running_score": 0.1})

    def test_an_empty_update_is_refused(self, tmp_path):
        with pytest.raises(GreyBoundary, match="say what changed"):
            write_grey(_book(tmp_path), "S-T-1", {})
