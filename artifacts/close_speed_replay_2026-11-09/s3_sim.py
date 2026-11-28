"""Counterfactual replay of gate-reuse policies over data/governance/gate_verdicts.jsonl.
Read-only: reads the record, git (show/diff/merge-base), and the closures built by s1_trees.py."""
import json, subprocess, sys, collections, datetime as dt, hashlib
from pathlib import Path
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
S = Path(sys.argv[1])
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import release_gates as RG
rows = [json.loads(l) for l in open(REPO / "data/governance/gate_verdicts.jsonl", encoding="utf-8")]
full = json.load(open(S / "commits.json"))
CL = json.load(open(S / "closures.json"))
for i, r in enumerate(rows):
    r["i"] = i; r["sha"] = full[r["commit"]]; r["s"] = r["seconds"] or 0.0
FAIL = {"RED", "TIMEOUT", "ERROR"}
MAX_AGE = {"head": 2, "base": 14}
def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True).stdout.decode("utf-8", "replace")
# declared live state, per commit (manifest at that commit)
_decl = {}
def declared(sha):
    if sha not in _decl:
        t = git("show", f"{sha}:scripts/gate_state_manifest.json")
        try: _decl[sha] = {e["gate"] for e in json.loads(t)["entries"]}
        except Exception: _decl[sha] = set()
    return _decl[sha]
_diff = {}
def changed(a, b):
    if a == b: return set()
    k = tuple(sorted((a, b)))
    if k not in _diff:
        _diff[k] = set(git("diff", "--name-only", a, b).split())
    return _diff[k]
def clos(sha, gate, kind):
    c = (CL.get(sha) or {}).get(gate)
    return None if c is None else set(c[kind]) | {gate}
def unchanged(a, b, gate, kind):
    ca, cb = clos(a, gate, kind), clos(b, gate, kind)
    if ca is None or cb is None: return False
    return not ((ca | cb) & changed(a, b))
def age(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days

def replay(policy, kind="wide", sides=("head", "base"), age_rule=True):
    """Return per-row decisions: ('run',) or ('reuse', j). The policy's own record holds only
    rows it ran, so a reused RED never cancels the GREEN it hid."""
    rec = collections.defaultdict(list)  # gate -> rows run under the policy
    dec = {}
    for r in rows:
        g = r["gate"]; hit = None
        if r["side"] in sides:
            cands = [p for p in rec[g] if p["gate_digest"] == r["gate_digest"] and p["date"] == r["date"]
                     and p["python"] == r["python"]]
            if policy == "P0":
                cands = [p for p in cands if p["sha"] == r["sha"]]
                if g in declared(r["sha"]): cands = []
            elif policy == "P1":
                pass
            elif policy in ("P2", "P2_declared_too"):
                cands = [p for p in cands if p["sha"] == r["sha"] or unchanged(p["sha"], r["sha"], g, kind)]
                if policy == "P2" and g in declared(r["sha"]): cands = []
            if cands:
                p = cands[-1]
                ok = p["verdict"] == "GREEN"
                if age_rule:
                    a = age(p["on"], r["on"]); ok = ok and 0 <= a <= MAX_AGE[r["side"]]
                if ok: hit = p["i"]
        if hit is None:
            dec[r["i"]] = ("run",); rec[g].append(r)
        else:
            dec[r["i"]] = ("reuse", hit)
    return dec

def classify(r, p, kind):
    """Why a reused GREEN p differs from the real verdict of r."""
    if r["verdict"] == "TIMEOUT": return "timeout/load"
    if p["sha"] != r["sha"] and not unchanged(p["sha"], r["sha"], r["gate"], kind):
        return "code changed (closure)"
    if r["gate"] in declared(r["sha"]): return "declared live state"
    same = [q for q in rows if q["gate"] == r["gate"] and q["sha"] == r["sha"] and q["gate_digest"] == r["gate_digest"]]
    vs = {q["verdict"] for q in same}
    if "GREEN" in vs and vs & FAIL: return "flaky/state on the SAME commit"
    return "closure-blind (code or data outside the import closure)"

def summarise(name, dec, kind="wide"):
    saved = 0.0; reused = 0; hidden = []
    for r in rows:
        d = dec[r["i"]]
        if d[0] == "reuse":
            reused += 1; saved += r["s"]
            if r["verdict"] in FAIL:
                p = rows[d[1]]
                hidden.append((classify(r, p, kind), r, p))
    by = collections.Counter(h[0] for h in hidden)
    return {"policy": name, "reused_runs": reused, "saved_h": round(saved / 3600, 2),
            "saved_pct": round(100 * saved / sum(r["s"] for r in rows), 1),
            "hidden": len(hidden), "hidden_by_kind": dict(by),
            "cases": [(k, r["gate"], p["commit"][:8], p["on"], p["side"], r["commit"][:8], r["on"], r["side"], r["verdict"], r["s"]) for k, r, p in hidden]}

out = {"total_h": round(sum(r["s"] for r in rows) / 3600, 2), "rows": len(rows)}
# P0 control: would the rule in force have reused any row that was actually run?
d0 = replay("P0")
incons = [r for r in rows if d0[r["i"]][0] == "reuse"]
out["P0_control"] = {"rows_P0_would_reuse": len(incons), "their_h": round(sum(r["s"] for r in incons) / 3600, 2),
                     "by_verdict": dict(collections.Counter(r["verdict"] for r in incons)),
                     "by_block": {"|".join(k): v for k, v in collections.Counter((r["commit"][:8], r["side"], r["on"]) for r in incons).most_common(12)}}
res = {}
for name, pol, kind in (("P0", "P0", "wide"), ("P1", "P1", "wide"), ("P2_wide", "P2", "wide"),
                        ("P2_rg", "P2", "rg"), ("P2_wide_declared_too", "P2_declared_too", "wide")):
    res[name] = summarise(name, replay(pol, kind), kind)
# no age bound variants
res["P1_noage"] = summarise("P1_noage", replay("P1", "wide", age_rule=False))
res["P2_wide_noage"] = summarise("P2_wide_noage", replay("P2", "wide", age_rule=False))
out["policies"] = res
json.dump(out, open(S / "sim_out.json", "w"), indent=1, default=str)
for k, v in res.items():
    print(k, {x: v[x] for x in ("reused_runs", "saved_h", "saved_pct", "hidden", "hidden_by_kind")})
print(json.dumps(out["P0_control"], indent=1))
