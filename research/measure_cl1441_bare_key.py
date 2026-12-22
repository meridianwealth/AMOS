"""CL-1441 measurement: which instruments, on each consumer of
screening_stage.resolve, are decided through the bare-key fallback.
Read-only over the live root given as argv[1]; prints JSON."""
import glob, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.research import screening_stage as ss
from adaptive_apex.runtime import durable_replace as dr

root = sys.argv[1]
reg = ss.read_register(os.path.join(root, ss.REGISTER))
bare = sorted(k for k in reg if "." not in k)

def via_bare(sym):
    s = str(sym).strip().upper()
    if "." not in s or s in reg and str(reg[s].get("verdict", "")).upper() in (ss.PASS, ss.FAIL, ss.NEEDS_LOOKTHROUGH):
        return None
    b = s.split(".")[0]
    r = reg.get(b)
    if r and str(r.get("verdict", "")).upper() in (ss.PASS, ss.FAIL, ss.NEEDS_LOOKTHROUGH):
        return b, str(r["verdict"]).upper()
    return None

def rows(path):
    out = []
    for line in dr.read_shared_text(path).splitlines():
        line = line.strip()
        if line:
            try: out.append(json.loads(line))
            except ValueError: pass
    return out

out = {"root": root, "register_keys": len(reg), "bare_keys": bare, "consumers": {}}
# forward stages: T1 registry members
c = collections.Counter(); ids = collections.defaultdict(set)
for r in rows(os.path.join(root, "data", "tester", "registry.jsonl")):
    ms = [str(m) for m in (r.get("instruments") or []) if m] or ([str(r["instrument"])] if r.get("instrument") else [])
    for m in ms:
        v = via_bare(m)
        if v:
            c[(m.upper(), v[0], v[1])] += 1; ids[m.upper()].add(str(r.get("strategy_id")))
out["consumers"]["t1_registry"] = [{"instrument": k[0], "bare_key": k[1], "verdict": k[2], "rows": n,
                                     "strategies": len(ids[k[0]])} for k, n in sorted(c.items())]
# creation: the newest universe
f = sorted(glob.glob(os.path.join(root, "data", "prospecting", "universe_u-*.json")))[-1]
u = json.loads(dr.read_shared_text(f)); nodes = u.get("nodes", u) if isinstance(u, dict) else u
syms = [(n.get("symbol") or n.get("instrument") or n.get("id")) if isinstance(n, dict) else n
        for n in (nodes.values() if isinstance(nodes, dict) else nodes)]
out["consumers"]["universe"] = {"file": os.path.basename(f), "n": len(syms),
                                "via_bare": sorted({str(s).upper() for s in syms if s and via_bare(s)})}
print(json.dumps(out, indent=1))
