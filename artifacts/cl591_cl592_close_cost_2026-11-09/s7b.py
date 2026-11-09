"""Combined counterfactual replay, savings measured against TODAY's rule (P0 + F140 base rule), so the
rows the record holds only because a close ran on older code or concurrently are not counted as savings."""
import json, subprocess, sys, collections, hashlib, datetime as dt
from pathlib import Path
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
S = Path(sys.argv[1])
def git(*a): return subprocess.run(["git", *a], cwd=REPO, capture_output=True).stdout
rows = [json.loads(l) for l in open(REPO / "data/governance/gate_verdicts.jsonl", encoding="utf-8")]
full0 = json.load(open(S / "commits.json")); rows = [r for r in rows if r["commit"] in full0]
full = json.load(open(S / "commits.json"))
CL = json.load(open(S / "closures.json"))
flags = json.load(open(S / "gate_flags.json")); CLOCK, LIVE = set(flags["clock"]), set(flags["live"])
FAIL = {"RED", "TIMEOUT", "ERROR"}; MAX_AGE = {"head": 2, "base": 14}
for i, r in enumerate(rows):
    r.update(i=i, sha=full[r["commit"]], s=r["seconds"] or 0.0, src="close")
dated = {r["gate"] for r in rows if r["date"]}
promo = json.load(open(S / "promo_rows.json"))
_sha = {}; _dig = {}
def rev(c):
    if c not in _sha: _sha[c] = git("rev-parse", c).decode().strip()
    return _sha[c]
def digest(sha, g):
    if (sha, g) not in _dig:
        b = git("show", f"{sha}:{g}"); _dig[(sha, g)] = hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest() if b else None
    return _dig[(sha, g)]
P = []
for r in promo:
    sha = rev(r["commit"])
    P.append(dict(gate=r["gate"], sha=sha, commit=sha[:8], gate_digest=digest(sha, r["gate"]), on=r["on"],
                  date=r["on"] if r["gate"] in dated else None, python="3.14.3", verdict=r["verdict"],
                  s=r["seconds"], side="head", src="nightly", i=None))
_decl = {}
def declared(sha):
    if sha not in _decl:
        try: _decl[sha] = {e["gate"] for e in json.loads(git("show", f"{sha}:scripts/gate_state_manifest.json"))["entries"]}
        except Exception: _decl[sha] = set()
    return _decl[sha]
_diff = {}
def changed(a, b):
    k = tuple(sorted((a, b)))
    if k not in _diff: _diff[k] = set(git("diff", "--name-only", a, b).decode().split())
    return _diff[k]
def same_closure(a, b, g, kind):
    if a == b: return True
    if kind == "any": return True
    if kind is None: return False
    ca, cb = (CL.get(a) or {}).get(g), (CL.get(b) or {}).get(g)
    if not ca or not cb: return False
    return not ((set(ca[kind]) | set(cb[kind]) | {g}) & changed(a, b))
def age(a, b): return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days

def replay(kind=None, excl_declared=True, clock_dated=False, excl_live=False, nightly=False,
           age_rule=True, p4b=False, p4b_kind=None):
    rec = collections.defaultdict(list); dec = {}
    pend = sorted(P, key=lambda x: x["on"]) if nightly else []
    for r in rows:
        while pend and pend[0]["on"] <= r["on"]:
            q = pend.pop(0); rec[q["gate"]].append(q)
        g = r["gate"]; hit = None
        c = [p for p in rec[g] if p["gate_digest"] == r["gate_digest"] and p["date"] == r["date"] and p["python"] == r["python"]]
        c = [p for p in c if same_closure(p["sha"], r["sha"], g, kind)]
        if excl_declared and g in declared(r["sha"]): c = []
        if excl_live == "dated" and g in LIVE: c = [p for p in c if p["on"] == r["on"]]
        elif excl_live and g in LIVE: c = [p for p in c if p["sha"] == r["sha"] and p["on"] == r["on"]]
        if clock_dated and g in CLOCK: c = [p for p in c if p["on"] == r["on"]]
        if c:
            p = c[-1]
            if p["verdict"] == "GREEN" and (not age_rule or 0 <= age(p["on"], r["on"]) <= MAX_AGE[r["side"]]):
                hit = ("green", p)
            elif p4b and r["side"] == "base" and p["verdict"] in FAIL and p["side"] == "base" \
                    and same_closure(p["sha"], r["sha"], g, p4b_kind):
                hit = ("fail", p)
        if hit is None: dec[r["i"]] = None; rec[g].append(r)
        else: dec[r["i"]] = hit
    return dec

