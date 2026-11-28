"""C2 (charter build order, 2026-09-19; B-029 / B-050): check ONE spec
component with the health checker's OWN monitors, on demand.

The crew page's "Run a check now" toasted "pass · receipted" for a check
that never ran. This is the runner that button's signed envelope reaches
through the executor (CMD-007). It evaluates the question-bank monitors
whose id starts with ``Q<component>.`` — the same registry the nightly
walks — appends one receipt per result to the harness ledger with the
inputs note prefixed ``manual check (CMD-007)``, and writes a summary file
(the executor's witness). It fixes nothing and runs nothing else.

Usage: python scripts/run_component_check.py --component N --run-on D
       [--root .] [--health-root data/health]

Exit 0 when the check RAN, whatever it found (a RED result is a result);
non-zero only when the check could not run (bad component, no monitors).
The clock is read once, at the edge, for the MonitorContext.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health.ledger import (CheckReceipt, HarnessLedger,   # noqa: E402
                                         component_score)
from adaptive_apex.health.monitors import MonitorContext, build_registry  # noqa: E402
from adaptive_apex.health.question_bank import COMPONENTS               # noqa: E402

LENS = {"C": "CORRECT", "A": "ALIVE", "G": "GROUNDED", "P": "PRODUCTIVE"}
OUT_DIRNAME = "component_checks"


def check_component(no: int, run_on: str, *, now: float, root: str = ".",
                    health_root: str = "data/health") -> dict:
    """Evaluate the component's monitors, append the receipts, return the
    summary (also written under health_root/component_checks/)."""
    if no not in COMPONENTS:
        raise SystemExit(f"component {no} is not one of the spec's 1..50")
    label, loop = COMPONENTS[no]
    reg = build_registry()
    qids = sorted(q for q in reg if q.split(".")[0] == f"Q{no}")
    if not qids:
        raise SystemExit(f"no monitor is wired for component {no} ({label})")
    ctx = MonitorContext(run_on=run_on, now=now, root=root,
                         health_root=health_root)
    ledger = HarnessLedger(root=health_root)
    receipts, results = [], []
    for qid in qids:
        res = reg[qid](ctx)
        lens = LENS.get(qid.split(".")[1][0], "CORRECT")
        rec = CheckReceipt(
            run_on=run_on, checker=lens, component_no=no,
            component_label=label, question_id=res.qid,
            outcome=res.outcome, seed=None,
            inputs_note="manual check (CMD-007) · " + (res.inputs_note or "see detail"),
            detail=res.detail)
        ledger.append(rec)
        receipts.append(rec)
        results.append({"qid": res.qid, "lens": lens, "outcome": res.outcome,
                        "detail": res.detail, "inputs_note": res.inputs_note})
    score = component_score(receipts)
    summary = {"component": no, "label": label, "loop": loop, "run_on": run_on,
               "monitors": len(qids), "results": results,
               "word": score["word"], "failing_lens": score["failing_checker"],
               "per_lens": score["per_checker"],
               "basis": ("the question bank's monitors for this component, "
                         "evaluated on demand; one receipt each on the "
                         "harness ledger, marked manual check (CMD-007)")}
    out_dir = os.path.join(health_root, OUT_DIRNAME)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"c{no}_{run_on}.json")
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(out, json.dumps(summary, indent=1, sort_keys=True), encoding="utf-8")
    summary["path"] = out
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--component", type=int, required=True)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--health-root", default="data/health")
    a = ap.parse_args(argv)
    now = time.time()                      # the edge's one clock read
    s = check_component(a.component, a.run_on, now=now, root=a.root,
                        health_root=a.health_root)
    print(f"component {s['component']} {s['label']}: {s['word']} "
          f"({s['monitors']} monitors; failing lens {s['failing_lens'] or 'none'}) "
          f"-> {s['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
