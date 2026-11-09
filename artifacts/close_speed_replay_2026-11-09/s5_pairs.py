"""Order-free break test: every pair of runs of one gate (same script digest) on two commits whose
import closure is byte-unchanged between them, close record plus nightly promotion logs."""
import json, subprocess, sys, collections, hashlib, io, tarfile, itertools
from pathlib import Path
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
S = Path(sys.argv[1]); sys.path.insert(0, str(REPO))
from adaptive_apex.governance import release_gates as RG, test_select as TS, import_graph as IG
def git(*a): return subprocess.run(["git", *a], cwd=REPO, capture_output=True).stdout
CL = json.load(open(S / "closures.json")); full = json.load(open(S / "commits.json"))
rows = [json.loads(l) for l in open(REPO / "data/governance/gate_verdicts.jsonl", encoding="utf-8")]
promo = json.load(open(S / "promo_rows.json"))
gates = sorted({r["gate"] for r in rows} | {r["gate"] for r in promo})
pshas = {git("rev-parse", r["commit"]).decode().strip() for r in promo}
for sha in sorted(pshas):
    if sha in CL and all(g in CL[sha] for g in gates): continue
    d = S / "trees" / sha
    if not d.exists():
        d.mkdir(parents=True)
        with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", sha, "adaptive_apex", "scripts", "tools"))) as t:
            t.extractall(d, filter="data")
    rg = RG.gate_index(d); sc = TS.scan(d); graph = {k: set(v) for k, v in sc["imports"].items()}
    res = dict(CL.get(sha, {}))
    for g in gates:
        if g in res: continue
        if not (d / g).is_file(): res[g] = None; continue
        st = set(sc["imports"].get(g, ())) | set(sc["strings"].get(g, ()))
        res[g] = {"rg": sorted(rg.get(g, ())), "wide": sorted(IG.closure(st, graph) | st)}
    CL[sha] = res; print("closures for", sha[:8], flush=True)
dig = {}
def digest(sha, g):
    if (sha, g) not in dig:
        b = git("show", f"{sha}:{g}"); dig[(sha, g)] = hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest() if b else None
    return dig[(sha, g)]
runs = collections.defaultdict(list)
for r in rows:
    runs[r["gate"]].append({"sha": full[r["commit"]], "src": "close-" + r["side"], "on": r["on"], "v": r["verdict"], "s": r["seconds"] or 0, "d": r["gate_digest"]})
for r in promo:
    sha = git("rev-parse", r["commit"]).decode().strip()
    runs[r["gate"]].append({"sha": sha, "src": "nightly", "on": r["on"], "v": r["verdict"], "s": r["seconds"], "d": digest(sha, r["gate"])})
_diff = {}
def changed(a, b):
    k = tuple(sorted((a, b)))
    if k not in _diff: _diff[k] = set(git("diff", "--name-only", a, b).decode().split())
    return _diff[k]
def same_closure(a, b, g, kind):
    if a == b: return True
    ca, cb = (CL.get(a) or {}).get(g), (CL.get(b) or {}).get(g)
    if not ca or not cb: return False
    return not ((set(ca[kind]) | set(cb[kind]) | {g}) & changed(a, b))
FAIL = {"RED", "TIMEOUT", "ERROR"}
out = {}
for kind in ("wide", "rg"):
    dis = []; agree = 0; npairs = 0
    for g, rs in runs.items():
        for x, y in itertools.combinations(rs, 2):
            if x["d"] != y["d"] or x["v"] not in FAIL | {"GREEN"} or y["v"] not in FAIL | {"GREEN"}: continue
            if not same_closure(x["sha"], y["sha"], g, kind): continue
            npairs += 1
            if (x["v"] == "GREEN") != (y["v"] == "GREEN"):
                dis.append((g, x["sha"][:8], x["src"], x["on"], x["v"], y["sha"][:8], y["src"], y["on"], y["v"]))
            else: agree += 1
    # collapse to (gate, commit pair)
    by = collections.defaultdict(list)
    for d in dis: by[d[0]].append(d)
    out[kind] = {"pairs_compared": npairs, "disagreeing_pairs": len(dis),
                 "same_commit": sum(1 for d in dis if d[1] == d[5]),
                 "cross_commit": sum(1 for d in dis if d[1] != d[5]),
                 "involving_TIMEOUT": sum(1 for d in dis if "TIMEOUT" in (d[4], d[8])),
                 "gates": {g: v for g, v in by.items()}}
    print(kind, {k: v for k, v in out[kind].items() if k != "gates"})
    for g, v in by.items(): print("   ", g, len(v), v[:3])
json.dump(out, open(S / "pairs_out.json", "w"), indent=1)