d0 = replay(kind=None)
A = {i for i, d in d0.items() if d}
blocks = []
for r in rows:
    k = (r["sha"], r["side"], r["on"])
    if blocks and blocks[-1][0] == k: blocks[-1][1].append(r)
    else: blocks.append((k, [r]))
pair = {}
for bi, (k, rs) in enumerate(blocks):
    if k[1] != "base": continue
    for bj in range(bi - 1, -1, -1):
        hk = blocks[bj][0]
        if hk[1] == "head" and subprocess.run(["git", "merge-base", "--is-ancestor", k[0], hk[0]], cwd=REPO).returncode == 0:
            for r in rs: pair[r["i"]] = hk[0]
            break
headv = {}
for r in rows:
    if r["side"] == "head": headv[(r["sha"], r["gate"])] = r["verdict"]
B = {r["i"] for r in rows if r["side"] == "base" and headv.get((pair.get(r["i"]), r["gate"])) == "GREEN"}
AB = A | B
tot = sum(r["s"] for r in rows); base_today = tot - sum(rows[i]["s"] for i in AB)

def classify(r, p):
    if r["verdict"] == "TIMEOUT": return "timeout/load"
    if p["sha"] != r["sha"] and not same_closure(p["sha"], r["sha"], r["gate"], "wide"): return "code changed"
    if r["gate"] in declared(r["sha"]): return "declared live state"
    if r["gate"] in CLOCK and p["on"] != r["on"]: return "clock-read gate, other date"
    if r["gate"] in LIVE: return "live store read"
    return "unexplained/flaky"

def report(name, dec):
    av = [r for r in rows if dec[r["i"]] and r["i"] not in AB]
    hidden = collections.Counter(); cases = []; excuse = []
    for r in rows:
        d = dec[r["i"]]
        if not d: continue
        how, p = d
        if how == "green" and r["verdict"] in FAIL:
            k = classify(r, p); hidden[k] += 1
            cases.append((k, r["gate"], f"reused {p['src']} {p['commit'][:8]} {p['on']}", f"real {r['side']} {r['commit'][:8]} {r['on']} {r['verdict']}"))
        if how == "fail" and r["verdict"] not in FAIL:
            excuse.append((r["gate"], p["commit"][:8], r["commit"][:8], r["verdict"]))
    out = {"saved_vs_today_h": round(sum(r["s"] for r in av) / 3600, 2),
           "saved_vs_today_pct": round(100 * sum(r["s"] for r in av) / base_today, 1),
           "runs_avoided_vs_today": len(av), "hidden_green_over_fail": dict(hidden),
           "base_fail_reuse_that_would_excuse": len(excuse), "cases": cases, "excuse_cases": excuse}
    print(f"{name:44s} saved {out['saved_vs_today_h']:6.2f} h ({out['saved_vs_today_pct']:4.1f}%) runs {len(av):4d} hidden {dict(hidden)} excuse {len(excuse)}", flush=True)
    return out

print("record total h", round(tot / 3600, 2), "| P0 duplicates h", round(sum(rows[i]['s'] for i in A) / 3600, 2),
      "| P4a (already in force) h", round(sum(rows[i]['s'] for i in B) / 3600, 2), "| overlap", len(A & B),
      "| today's-rule baseline h", round(base_today / 3600, 2), flush=True)
