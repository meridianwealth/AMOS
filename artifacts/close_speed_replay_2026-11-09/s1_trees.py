# Resolve the record's commits, archive each tree (read-only git archive), compute gate closures.
import json, subprocess, sys, os, tarfile, io
from pathlib import Path
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
S = Path(sys.argv[1])
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import release_gates as RG
from adaptive_apex.governance import test_select as TS
from adaptive_apex.governance import import_graph as IG
rows = [json.loads(l) for l in open(REPO/"data/governance/gate_verdicts.jsonl", encoding="utf-8")]
def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True).stdout
full = {}
for c in sorted({r["commit"] for r in rows}):
    full[c] = git("rev-parse", c).decode().strip()
json.dump(full, open(S/"commits.json", "w"), indent=1)
gates = sorted({r["gate"] for r in rows})
out = {}
for short, sha in sorted(set((k[:8], v) for k, v in full.items())):
    d = S/"trees"/sha
    if not d.exists():
        d.mkdir(parents=True)
        blob = git("archive", "--format=tar", sha, "adaptive_apex", "scripts", "tools")
        with tarfile.open(fileobj=io.BytesIO(blob)) as t:
            t.extractall(d, filter="data")
    rg = RG.gate_index(d)
    sc = TS.scan(d)
    graph = {rel: set(im) for rel, im in sc["imports"].items()}
    res = {}
    for g in gates:
        if not (d/g).is_file():
            res[g] = None; continue
        start = set(sc["imports"].get(g, ())) | set(sc["strings"].get(g, ()))
        wide = IG.closure(start, graph) | start
        res[g] = {"rg": sorted(rg.get(g, ())), "wide": sorted(wide)}
    out[sha] = res
    print(short, sum(1 for v in res.values() if v), flush=True)
json.dump(out, open(S/"closures.json", "w"))
