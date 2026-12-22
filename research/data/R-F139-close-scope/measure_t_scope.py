"""Read-only: for open hands with a fold, T's declared selection vs the fold's own changed paths."""
import sys, json
from pathlib import Path
root = Path.cwd(); sys.path.insert(0, str(root))
from adaptive_apex.governance import test_select as TS, handoff_check as HC, assignments as AS
from adaptive_apex.governance.test_index_cache import Cache
idx = TS.Index(root, scanned=TS.scan(root, cache=Cache(root, use_default=False)))
TS._INDEXES[str(root)] = idx
state = AS.load(); table = HC.cluster_table()
DOOR = {"adaptive_apex/governance/id_registry.py", "adaptive_apex/health/benchmark.py", "tools/fold_clusters.py",
        "tests/test_one_register.py", "MILESTONE_LEDGER.md"}
out = []
for key in sys.argv[1:]:
    a = AS.current(key, state=state); c = table.get(key)
    if a is None or c is None: print(key, "no hand"); continue
    rng = HC.close_range(a, repo=root, state=state, clusters=table)
    decl = list(c.files or ())
    changed = [p for p in rng.get("changed", []) if (root / p).exists()]
    nondoor = [p for p in changed if p not in DOOR]
    sd = TS.select(decl, index=idx); sf = TS.select(sorted(set(decl) | set(nondoor)), index=idx)
    sdoor = TS.select(sorted(set(changed) & DOOR), index=idx)
    gap = sorted(set(sf["tests"]) - set(sd["tests"]))
    row = dict(cluster=key, commits=len(rng["commits"]), declared=len(decl), changed=len(changed), nondoor=len(nondoor),
               t_decl=len(sd["tests"]), t_fold=len(sf["tests"]), whole_fold=sf["whole_suite"], unrun=len(gap),
               door_sel=len(sdoor["tests"]), door_whole=sdoor["whole_suite"], outside=sorted(set(nondoor) - set(decl))[:8])
    print(json.dumps(row)); out.append(row)
