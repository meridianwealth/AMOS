"""Read-only: what did the health checker actually say about the creation loop?"""
import collections
import json
import re

H = "data/health/"


def jl(p):
    out = []
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


led = jl(H + "harness_ledger.jsonl")
newest = max(r["run_on"] for r in led)
print("=== 1. creation components 17-32, newest night", newest)
for r in led:
    if r["run_on"] == newest and re.fullmatch(r"Q(1[7-9]|2\d|3[0-2])\.[CAGP]\d", r["question_id"]):
        print(f"{r['question_id']:8s} {r['outcome']:6s} {r['detail'][:150]}")

print("\n=== 2. ever-non-GREEN counts for creation monitors (all history)")
ever = collections.defaultdict(collections.Counter)
for r in led:
    if re.fullmatch(r"Q(1[7-9]|2\d|3[0-2])\.[CAGP]\d", r["question_id"]):
        ever[r["question_id"]][r["outcome"]] += 1
for q in sorted(ever):
    c = ever[q]
    if set(c) - {"GREEN"}:
        print(q, dict(c))

print("\n=== 3. spec_requirements grades for creation")
try:
    sr = json.load(open(H + "spec_requirements.json", encoding="utf-8"))
    rows = sr.get("requirements") or sr.get("rows") or sr
    if isinstance(rows, dict):
        rows = [dict(v, _id=k) if isinstance(v, dict) else {"_id": k, "grade": v} for k, v in rows.items()]
    by = collections.defaultdict(list)
    for r in rows:
        rid = str(r.get("req_id") or r.get("id") or r.get("_id") or r.get("name"))
        if rid.startswith("creation"):
            by[str(r.get("grade"))].append(rid.replace("creation.", ""))
    for g, ids in by.items():
        print(g, len(ids), ", ".join(sorted(ids)))
    if not by:
        print("keys:", list(sr)[:10] if isinstance(sr, dict) else type(sr))
except Exception as exc:  # noqa: BLE001
    print("spec_requirements read failed:", exc)

print("\n=== 4. findings mentioning creation-loop fault terms")
fs = jl(H + "findings.jsonl")
terms = ["regime_label", "regime label", "drawdown", "regime_lag", "toll", "MinTRL", "splice",
         "cost dial", "CostScheduleAbsent", "R-CL-27", "pilot", "not_ready", "starv", "STARV",
         "judge", "screen", "spec_ensemble", "regime_weight", "edge_map", "tier_budget", "pbo",
         "permutation", "walk_forward", "holdout", "stale", "in-progress", "atomic", "retry",
         "discriminat", "never rejected", "vacuous"]
hits = collections.defaultdict(list)
for f in fs:
    blob = json.dumps(f)
    for t in terms:
        if t in blob:
            hits[t].append((f.get("finding_id"), str(f.get("symptom"))[:110]))
for t in terms:
    if hits[t]:
        uniq = {}
        for fid, s in hits[t]:
            uniq.setdefault(fid, s)
        print(f"[{t}] {len(uniq)} finding id(s)")
        for fid, s in list(uniq.items())[:3]:
            print("    ", fid, "|", s)

print("\n=== 5. watcher + funnel + gap receipts (all history, distinct)")
seen = collections.Counter()
detail = {}
for r in led:
    q = r["question_id"]
    if q.startswith("WATCH.") or q in ("ARCH.gaps", "ARCH.orphans", "Q26.P1") or q.startswith("H35a"):
        key = (q, r["outcome"])
        seen[key] += 1
        detail[key] = (r["run_on"], r["detail"][:330])
for k in sorted(seen):
    print(k, "x", seen[k], "| last", detail[k][0], "|", detail[k][1])

print("\n=== 6. replay: regime-stage wording, newest traces")
tr = jl(H + "opportunity_traces.jsonl")
last = max(t["run_on"] for t in tr)
c = collections.Counter()
ex = {}
for t in tr:
    if t["run_on"] == last:
        c[t.get("first_lost")] += 1
        for st in t.get("states", []):
            if isinstance(st, dict) and st.get("stage") == t.get("first_lost"):
                ex[t.get("first_lost")] = json.dumps(st)[:260]
print(last, dict(c))
for k, v in ex.items():
    print("  ", k, "->", v)
