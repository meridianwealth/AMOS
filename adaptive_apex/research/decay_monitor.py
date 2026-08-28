"""The decay monitor — the loop that carries telemetry to lessons, seam-first.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Phase 6's receiving half built the
router and the F25 ledger, and nothing CARRIED anything to them: an input
arriving today would be received and routed and then nothing would act. This
module is the missing leg — intake, routing, and the lesson each route files
— built against a PLACEHOLDER input so that the day real telemetry arrives it
lands in a pipeline that has already run end to end.

THE SEAM: A PLACEHOLDER INPUT IS DECLARED, NEVER DISGUISED
===========================================================
The estate's own standing rule: *"a self-declared placeholder is a SEAM, not
an absence."* Every intake row carries `kind: REAL | PLACEHOLDER`, the field
is REQUIRED, and it propagates to every lesson the row produces — a
placeholder can therefore exercise every joint of the pipeline while nothing
downstream can mistake its output for evidence. A row without the marking is
REFUSED: an unmarked input is exactly how synthetic data becomes real by
sitting still.

WHAT A LANE CONSUMER ACTUALLY DOES TODAY
=========================================
The router names destinations — "family_conventions re-validation",
"edge_map re-estimation", "retire" — and every one of those is a GOVERNANCE
or BUILD act that a later actor performs. The honest automatic act is to FILE
THE LESSON: `runtime/lesson_ledger` already exists for precisely this (*"what
went wrong, and what was actually done about it"*), a lesson stays open until
somebody resolves or REJECTS it with a reason, and it cannot be closed by
silence. So each actionable route records one lesson naming its required
response; acting on it closes it, declining it closes it honestly, and the
open count measures exactly the backlog Phase 6's lanes will work through.

"No action" routes file NO lesson — a lesson that says "nothing to learn"
would bury the real ones — but the processing is still recorded, so a quiet
snapshot is distinguishable from an unprocessed one.

IDEMPOTENT BY TELEMETRY ID
===========================
Each intake row carries an id; a processed id is skipped on re-run. The
monitor can therefore run on a schedule without double-filing lessons, and a
crash mid-run resumes rather than repeats.

DETERMINISM
===========
No clock — dates ride on the rows. No randomness. File I/O is append-only
JSONL on the estate's fold pattern.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from adaptive_apex.research.forward_feedback import (
    Attribution, F28Profile, ROUTE_DECAY, Telemetry, attribute)

#: Routes that require no lesson: nothing to act on, nothing to file.
NO_LESSON_ROUTES = frozenset({
    "no action — drawdown inside the resampled envelope is expected"})

INTAKE_FIELDS = ("telemetry_id", "kind", "date", "strategy_id",
                 "observed_cost_bps", "observed_delay_bars",
                 "observed_parameter_drift_steps", "observed_regime_lag_bars",
                 "observed_drawdown", "regime_edge_faded",
                 "running_score_fell", "source")


class DecayMonitorMisuse(Exception):
    """The monitor was asked to treat an input as something it is not."""


@dataclass(frozen=True)
class ProcessedRow:
    """One intake row's journey: routed, and what (if anything) was filed."""

    telemetry_id: str
    kind: str
    strategy_id: str
    attribution: Optional[Attribution]
    lesson_id: Optional[str]
    note: str = ""


def read_intake(path) -> tuple:
    """Every intake row, schema-checked. A missing file is an empty intake."""
    p = Path(path)
    if not p.exists():
        return ()
    rows = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        row = json.loads(line)
        missing = set(INTAKE_FIELDS) - set(row)
        if missing:
            raise DecayMonitorMisuse(
                f"intake row {i} is missing {sorted(missing)}. Every field "
                "appears in every row carrying null where unmeasured; an "
                "omitted field cannot be told from an unasked question.")
        if row["kind"] not in ("REAL", "PLACEBO", "PLACEHOLDER"):
            raise DecayMonitorMisuse(
                f"intake row {i} has kind {row['kind']!r}. An input that does "
                "not declare itself REAL or PLACEHOLDER is how synthetic "
                "data becomes real by sitting still.")
        rows.append(row)
    return tuple(rows)


def _telemetry(row) -> Telemetry:
    return Telemetry(
        strategy_id=row["strategy_id"],
        observed_cost_bps=row["observed_cost_bps"],
        observed_delay_bars=row["observed_delay_bars"],
        observed_parameter_drift_steps=row["observed_parameter_drift_steps"],
        observed_regime_lag_bars=row["observed_regime_lag_bars"],
        observed_drawdown=row["observed_drawdown"],
        regime_edge_faded=bool(row["regime_edge_faded"]),
        running_score_fell=bool(row["running_score_fell"]))


def _processed_ids(ledger_path) -> set:
    p = Path(ledger_path)
    if not p.exists():
        return set()
    return {json.loads(l)["telemetry_id"]
            for l in p.read_text(encoding="utf-8").splitlines() if l.strip()}


def run_monitor(*, intake_path, processed_path, lessons_path,
                profiles: dict) -> tuple:
    """One monitor pass: route every unprocessed row, file the lessons.

    `profiles` maps strategy_id -> F28Profile, built by the caller from the
    creation records (the calibration rows carry the dials). A strategy with
    no profile is SKIPPED with the reason — the router itself refuses empty
    profiles, and the monitor surfaces that refusal rather than swallowing it.
    """
    done = _processed_ids(processed_path)
    results = []
    for row in read_intake(intake_path):
        if row["telemetry_id"] in done:
            continue
        strategy_id = row["strategy_id"]
        profile = profiles.get(strategy_id)
        if profile is None:
            results.append(ProcessedRow(
                telemetry_id=row["telemetry_id"], kind=row["kind"],
                strategy_id=strategy_id, attribution=None, lesson_id=None,
                note="no F28 profile for this strategy; telemetry held, not "
                     "routed — routing without dials would retire on missing "
                     "instrumentation"))
            _append(processed_path, {"telemetry_id": row["telemetry_id"],
                                     "outcome": "held: no profile"})
            continue
        attribution = attribute(_telemetry(row), profile)
        lesson_id = None
        if attribution.route not in NO_LESSON_ROUTES:
            lesson_id = f"LESSON-{row['telemetry_id']}"
            _append(lessons_path, {
                "lesson_id": lesson_id,
                "kind": row["kind"],
                "date": row["date"],
                "source": f"decay_monitor:{row['telemetry_id']}"
                          f" ({row['source']})",
                "strategy_id": strategy_id,
                "cause": attribution.cause,
                "statement": (
                    f"[{row['kind']}] {strategy_id}: {attribution.cause} -> "
                    f"required response: {attribution.route}. "
                    f"{attribution.note}".strip()),
                "response_route": attribution.route,
                "resolved": False,
            })
        _append(processed_path, {"telemetry_id": row["telemetry_id"],
                                 "outcome": attribution.cause})
        results.append(ProcessedRow(
            telemetry_id=row["telemetry_id"], kind=row["kind"],
            strategy_id=strategy_id, attribution=attribution,
            lesson_id=lesson_id,
            note="" if lesson_id else "no-action route; nothing filed"))
    return tuple(results)


def open_lessons(lessons_path, *, include_placeholders: bool = True) -> tuple:
    """The backlog Phase 6's lanes will work through."""
    p = Path(lessons_path)
    if not p.exists():
        return ()
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not include_placeholders and row["kind"] != "REAL":
            continue
        if not row.get("resolved"):
            out.append(row)
    return tuple(out)


def _append(path, row) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
