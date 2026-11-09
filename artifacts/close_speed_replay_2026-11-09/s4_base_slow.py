"""P4 (base side) and P5 (slow-gate tier) over the record, plus same-commit verdict instability
from the close record and the nightly promotion logs."""
import json, subprocess, sys, collections
from pathlib import Path
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
S = Path(sys.argv[1])
rows = [json.loads(l) for l in open(REPO / "data/governance/gate_verdicts.jsonl", encoding="utf-8")]
full = json.load(open(S / "commits.json"))
for i, r in enumerate(rows):
    r["i"] = i; r["sha"] = full[r["commit"]]; r["s"] = r["seconds"] or 0.0
FAIL = {"RED", "TIMEOUT", "ERROR"}
def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True)
def is_anc(a, b):
    return git("merge-base", "--is-ancestor", a, b).returncode == 0
tot = sum(r["s"] for r in rows)
# --- pair each base block to a head commit: the nearest preceding head block whose commit descends from it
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
        if hk[1] == "head" and is_anc(k[0], hk[0]):
            for r in rs: pair[r["i"]] = hk[0]
            break
# head verdict per (head sha, gate): newest
headv = {}
for r in rows:
    if r["side"] == "head": headv[(r["sha"], r["gate"])] = r["verdict"]
base = [r for r in rows if r["side"] == "base"]
P4a = [r for r in base if headv.get((pair.get(r["i"]), r["gate"])) == "GREEN"]
unpaired = [r for r in base if r["i"] not in pair]
out = {"base_rows": len(base), "base_h": round(sum(r["s"] for r in base) / 3600, 2),
       "unpaired_base_rows": len(unpaired),
       "P4a_base_runs_of_gates_GREEN_at_head": len(P4a), "P4a_h": round(sum(r["s"] for r in P4a) / 3600, 2),
       "P4a_note": "already in force since F140 (BASE_RUNS='failing'); these rows were run by closes on older code"}
# P4b: reuse a prior non-GREEN at the SAME base commit + digest (do not rerun a base already known failing)
seen = collections.defaultdict(list); P4b = []; P4b_break = []
for r in rows:
    if r["side"] != "base": continue
    k = (r["gate"], r["sha"], r["gate_digest"], r["date"], r["python"])
    prev = seen[k]
    if prev and prev[-1]["verdict"] in FAIL:
        P4b.append(r)
        if r["verdict"] not in FAIL:
            P4b_break.append((r["gate"], r["commit"][:8], prev[-1]["verdict"], r["verdict"], r["on"]))
    seen[k].append(r)
out["P4b_reused_failing_base"] = len(P4b); out["P4b_h"] = round(sum(r["s"] for r in P4b) / 3600, 2)
out["P4b_breaks_(failing_reused_where_real_base_read_GREEN/other)"] = P4b_break
# P4c: base reuse across base commits, prior failing with same digest (any base commit) -- naive
# P5: slow gates
per = collections.defaultdict(list)
for r in rows:
    if r["verdict"] in ("GREEN", "RED", "TIMEOUT"): per[r["gate"]].append(r)
slow = {g: rs for g, rs in per.items() if sum(x["s"] for x in rs) / len(rs) > 1800}
out["P5_slow_gates"] = {g: {"runs": len(rs), "mean_min": round(sum(x["s"] for x in rs) / len(rs) / 60, 1),
                            "h": round(sum(x["s"] for x in rs) / 3600, 2),
                            "verdicts": dict(collections.Counter(x["verdict"] for x in rs))} for g, rs in sorted(slow.items())}
sl = [r for r in rows if r["gate"] in slow]
out["P5_h"] = round(sum(r["s"] for r in sl) / 3600, 2); out["P5_pct"] = round(100 * sum(r["s"] for r in sl) / tot, 1)
out["P5_non_green_in_closes"] = [(r["gate"], r["commit"][:8], r["side"], r["on"], r["verdict"], round(r["s"])) for r in sl if r["verdict"] in FAIL]
# timeouts in general
to = [r for r in rows if r["verdict"] == "TIMEOUT"]
out["timeouts"] = {"runs": len(to), "h": round(sum(r["s"] for r in to) / 3600, 2),
                   "by_gate": dict(collections.Counter(r["gate"] for r in to))}
# --- same-commit instability: close record + nightly promotion
promo = json.load(open(S / "promo_rows.json"))
allv = collections.defaultdict(list)
for r in rows: allv[(r["gate"], r["sha"][:12])].append(("close-" + r["side"], r["on"], r["verdict"], r["s"]))
for r in promo: allv[(r["gate"], r["commit"][:12])].append(("nightly", r["on"], r["verdict"], r["seconds"]))
flip = {k: v for k, v in allv.items() if {x[2] for x in v} & {"GREEN"} and {x[2] for x in v} & FAIL}
out["same_commit_flips"] = {f"{g} @ {c[:8]}": v for (g, c), v in sorted(flip.items())}
out["same_commit_keys_with_2plus_runs"] = sum(1 for v in allv.values() if len(v) >= 2)
json.dump(out, open(S / "base_slow_out.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ("same_commit_flips",)}, indent=1)[:6000])
print("same-commit flips:", len(flip))
for k, v in out["same_commit_flips"].items(): print(" ", k, v)
