r"""Station 1 for the F117 cluster (fault log CL-414, CL-419): what does the
loop-learning stage census (`adaptive_apex/health/loop_stages.py`) make of the
receipt chain, and what does a module that only NAMES stores do to it?

It reads the LIVE tree (through `live_root`, the one resolver) with THIS
tree's code, prints one JSON document to stdout, writes nothing, asserts
nothing and fixes nothing. No clock, no randomness.

  A  CL-414. `derive` as it runs, then again with "receipts" removed from
     `EXCLUDED_DATA_DIRS`: which loop names `data/receipts/chain.jsonl`, in
     which bucket (own / shared / reads), named by which files. Stage 3 grades
     a loop's OWN stores only, so a store landing in `shared` is still not
     graded. Also: which loop closures hold the chain's two writers, and which
     modules besides `loop_stages` read the same exclusion constant (each is a
     nightly question that moves with it).
  B  CL-419. For every module under `adaptive_apex/governance/`, how many
     loop-owned stores it names; then `derive` with the largest such table
     added to EVERY loop's closure, against `derive` as it runs: the learning
     reads gained per loop pair, with no read of any store behind them.

Usage:  py -3.14 scripts/measure_f117_stage_census.py
"""

from __future__ import annotations

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from adaptive_apex.governance.live_root import live_root   # noqa: E402
from adaptive_apex.health import loop_stages as ls          # noqa: E402

CHAIN = "data/receipts/chain.jsonl"
WRITERS = ("scripts/receipt_events.py", "adaptive_apex/runtime/command_executor.py")


def _rel(path: str, root: str) -> str:
    return os.path.relpath(path, root).replace("\\", "/")


def _where(d: dict, rel: str) -> dict:
    out = {}
    for loop, x in d.items():
        for bucket in ("own", "shared"):
            if rel in x[bucket]:
                out[loop] = {"bucket": bucket, "named_by": x[bucket][rel]}
        for other, m in x["reads_learning"].items():
            if rel in m:
                out[loop] = {"bucket": f"reads_learning<-{other}", "named_by": m[rel]}
        for other, m in x["reads_observer"].items():
            if rel in m:
                out[loop] = {"bucket": f"reads_observer<-{other}", "named_by": m[rel]}
    return out


def leg_a(root: str) -> dict:
    as_runs = ls.derive(root)
    saved = ls.EXCLUDED_DATA_DIRS
    try:
        ls.EXCLUDED_DATA_DIRS = saved - {"receipts"}
        unexcluded = ls.derive(root)
    finally:
        ls.EXCLUDED_DATA_DIRS = saved
    closures = {loop: {_rel(f, root) for f in ls.closure_files(root, s["entries"])}
                for loop, s in ls.LOOPS.items()}
    consumers = []
    pat = re.compile(r"\bEXCLUDED_DATA_DIRS\b")
    for f in sorted(glob.glob(os.path.join(root, "adaptive_apex", "**", "*.py"), recursive=True)):
        rel = _rel(f, root)
        if rel == "adaptive_apex/health/loop_stages.py":
            continue
        with open(f, encoding="utf-8") as fh:
            if pat.search(fh.read()):
                consumers.append(rel)
    return {
        "census_loops": sorted(ls.LOOPS),
        "receipts_excluded": "receipts" in ls.EXCLUDED_DATA_DIRS,
        "owner_by_convention": ls.owner_of(CHAIN),
        "chain_as_runs": _where(as_runs, CHAIN),
        "chain_receipts_unexcluded": _where(unexcluded, CHAIN),
        "writers_in_closures": {w: sorted(l for l, c in closures.items() if w in c)
                                for w in WRITERS},
        "other_readers_of_the_exclusion": consumers,
    }


def leg_b(root: str) -> dict:
    stores = ls.discover_stores(root)
    tables = []
    for f in sorted(glob.glob(os.path.join(root, "adaptive_apex", "governance", "*.py"))):
        named, _amb = ls.stores_named_by([f], root, stores)
        owners: dict = {}
        for rel in named:
            o = ls.owner_of(rel)
            if o:
                owners[o] = owners.get(o, 0) + 1
        if owners:
            tables.append({"module": _rel(f, root), "loop_stores_named": owners,
                           "total": sum(owners.values())})
    tables.sort(key=lambda t: (-t["total"], t["module"]))
    base = ls.derive(root)
    closures = {loop: {_rel(f, root) for f in ls.closure_files(root, s["entries"])}
                for loop, s in ls.LOOPS.items()}
    in_closure = {t["module"]: sorted(l for l, c in closures.items() if t["module"] in c)
                  for t in tables}
    out = {"governance_modules_naming_loop_stores": tables, "in_loop_closures": in_closure}
    if not tables:
        return out
    top = os.path.join(root, *tables[0]["module"].split("/"))
    orig = ls.closure_files
    try:
        ls.closure_files = lambda repo, entries: orig(repo, entries) + [top]
        planted = ls.derive(root)
    finally:
        ls.closure_files = orig
    gained = {}
    for loop in ls.LOOPS:
        for other in ls.LOOPS:
            if other == loop:
                continue
            a = set(base[loop]["reads_learning"].get(other, {}))
            b = set(planted[loop]["reads_learning"].get(other, {}))
            gained[f"{loop}<-{other}"] = {"as_runs": len(a), "with_table_imported": len(b),
                                          "gained": sorted(b - a)}
    out["planted_import"] = tables[0]["module"]
    out["learning_reads_per_pair"] = gained
    return out


def main() -> int:
    root = str(live_root())
    doc = {"root": root, "code": HERE, "CL-414": leg_a(root), "CL-419": leg_b(root)}
    json.dump(doc, sys.stdout, indent=1, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
