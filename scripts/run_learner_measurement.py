"""Run the H32 learner analyzers on demand and file their receipts (C3,
charter build order, 2026-09-19).

The nightly runs them only in the weekly heavy pass (Sunday). This runner
evaluates the three analyzers - `analyze_creation_learning`,
`analyze_fabric_learning`, `analyze_tester_learning` - for one `--run-on`
day and APPENDS every receipt to the harness ledger with its inputs note
prefixed ``manual H32 measurement`` (the C2 marking: same ledger as the
nightly's, marked), then writes a summary file under
data/health/learner_measurements/. The learner report cards
(reporting/learner_projection.py) fold the newest day per learner and,
within it, the last receipt per question in ledger order - so a manual
run on the heavy day's date supersedes that day's nightly answers by
ledger order, never by clock. No clock is read here: `--run-on` is the
one date and it is threaded in.

Usage: python scripts/run_learner_measurement.py --run-on 2026-09-19
       [--root .] [--health-root data/health] [--dry-run]
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health.learning_health import (                     # noqa: E402
    analyze_creation_learning, analyze_fabric_learning,
    analyze_tester_learning, lesson_word)
from adaptive_apex.health.ledger import HarnessLedger                  # noqa: E402

MARK = "manual H32 measurement"
OUT_DIRNAME = "learner_measurements"
from adaptive_apex.health.allocator_learning import analyze_allocator_learning   # noqa: E402

ANALYZERS = (("creation", analyze_creation_learning),
             ("fabric", analyze_fabric_learning),
             ("tester", analyze_tester_learning),
             # F4 (2026-09-20): the allocator's learner
             ("allocator", analyze_allocator_learning))


def measure(run_on: str, *, root: str = ".", health_root: str = "data/health",
            dry_run: bool = False) -> dict:
    ledger = HarnessLedger(root=health_root)
    summary = {"run_on": run_on, "mark": MARK, "groups": {}, "filed": 0,
               "basis": ("the three H32 analyzers of health/learning_health.py, "
                         "run on demand; one receipt per question on the "
                         "harness ledger, marked manual H32 measurement")}
    for key, fn in ANALYZERS:
        receipts, stats = fn(run_on, root=root)
        rows = []
        for r in receipts:
            marked = dataclasses.replace(
                r, inputs_note=f"{MARK} · {r.inputs_note or 'see detail'}")
            if not dry_run:
                ledger.append(marked)
            summary["filed"] += 0 if dry_run else 1
            rows.append({"question": r.question_id.split(".")[-1],
                         "outcome": r.outcome, "detail": r.detail,
                         "component": r.component_label})
        summary["groups"][key] = {"receipts": rows, "stats": stats,
                                  "word": lesson_word(receipts) if receipts
                                  else "not graded"}
    if not dry_run:
        out_dir = os.path.join(health_root, OUT_DIRNAME)
        os.makedirs(out_dir, exist_ok=True)
        out = os.path.join(out_dir, f"learners_{run_on}.json")
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=1, sort_keys=True)
        summary["path"] = out
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--health-root", default="data/health")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    s = measure(a.run_on, root=a.root, health_root=a.health_root,
                dry_run=a.dry_run)
    for key, g in s["groups"].items():
        print(f"{key}: {g['word']}")
        for r in g["receipts"]:
            print(f"   {r['question']:<18} {r['outcome']:<8} {r['detail'][:96]}")
    print(f"filed {s['filed']} receipt(s){' (dry run)' if a.dry_run else ''}"
          + (f" -> {s['path']}" if s.get("path") else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
