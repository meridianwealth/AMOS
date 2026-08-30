"""The grey-field writer — the testing loop's ONLY hand on the scorecard.

**THE SINGLE-WRITER RULE, MADE STRUCTURAL (R-CL-17/20, T-R10):** the
creation loop writes blue and amber (recipes, gates, creation scores,
judge records); this loop writes GREY — and grey is exactly FOUR columns,
named by header, with no generic cell access anywhere in this module:

* ``F26 · Status`` — stage transitions AFTER a pass (``passed:T0``,
  ``passed:T1`` … and the promotion judge's ``parked``/``retired``),
  always inside the ratified vocabulary via `scorecard_row`'s own check —
  the tester extends a base word with ``:detail``, never invents one.
* ``F26 · Status reason`` — the verdict's reason, verbatim from the
  verdict ledger.
* ``F25 · Running score`` — forward evidence only, paper weighted below
  live (T-R8's provisional 0.5 until measured).
* ``Counterparty act — observed (forward)`` — the telemetry store's
  per-period observation.

Everything else on the sheet is UNREPRESENTABLE here: the writer looks
up its four columns by exact header prefix at open time, and the write
call takes logical field names from a closed set — there is no
(row, column) API to smuggle a fifth column through. The boundary test
writes a synthetic book and asserts every non-grey cell byte-identical
after a full grey update.
"""

from __future__ import annotations

from typing import Mapping, Optional

from adaptive_apex.reporting.scorecard_writer import (
    SHEET_SCORECARD, ScorecardWriteRefused, scorecard_row)

#: logical field -> the exact header prefix it may touch. Closed.
GREY_COLUMNS = {
    "status": "F26 · Status (",
    "status_reason": "F26 · Status reason",
    "running_score": "F25 · Running score",
    "counterparty_act": "Counterparty act — observed",
}


class GreyBoundary(Exception):
    """The tester tried to touch a column that is not grey."""


def _columns(sheet) -> dict:
    headers = [str(c.value or "") for c in sheet[1]]
    out = {}
    for field, prefix in GREY_COLUMNS.items():
        for i, h in enumerate(headers, 1):
            if h.startswith(prefix):
                out[field] = i
                break
        else:
            raise GreyBoundary(
                f"grey column {prefix!r} not found on the sheet — the "
                "writer refuses rather than guessing a column index")
    id_col = next((i for i, h in enumerate(headers, 1)
                   if h.startswith("Strategy ID")), None)
    if id_col is None:
        raise GreyBoundary("no Strategy ID column; nothing addressable")
    out["_id"] = id_col
    return out


def write_grey(book_path, strategy_id: str, fields: Mapping,
               *, has_silent_e_field: bool = False) -> dict:
    """Update the four grey fields for one strategy row. Anything else
    in `fields` is refused BY NAME — the single-writer boundary is this
    function's whole reason to exist."""
    unknown = set(fields) - set(GREY_COLUMNS)
    if unknown:
        raise GreyBoundary(
            f"fields {sorted(unknown)} are not grey. The testing loop "
            "writes running score, status, status reason and the observed "
            "counterparty act — a recipe, a gate, a creation score or a "
            "judge record is the creation loop's ink (R-CL-17/20).")
    if not fields:
        raise GreyBoundary("an empty update writes nothing and means "
                           "nothing; say what changed")
    if "status" in fields:
        # the ratified vocabulary check is the scorecard writer's own —
        # reused, not re-implemented (R-002).
        scorecard_row(strategy_id=strategy_id,
                      status=str(fields["status"]),
                      has_silent_e_field=has_silent_e_field)

    import openpyxl
    wb = openpyxl.load_workbook(book_path)
    sheet = wb[SHEET_SCORECARD]
    cols = _columns(sheet)
    target: Optional[int] = None
    for r in range(2, sheet.max_row + 1):
        if sheet.cell(r, cols["_id"]).value == strategy_id:
            target = r
            break
    if target is None:
        raise GreyBoundary(
            f"{strategy_id}: no scorecard row. The tester never CREATES "
            "rows — the creation loop owns row existence; a missing row "
            "goes back through intake verification, not around it.")
    written = {}
    for field, value in fields.items():
        sheet.cell(target, cols[field], value)
        written[field] = value
    try:
        wb.save(book_path)
    except PermissionError:
        raise GreyBoundary(
            f"{book_path} is locked (open in Excel?). Nothing was "
            "written; the records remain the source — close it and "
            "re-run.")
    return written
