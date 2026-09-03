"""The scorecard as GENERATED output — the workbook written from the records.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The F-series workbook is the
creation loop's data model (four sheets mirroring four terminal nodes), and it
had zero writers: every row would have to be typed into Excel by hand, which
is the exact failure `post_test_record` already diagnosed for the v1.7 book —
*"the cause is not a format, it is a WRITER. Nobody does, so evidence
produced by code never reaches the library."* The v1.7 `Post-test outcomes`
sheet sat empty for a month next to complete runs on disk.

THE DIRECTION OF TRUTH
=======================
**The records are the source; the workbook is a REPORT.** `kc4_pool.jsonl`
and the calibration/judge records are append-only evidence; this module
renders them into the template's sheets. Regeneration is therefore idempotent
— run it twice, get the same book — and an edit typed into a generated sheet
is LOST on the next run, deliberately: the workbook is not an authoring
surface, and making hand edits survive would quietly re-create the two-source
drift (R-002's shape) that the archive/live split just resolved.

Headers are NEVER written. The template's header rows carry the ratified
schema and its provenance comments; the writer verifies each header it
expects and REFUSES on a mismatch rather than writing values under columns
that have moved — a value under the wrong header is worse than no value.

R-CL-24 AT THE WRITE BOUNDARY
==============================
*"a silent E field bars status passed."* The writer enforces it structurally:
`scorecard_row` refuses to render `status='passed'` for a strategy whose
`has_silent_e_field` flag is set. The bar lives here because this is the last
gate before the record becomes the thing operators read.

WHAT IS DELIBERATELY NOT WRITTEN
=================================
* **The Forward record sheet.** Phase 6's lanes are blocked on the deployment
  spec's telemetry; writing placeholder rows would manufacture forward
  evidence. The sheet keeps its headers and stays empty.
* **`passed` status from calibration rows.** The calibration run is
  CALIBRATION (R-CL-20): its verdicts render, its scores render, and its
  status column reads `calibration` — never `passed`, whatever the judgement
  says.

DETERMINISM
===========
No clock: `generated_on` is threaded. Rows are sorted by id. Two runs over
the same records produce byte-identical sheet contents.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

SHEET_TRIALS = "Trial registry (KC4)"
SHEET_JUDGE = "Judge record (F23–F28)"
SHEET_SCORECARD = "Strategy scorecard"
SHEET_FORWARD = "Forward record"


class ScorecardWriteRefused(Exception):
    """The writer declines to render something the records do not support."""


def _verify_headers(sheet, expected: Sequence[str]) -> None:
    """Refuse on any drift between the template and what the writer knows.

    Only the LEADING tokens are compared (headers carry long parentheticals);
    a moved or renamed column must stop the write, because a value under the
    wrong header is worse than no value.
    """
    actual = [str(c.value or "") for c in sheet[1]]
    for i, want in enumerate(expected):
        have = actual[i] if i < len(actual) else ""
        if not have.startswith(want):
            raise ScorecardWriteRefused(
                f"{sheet.title!r} column {i + 1} reads {have!r}, expected it "
                f"to start with {want!r}. The template's schema has moved; "
                "writing values under moved headers corrupts silently, so "
                "the writer stops instead.")


def _clear_data_rows(sheet) -> None:
    if sheet.max_row > 1:
        sheet.delete_rows(2, sheet.max_row - 1)


#: Leading tokens of each sheet's ratified headers, for the drift check.
TRIAL_HEADERS = ("Trial id", "Date", "Trial type", "Strategy ID",
                 "Family", "Instrument", "Regime label", "Cluster id",
                 "Held-out batch id", "Result summary", "Basis")
JUDGE_HEADERS = ("Strategy ID", "Held-out batch id", "Held-out window start",
                 "Held-out window end", "Embargo", "Data snapshot hash",
                 "Code hash", "Cost model version", "Benchmark version",
                 "G1", "G1", "G1", "G1", "G1", "G1",
                 "F28", "F28", "F28", "F28", "F28",
                 "G2", "G2", "G2", "G2", "G2", "G2",
                 "G3", "G3", "G3", "G4", "G4", "G4", "G4", "G5",
                 "Overall verdict", "Judge timestamp")


def write_trial_registry(sheet, trials: Sequence) -> int:
    """Render the KC4 pool. One row per trial, sorted by id."""
    _verify_headers(sheet, TRIAL_HEADERS)
    _clear_data_rows(sheet)
    for row, t in enumerate(sorted(trials, key=lambda x: x.trial_id), start=2):
        marker = " [RETROSPECTIVE]" if t.retrospective else ""
        sheet.cell(row, 1, t.trial_id)
        sheet.cell(row, 2, t.date)
        sheet.cell(row, 3, t.trial_type.value)
        sheet.cell(row, 4, t.strategy_id)
        sheet.cell(row, 5, t.family)
        sheet.cell(row, 6, t.instrument_bar_size)
        sheet.cell(row, 7, t.regime_label)
        sheet.cell(row, 8, t.cluster_id)
        sheet.cell(row, 9, t.held_out_batch_id)
        sheet.cell(row, 10, t.result_summary)
        sheet.cell(row, 11, (t.basis or "") + marker)
    return len(trials)


def write_judge_records(sheet, records: Sequence[Mapping], *,
                        generated_on: str) -> int:
    """Render judge/calibration records. One row per judged strategy."""
    _verify_headers(sheet, JUDGE_HEADERS)
    _clear_data_rows(sheet)
    ordered = sorted(records, key=lambda r: str(r.get("strategy_id")))
    for row, r in enumerate(ordered, start=2):
        doors = r.get("g1_doors") or {}
        sheet.cell(row, 1, r.get("strategy_id"))
        sheet.cell(row, 2, r.get("batch_id"))
        sheet.cell(row, 3, r.get("window_start"))
        sheet.cell(row, 4, r.get("window_end"))
        sheet.cell(row, 5, r.get("embargo_bars"))
        sheet.cell(row, 6, r.get("data_snapshot_hash"))
        sheet.cell(row, 7, r.get("code_hash"))
        sheet.cell(row, 8, r.get("cost_model_version"))
        sheet.cell(row, 9, r.get("benchmark_version"))
        sheet.cell(row, 10, r.get("g1_state"))
        sheet.cell(row, 11, doors.get("sample_sufficiency"))
        sheet.cell(row, 12, doors.get("parameter_plateau"))
        sheet.cell(row, 13, doors.get("regime_lag"))
        sheet.cell(row, 14, doors.get("drawdown_envelope"))
        sheet.cell(row, 15, doors.get("cost_speed_limit"))
        sheet.cell(row, 16, r.get("f28_cost_dial"))
        sheet.cell(row, 17, r.get("f28_delay_dial"))
        sheet.cell(row, 18, r.get("f28_parameter_dial"))
        sheet.cell(row, 19, r.get("f28_regime_lag_dial"))
        sheet.cell(row, 20, r.get("f28_bad_luck_dial"))
        sheet.cell(row, 21, doors.get("kc1_risk_gate"))
        sheet.cell(row, 22, r.get("g2_haircut_sharpe"))
        sheet.cell(row, 23, r.get("effective_trials"))
        sheet.cell(row, 24, r.get("clustering_method"))
        sheet.cell(row, 25, r.get("g2_creation_score"))
        sheet.cell(row, 26, r.get("spa_p_value"))
        sheet.cell(row, 27, r.get("g3_predicted_retention"))
        sheet.cell(row, 28, r.get("g3_threshold", "unruled"))
        sheet.cell(row, 29, r.get("g3_verdict", "recorded"))
        sheet.cell(row, 30, r.get("g4_correlation_to_book"))
        # R-CL-25 (2026-09-03): the shrink is removed; the cell now
        # carries the unmeasured-pair count, reading the old key only on
        # historical rows written before the change.
        sheet.cell(row, 31, r.get("g4_unmeasured_pairs",
                                  r.get("g4_shrunk_pairs")))
        sheet.cell(row, 32, r.get("g4_line", "unruled"))
        sheet.cell(row, 33, r.get("g4_verdict", "recorded"))
        sheet.cell(row, 34, r.get("g5_fade_rate"))
        sheet.cell(row, 35, r.get("judgement"))
        sheet.cell(row, 36, generated_on)
    return len(ordered)


@dataclass(frozen=True)
class ScorecardRow:
    """One Strategy-scorecard line, validated before it renders."""

    strategy_id: str
    status: str
    values: Mapping   # header-leading-token -> value


def scorecard_row(*, strategy_id: str, status: str,
                  has_silent_e_field: bool,
                  values: Optional[Mapping] = None) -> ScorecardRow:
    """Build one row, enforcing R-CL-24's bar at the write boundary."""
    admissible = ("shadow", "passed", "failed", "parked", "retired",
                  "calibration")
    if not any(status == s or status.startswith(s + ":") for s in admissible):
        raise ScorecardWriteRefused(
            f"status {status!r} is not in the ratified vocabulary "
            f"{admissible}; a free-text status is a state nothing downstream "
            "can route")
    if status == "passed" and has_silent_e_field:
        raise ScorecardWriteRefused(
            f"{strategy_id}: status 'passed' with a SPEC SILENT E-field. "
            "R-CL-24 bars passed while any E field is silent — the strategy "
            "advanced honestly, but it cannot be certified complete on a "
            "specification it does not fully state.")
    return ScorecardRow(strategy_id=strategy_id, status=status,
                        values=dict(values or {}))
