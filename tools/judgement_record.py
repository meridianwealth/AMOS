"""The creation loop's FULL judgement record, printed (CL-87, F09).

    py -3.14 tools/judgement_record.py                 # the count and every open batch
    py -3.14 tools/judgement_record.py --reconstruct   # what the prose log can say
                                                       # about the UNEXPLAINED ones
    py -3.14 tools/judgement_record.py --reconstruct --write
                                                       # record those readings, once

Any "N failed in M judgements" figure about the creation loop is read here:
`adaptive_apex/research/judgement_record.py` reconciles the trial pool, the
judged-row files and the run journal, and never edits any of them. Both
judges are counted (CL-502): the timing judge's BG batches and the premium
stage's hold judgements, split by judge beside the total.

`--write` appends one RETROSPECTIVE `judge_abandoned` row per batch the log
reading explains, each quoting its two log lines, through the journal's own
writer and lock. It is idempotent: a batch that already carries one is
skipped. The pool's batches stay unresolved — the registry's own rule.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import judgement_record as jr  # noqa: E402
from adaptive_apex.research import loop_record as lr  # noqa: E402

STATE = REPO / "data" / "loop_state"


def paths():
    return {"pool": REPO / "data" / "trials" / "kc4_pool.jsonl",
            "passes": STATE / "bg_passes.jsonl",
            "failures": STATE / "bg_failures.jsonl",
            "events": STATE / lr.EVENTS_BASENAME,
            # CL-502: a hold BASKET's judged row lives in the bucket record
            "bucket_record": STATE / "bg_bucket_verdicts.jsonl"}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reconstruct", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    p = paths()
    rec = jr.reconcile(**p)
    c = jr.counts(rec)
    if a.json:
        print(json.dumps(c, indent=1))
    else:
        print(c["sentence"])
        print(f"  registered {c['registered']}; with a full row {c['with_row']}; "
              f"summary only {c['summary_only']}; open {c['open']}")
        print(f"  by judge {c['by_judge']}; rows with no run record "
              f"{c['rows_without_run_record']}")
        for b, r in sorted(rec.items()):
            if r["status"].startswith("OPEN"):
                print(f"  {r['status']:<20} {b}  registered {r['registered']}")
    if not a.reconstruct:
        return 0
    unexplained = [b for b, r in rec.items() if r["status"] == jr.OPEN_UNEXPLAINED]
    log = STATE / "bg_run.log"
    lines = (log.read_text(encoding="utf-8", errors="replace").splitlines()
             if log.exists() else [])
    found = jr.reconstruct_from_log(lines, unexplained)
    print(f"\nlog reading explains {len(found)} of {len(unexplained)} "
          "unexplained open batch(es):")
    for f in found:
        print(f"  {f['batch_id']}: {f['evidence'][0]!r} -> {f['evidence'][1][:90]!r}")
    if not a.write:
        print("(dry run: --write records them)")
        return 0
    done = {e.get("batch_id") for e in lr.read_events(p["events"])
            if e.get("event") == "judge_abandoned"}
    w = lr.RunRecord(lambda: p["events"], loop="creation-backfill",
                     run_id=f"backfill-{lr.iso(lr.clock())}-{os.getpid()}")
    w.armed = True             # a writer of retrospective rows, not a run
    n = 0
    for f in found:
        if f["batch_id"] in done:
            continue
        if w.event("judge_abandoned", severity="WARN", durable=True,
                   ref_run_id=None, ref_seq=None, **f):
            n += 1
    prior = sum(1 for r in rec.values() if r["status"] == jr.OPEN_RECONSTRUCTED)
    print(f"wrote {n} retrospective judge_abandoned row(s); {prior} were "
          "already on the record before this run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
