"""Station 1 for the L05 cluster (fault log CL-36, CL-79): does a persisted
G1 door record state its own decision?

WHAT THIS MEASURES, over the stores the rows name and nothing else
(data/loop_state/bg_failures.jsonl, data/loop_state/bg_passes.jsonl), on the
C8b g1_door_values block only -- the verdict-word-only g1_doors block carries
no value and is not a door record:

  1  REPLAY (CL-79). Per door, the stored (value, threshold) pair replayed
     through the comparison its OWN consumer applies -- l_emitter.DOOR_STEP,
     the published +-1-step sensitivity -- and counted against the stored
     state. A disagreement is a record that cannot reproduce its verdict.
  2  REASON vs STATE (CL-36). Per door: FAILED rows whose reason says "not
     evaluated" (the kc_reason-or-fallback in robustness_gate.assemble), and
     PASSED rows whose reason is blank (_door's empty-on-pass branch).
  3  BRANCH RECOVERABILITY. For kc1/kc2 the rule that judged the row depends
     on the COMPARATOR's sign, which the record does not carry. Counted: rows
     where the sign-crossed branch is the only reading that makes the stored
     state true, i.e. rows whose branch must be INFERRED to be read at all.
  4  SERIALISATION. Non-finite thresholds actually on disk, with the run dates
     they carry, so a legacy artefact is not restated as a live fault.

It asserts nothing and fixes nothing. Determinism: no clock, no randomness;
the only inputs are the two stores and the comparison table imported from the
consumer that publishes it.

Usage:  py -3.14 scripts/measure_door_record.py [--json PATH]
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting.l_emitter import DOOR_STEP, _passes   # noqa: E402

STORES = ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl")
BLOCK = "g1_door_values"
#: the stem of the fallback texts assemble() writes when kc_reason is empty.
NOT_EVALUATED = "not evaluated"


def _rows(root: str, store: str):
    path = os.path.join(root, store)
    if not os.path.isfile(path):
        return
    needle = b'"' + BLOCK.encode() + b'"'
    with open(path, "rb") as fh:
        for raw in fh:
            if needle not in raw:
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if isinstance(row.get(BLOCK), dict):
                yield row


def _blank_door() -> dict:
    return {
        "rows": 0, "states": collections.Counter(),
        "numeric_pair": 0, "no_pair": 0,
        "replay_agrees": 0, "replay_disagrees": 0, "replay_uncomputable": 0,
        "failed_reason_not_evaluated": 0, "passed_reason_blank": 0,
        "failed_reason_blank": 0, "nonfinite_threshold": 0,
        "sign_crossed_only_reading": 0, "examples": [],
    }


def measure(root: str = ".") -> dict:
    per_door: dict = collections.defaultdict(_blank_door)
    nonfinite_dates: collections.Counter = collections.Counter()
    per_store: collections.Counter = collections.Counter()
    for store in STORES:
        for row in _rows(root, store):
            per_store[store] += 1
            run_on = str(row.get("run_on") or "?")
            for door, rec in (row[BLOCK] or {}).items():
                if not isinstance(rec, dict):
                    continue
                d = per_door[door]
                d["rows"] += 1
                state = str(rec.get("state") or "?")
                d["states"][state] += 1
                reason = str(rec.get("reason") or "")
                if state == "FAILED":
                    if NOT_EVALUATED in reason.lower():
                        d["failed_reason_not_evaluated"] += 1
                    elif not reason:
                        d["failed_reason_blank"] += 1
                elif state == "PASSED" and not reason:
                    d["passed_reason_blank"] += 1

                v, t = rec.get("value"), rec.get("threshold")
                numeric = (isinstance(v, (int, float)) and not isinstance(v, bool)
                           and isinstance(t, (int, float))
                           and not isinstance(t, bool))
                if numeric and not (math.isfinite(v) and math.isfinite(t)):
                    d["nonfinite_threshold"] += 1
                    nonfinite_dates[run_on] += 1
                    numeric = False
                if not numeric:
                    d["no_pair"] += 1
                    if state in ("PASSED", "FAILED"):
                        d["replay_uncomputable"] += 1
                    continue
                d["numeric_pair"] += 1
                spec = DOOR_STEP.get(door)
                if spec is None or state not in ("PASSED", "FAILED"):
                    d["replay_uncomputable"] += 1
                    continue
                cmp_op = spec[0]
                replayed = ("PASSED" if _passes(cmp_op, float(v), float(t))
                            else "FAILED")
                if replayed == state:
                    d["replay_agrees"] += 1
                    continue
                d["replay_disagrees"] += 1
                # the sign-crossed branch of kill_criteria judges by
                # DIFFERENCE, and value is then a ratio across signs: a
                # negative ratio with a PASSED state is exactly that branch,
                # and the record carries no marker for it.
                if state == "PASSED" and float(v) < 0:
                    d["sign_crossed_only_reading"] += 1
                if len(d["examples"]) < 3:
                    d["examples"].append({
                        "strategy_id": row.get("strategy_id"),
                        "store": store, "run_on": run_on,
                        "state": state, "value": v, "threshold": t,
                        "cmp": cmp_op, "replayed": replayed,
                        "kc1_benchmark_met": row.get("kc1_benchmark_met"),
                    })
    out = {
        "rows_with_door_values": dict(per_store),
        "nonfinite_threshold_by_run_on": dict(nonfinite_dates.most_common()),
        "doors": {},
    }
    for door, d in sorted(per_door.items()):
        out["doors"][door] = {**d, "states": dict(d["states"])}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    m = measure(a.root)
    print("rows carrying g1_door_values:")
    for k, v in m["rows_with_door_values"].items():
        print("  %6d  %s" % (v, k))
    print()
    hdr = ("door", "rows", "PASS", "FAIL", "CE", "rep+", "rep-",
           "uncomp", "F:not-eval", "P:blank", "signX")
    print("%-22s %6s %6s %6s %4s %6s %6s %7s %11s %8s %6s" % hdr)
    for door, d in m["doors"].items():
        s = d["states"]
        print("%-22s %6d %6d %6d %4d %6d %6d %7d %11d %8d %6d" % (
            door, d["rows"], s.get("PASSED", 0), s.get("FAILED", 0),
            s.get("CANNOT_EVALUATE", 0), d["replay_agrees"],
            d["replay_disagrees"], d["replay_uncomputable"],
            d["failed_reason_not_evaluated"], d["passed_reason_blank"],
            d["sign_crossed_only_reading"]))
    print()
    if m["nonfinite_threshold_by_run_on"]:
        print("non-finite thresholds on disk, by run_on:",
              m["nonfinite_threshold_by_run_on"])
    for door, d in m["doors"].items():
        for ex in d["examples"]:
            print("  EXAMPLE %s: %s" % (door, ex))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(m, fh, indent=1, default=str)
        print("\nwrote", a.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
