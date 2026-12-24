"""The recurring drift survey — G-18 (Builder Track).

THE GAP, NAMED (R3): drift.surveyed was the layer map's mtime — a real
timestamp, but of a DIFFERENT walk. No process re-walked the clause →
repo-artefact → test chains on a schedule, so a deleted pin was only
noticed at the next emit, and nothing recorded the walk history. This
script IS the recurring process: one real walk per invocation (the
nightly runner calls it), appended to data/health/drift_surveys.jsonl;
the emitter's drift.surveyed reads the newest walk row.

The walk checks EXISTENCE of both ends of each chain (repo artefact and
named test file) — pass/fail of the test is the suite's job, presence of
the pin is this walk's. A chain with a missing end is recorded BROKEN
with the missing path named; broken chains are findings, never dropped.

Determinism: run_on is threaded; no wall clock in the decision path.
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

STORE = os.path.join("data", "health", "drift_surveys.jsonl")

#: The surveyed chains — same six the emitter draws (single source would
#: be better; the emitter now READS this module's walk, so the list
#: lives here and only here).
CHAINS = [
    {"cl": "C-1.1", "f": "envelopes",
     "repo": "adaptive_apex/execution/cost_registry.py",
     "test": "tests/test_cost_registry_conformance.py"},
    {"cl": "C-1.2", "f": "orders",
     "repo": "adaptive_apex/execution/cost_registry.py",
     "test": "tests/test_cost_registry_conformance.py"},
    {"cl": "C-2.1", "f": "compliance",
     "repo": "adaptive_apex/runtime/pipeline.py",
     "test": "tests/test_screening_as_of.py"},
    {"cl": "C-3.1", "f": "money",
     "repo": "adaptive_apex/execution/cost_registry.py",
     "test": "tests/test_cost_registry_pipeline_integration.py"},
    {"cl": "C-3.2", "f": "changes",
     "repo": "MILESTONE_LEDGER.md",
     "test": "tests/test_claude_md_makes_no_stale_claims.py"},
    {"cl": "C-3.3", "f": "gaps",
     "repo": "adaptive_apex/execution/cost_registry.py",
     "test": "tests/test_cost_registry_conformance.py"},
]


def run_survey(root: str, *, run_on: str) -> dict:
    results = []
    aligned = 0
    for c in CHAINS:
        missing = [p for p in (c["repo"], c["test"])
                   if not os.path.exists(os.path.join(root, p))]
        st = "aligned" if not missing else "BROKEN"
        if not missing:
            aligned += 1
        results.append({**c, "st": st,
                        **({"missing": missing} if missing else {})})
    row = {"run_on": run_on, "chains": len(CHAINS), "aligned": aligned,
           "results": results,
           "by": "scripts/run_drift_survey.py (nightly via "
                 "health.scheduled_drills, F268 / CL-1301)"}
    store = os.path.join(root, STORE)
    os.makedirs(os.path.dirname(store), exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(store, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return row


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run_survey(root, run_on=args.run_on)))
