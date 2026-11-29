"""One decay-monitor pass: intake -> route -> lessons. Idempotent.

The intake seam is `data/forward/telemetry.jsonl`, where the venue adapter
will write rows of kind REAL; today it holds the declared PLACEHOLDER row
that keeps the pipeline exercised. F28 profiles come from the calibration
records — the dials as recorded at creation, unmeasured ones honestly None.

Usage:
    python scripts/run_decay_monitor.py
"""

from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.research.decay_monitor import (   # noqa: E402
    open_lessons, run_monitor)
from adaptive_apex.research.forward_feedback import F28Profile  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
INTAKE = REPO / "data" / "forward" / "telemetry.jsonl"
PROCESSED = REPO / "data" / "forward" / "processed.jsonl"
LESSONS = REPO / "data" / "forward" / "lessons.jsonl"
CALIBRATION = REPO / "data" / "calibration" / "judge_calibration.jsonl"


def profiles_from_calibration() -> dict:
    """F28 profiles from the creation records. Unmeasured dials stay None.

    The calibration rows carry the drawdown envelope implicitly through the
    judge's drawdown door; the parameter dial exists where the plateau ran.
    The cost and regime-lag dials are None for every strategy — open item #36
    and the unspent estimator-config trial — and the router skips them BY
    NAME rather than treating them as safe.
    """
    profiles = {}
    if not CALIBRATION.exists():
        return profiles
    for line in CALIBRATION.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        profiles[row["strategy_id"]] = F28Profile(
            cost_dial_bps=row.get("f28_cost_dial"),
            delay_dial_bars=row.get("f28_delay_dial"),
            parameter_dial_steps=row.get("f28_parameter_dial"),
            regime_lag_dial_bars=row.get("f28_regime_lag_dial"),
            bad_luck_dial_drawdown=row.get("f28_bad_luck_dial") or 0.25
            if row.get("g2_creation_score") is not None else None)
    return profiles


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    results = run_monitor(intake_path=INTAKE, processed_path=PROCESSED,
                          lessons_path=LESSONS,
                          profiles=profiles_from_calibration())
    print("decay monitor pass")
    print(f"  processed this pass: {len(results)}")
    for r in results:
        cause = r.attribution.cause if r.attribution else "held"
        print(f"    [{r.kind}] {r.strategy_id}: {cause}"
              + (f" -> lesson {r.lesson_id}" if r.lesson_id else
                 f" ({r.note})" if r.note else ""))
    backlog = open_lessons(LESSONS)
    real = open_lessons(LESSONS, include_placeholders=False)
    print(f"  open lessons: {len(backlog)} total, {len(real)} REAL")
    if backlog and not real:
        print("  (every open lesson is a PLACEHOLDER — the pipeline is "
              "exercised, no real evidence exists yet)")


if __name__ == "__main__":
    main()