R = {}
V = {
 "LIVE DATED wide +clock +nightly +P4b": dict(kind="wide", clock_dated=True, nightly=True, p4b=True, excl_live="dated"),
 "REF wide +clock +nightly +P4b": dict(kind="wide", clock_dated=True, nightly=True, p4b=True),
 "P0+nightly feed": dict(kind=None, nightly=True),
 "P1 digest only": dict(kind="any", excl_declared=False),
 "P2 rg closure": dict(kind="rg"),
 "P2 rg +nightly": dict(kind="rg", nightly=True),
 "P2 wide closure": dict(kind="wide"),
 "P2 wide +clock dated": dict(kind="wide", clock_dated=True),
 "P2 wide +clock dated +nightly": dict(kind="wide", clock_dated=True, nightly=True),
 "P2 wide +clock +live excluded +nightly": dict(kind="wide", clock_dated=True, excl_live=True, nightly=True),
 "P2 wide no age +nightly": dict(kind="wide", nightly=True, age_rule=False),
 "P2 wide +clock +nightly +P4b same commit": dict(kind="wide", clock_dated=True, nightly=True, p4b=True, p4b_kind=None),
 "P2 wide +clock +nightly +P4b closure": dict(kind="wide", clock_dated=True, nightly=True, p4b=True, p4b_kind="wide"),
}
decs = {}
for n, kw in V.items():
    decs[n] = replay(**kw); R[n] = report(n, decs[n])
per = collections.defaultdict(list)
for r in rows:
    if r["verdict"] in ("GREEN", "RED", "TIMEOUT"): per[r["gate"]].append(r["s"])
SLOW = {g for g, v in per.items() if sum(v) / len(v) > 1800}
rec_name = "P2 wide +clock +nightly +P4b same commit"
p5 = [r for r in rows if r["gate"] in SLOW and r["i"] not in AB and not decs[rec_name][r["i"]]]
p5_alone = [r for r in rows if r["gate"] in SLOW and r["i"] not in AB]
R["P5"] = {"slow_gates": sorted(SLOW),
           "alone_saved_h": round(sum(r["s"] for r in p5_alone) / 3600, 2),
           "alone_pct": round(100 * sum(r["s"] for r in p5_alone) / base_today, 1),
           "on_top_saved_h": round(sum(r["s"] for r in p5) / 3600, 2),
           "on_top_pct": round(100 * sum(r["s"] for r in p5) / base_today, 1),
           "deferred_failures_on_top": [(r["gate"], r["commit"][:8], r["side"], r["on"], r["verdict"]) for r in p5 if r["verdict"] in FAIL]}
print("P5:", {k: v for k, v in R["P5"].items() if k != "deferred_failures_on_top"}, len(R["P5"]["deferred_failures_on_top"]), "deferred non-GREEN runs", flush=True)
grp = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
for r in rows:
    h = r["sha"] if r["side"] == "head" else pair.get(r["i"])
    k = (h[:8] if h else "?", r["on"])
    if r["i"] in AB: continue
    grp[k][0] += r["s"]
    if decs[rec_name][r["i"]]: grp[k][1] += r["s"]
    elif r["gate"] in SLOW: grp[k][2] += r["s"]
R["per_close_group"] = {f"{k[0]} {k[1]}": {"today_h": round(v[0] / 3600, 2), "saved_h": round(v[1] / 3600, 2),
                        "pct": round(100 * v[1] / v[0], 1) if v[0] else None, "p5_more_h": round(v[2] / 3600, 2)} for k, v in sorted(grp.items())}
for k, v in R["per_close_group"].items(): print("  ", k, v)
R["_baseline"] = {"total_h": round(tot / 3600, 2), "P0_dup_h": round(sum(rows[i]['s'] for i in A) / 3600, 2),
                  "P4a_h": round(sum(rows[i]['s'] for i in B) / 3600, 2), "today_h": round(base_today / 3600, 2)}
json.dump(R, open(S / "combo_out2.json", "w"), indent=1, default=str)
