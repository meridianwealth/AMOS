"""F03 / CL-1349 — the own-measurement leg, read-only on the live stores.

Usage:  py -3.14 research/measure_cl1349_variant_count.py <loop_state dir> <out.json>

Reads bg_progress.jsonl, bg_failures.jsonl and bg_parked.jsonl through
`durable_replace.read_shared_bytes` (CL-351), never writes a store, and
reports:
  1. the store's variant count per instrument under the pre-build predicate
     (prefix match on TRIAL_OUTCOMES) and the built one (`rdp.is_trial`, when
     present), and the keys where they differ;
  2. keys that carry ONLY post-gate non-trial marks (no completed round trip,
     infeasible window): each passed the gate, and the pre-build context
     counted it for the rest of its run date;
  3. the cells whose LATEST park is variant_cap: their recorded count against
     today's store count, and how many the knock-again would admit on its
     next visit (store count + 1 <= recorded cap);
  4. the newest run date of those standing parks (a park whose cell the loop
     no longer visits is not re-asked by any count).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict

from adaptive_apex.research import required_depth as rdp
from adaptive_apex.runtime.durable_replace import read_shared_bytes

NON_TRIAL_POST_GATE = ("no completed round trip in the development span",
                       "infeasible window ex ante")
CAP_RE = re.compile(r"(\d+) variants spent on this instrument; MinBTL cap (\d+)")


def _rows(path):
    for line in read_shared_bytes(path).decode("utf-8", "replace").splitlines():
        line = line.strip()
        if line:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def _key(cell):
    parts = str(cell or "").split("|")
    if len(parts) < 2:
        return None
    iv = parts[2][1:] if len(parts) > 2 and parts[2].startswith("@") else "1d"
    return (parts[0], parts[1], iv)


def main(state_dir, out):
    progress = list(_rows(f"{state_dir}/bg_progress.jsonl"))
    failures = list(_rows(f"{state_dir}/bg_failures.jsonl"))
    old_pred = lambda o: o.startswith(rdp.TRIAL_OUTCOMES)
    new_pred = getattr(rdp, "is_trial", old_pred)
    trial_old, trial_new, non_trial = set(), set(), set()
    for r in progress:
        k, o = _key(r.get("cell")), str(r.get("outcome") or "")
        if k is None:
            continue
        if old_pred(o):
            trial_old.add(k)
        if new_pred(o):
            trial_new.add(k)
        if o.startswith(NON_TRIAL_POST_GATE):
            non_trial.add(k)
    store = rdp.variants_spent(
        ({"cell": f"{a}|{b}|@{c}", "outcome": "judged"} for a, b, c in trial_new),
        failures)
    only_non_trial = non_trial - trial_old
    latest = {}
    for r in _rows(f"{state_dir}/bg_parked.jsonl"):
        latest[(r.get("cell"), r.get("check"))] = r
    vc = [r for (c, chk), r in latest.items()
          if chk == "variant_cap" and r.get("state") == "PARKED"]
    admit, over_recorded, by_date = 0, 0, Counter()
    for r in vc:
        m = CAP_RE.search(str(r.get("measured") or ""))
        if not m:
            continue
        rec, cap = int(m.group(1)), int(m.group(2))
        now = store.get(str(r.get("instrument") or ""), 0)
        if now + 1 <= cap:
            admit += 1
            by_date[str(r.get("run_on"))] += 1
        if rec > now:
            over_recorded += 1
    res = {
        "progress_rows": len(progress), "failure_rows": len(failures),
        "trial_keys_prefix_predicate": len(trial_old),
        "trial_keys_is_trial": len(trial_new),
        "keys_counted_only_by_prefix": sorted("|".join(k) for k in trial_old - trial_new),
        "keys_with_only_post_gate_non_trial_marks": len(only_non_trial),
        "instruments_with_only_non_trial_keys": len({k[0] for k in only_non_trial}),
        "latest_variant_cap_parked_cells": len(vc),
        "of_which_admitted_at_todays_store_count": admit,
        "of_which_record_more_variants_than_store_holds": over_recorded,
        "admitted_by_park_run_on": dict(sorted(by_date.items())),
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps({k: v for k, v in res.items()
                      if k != "admitted_by_park_run_on"}, indent=1)[:3000])
    print("admitted by park run_on (newest 5):",
          list(res["admitted_by_park_run_on"].items())[-5:])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
