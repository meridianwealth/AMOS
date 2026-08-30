"""Regenerate the F-series workbook from the records. The book is a REPORT.

Usage:
    python scripts/regenerate_scorecard.py --generated-on 2026-08-28

Reads `data/trials/kc4_pool.jsonl` and
`data/calibration/judge_calibration.jsonl`; renders the Trial registry and
Judge record sheets; leaves the Forward record empty (Phase 6) and writes
Strategy-scorecard rows for the judged strategies at status `calibration`
(R-CL-20: no calibration row may read `passed`).

Idempotent: two runs over the same records produce the same book. A workbook
locked by Excel is reported as the reason for a refused write, not worked
around.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import openpyxl                                            # noqa: E402

from adaptive_apex.reporting.scorecard_writer import (     # noqa: E402
    SHEET_JUDGE, SHEET_SCORECARD, SHEET_TRIALS,
    ScorecardWriteRefused, scorecard_row, write_judge_records,
    write_trial_registry)
from adaptive_apex.research.trial_registry import read     # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
BOOK = REPO / "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
CALIBRATION = REPO / "data" / "calibration" / "judge_calibration.jsonl"
BATCH_DIR = REPO / "data" / "batches"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generated-on", required=True)
    args = ap.parse_args()

    trials = read(POOL)
    records = []
    if CALIBRATION.exists():
        records = [json.loads(l) for l in
                   CALIBRATION.read_text(encoding="utf-8").splitlines()
                   if l.strip()]
    # Batch rows — the loop's own spawned strategies, judged on the one
    # honest holdout look. Unlike calibration rows these MAY mint a status:
    # `passed` where the judge passed AND the SPA door held (final_pass),
    # `failed` otherwise, with the deciding gate in the reason.
    batch_records = []
    if BATCH_DIR.exists():
        for f in sorted(BATCH_DIR.glob("batch_*.jsonl")):
            batch_records += [json.loads(l) for l in
                              f.read_text(encoding="utf-8").splitlines()
                              if l.strip()]
    # The background daemon's pass rows are batch records too — the same
    # judge, one candidate per batch. A pass whose (family, instrument)
    # already passed in an EARLIER row is a duplicate re-ask (the
    # addendum-141 weekend defect): it enters as `parked`, never as a
    # second `passed` — same spec, same data, same verdict is one
    # strategy, and the tester's intake must see exactly one.
    bg_passes = REPO / "data" / "loop_state" / "bg_passes.jsonl"
    seen_specs = set()
    if bg_passes.exists():
        for l in bg_passes.read_text(encoding="utf-8").splitlines():
            if not l.strip():
                continue
            r = json.loads(l)
            key = (r.get("family"), r.get("universe") or
                   r.get("instrument"))
            if key in seen_specs:
                r["final_pass"] = False
                r["judgement_reason"] = (
                    "duplicate re-ask of an identical spec on identical "
                    "data (addendum 141); parked, not passed")
                r["_parked_duplicate"] = True
            else:
                seen_specs.add(key)
            r.setdefault("universe", r.get("instrument"))
            batch_records.append(r)

    wb = openpyxl.load_workbook(BOOK)
    n_trials = write_trial_registry(wb[SHEET_TRIALS], trials)
    n_judge = write_judge_records(wb[SHEET_JUDGE],
                                  records + batch_records,
                                  generated_on=args.generated_on)

    # Strategy-scorecard rows for the judged set, at status `calibration` —
    # never `passed` from a calibration run (R-CL-20). The sheet's 53 columns
    # are filled sparsely: id, family/instrument context and status; the full
    # F-field render arrives with the first spawned batch, whose rows carry
    # real F17-F28 values.
    sheet = wb[SHEET_SCORECARD]
    if sheet.max_row > 1:
        sheet.delete_rows(2, sheet.max_row - 1)
    headers = [str(c.value or "") for c in sheet[1]]

    def col(prefix):
        for i, h in enumerate(headers, 1):
            if h.startswith(prefix):
                return i
        return None

    c_id = col("Strategy ID")
    c_status = col("F26 · Status")
    c_reason = col("F26 · Status reason")
    written = 0
    for r in sorted(records, key=lambda x: str(x.get("strategy_id"))):
        row_obj = scorecard_row(
            strategy_id=str(r.get("strategy_id")), status="calibration",
            has_silent_e_field=False)
        row = written + 2
        if c_id:
            sheet.cell(row, c_id, row_obj.strategy_id)
        if c_status:
            sheet.cell(row, c_status, row_obj.status)
        if c_reason:
            sheet.cell(row, c_reason,
                       (f"{r.get('judgement')}: judged in "
                        f"{r.get('batch_id')}; no status minted from "
                        "calibration (R-CL-20)"))
        written += 1
    n_batch_rows = 0
    for r in sorted(batch_records,
                    key=lambda x: str(x.get("strategy_id"))):
        status = ("passed" if r.get("final_pass") else
                  "parked" if r.get("_parked_duplicate") else "failed")
        row_obj = scorecard_row(
            strategy_id=str(r.get("strategy_id")), status=status,
            has_silent_e_field=False)
        row = written + 2
        if c_id:
            sheet.cell(row, c_id, row_obj.strategy_id)
        if c_status:
            sheet.cell(row, c_status, row_obj.status)
        if c_reason:
            sheet.cell(row, c_reason,
                       (f"{r.get('judgement')} in {r.get('batch_id')}: "
                        f"{str(r.get('judgement_reason'))[:180]}"))
        written += 1
        n_batch_rows += 1

    try:
        wb.save(BOOK)
    except PermissionError:
        raise SystemExit(
            f"REFUSED: {BOOK.name} is locked (open in Excel?). The book is "
            "generated output; close it and re-run — nothing is lost, the "
            "records are the source.")

    print("scorecard regenerated")
    print(f"  trial rows   {n_trials}")
    print(f"  judge rows   {n_judge}")
    print(f"  card rows    {written} "
          f"({written - n_batch_rows} calibration, {n_batch_rows} batch)")
    print(f"  forward rows 0 (Phase 6, deliberately)")


if __name__ == "__main__":
    main()
