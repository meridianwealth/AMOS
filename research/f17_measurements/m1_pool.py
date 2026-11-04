"""M1: what the KC4 pool and the judged rows hold, for CL-07's scope question.
Reads a snapshot copy only (C:/t/f17/m)."""
import collections
import json
import re
import statistics as st

M = "C:/t/f17/m/"
pool = [json.loads(l) for l in open(M + "kc4_pool.jsonl", encoding="utf-8")]
print("pool rows", len(pool))
print("events", collections.Counter(r.get("event") for r in pool))
reg = [r for r in pool if r.get("event", "").startswith("REGISTERED")]
print("registered by type", collections.Counter(r.get("trial_type") for r in reg))

# sweep variants resolved with a dev Sharpe
res = {r["trial_id"]: r for r in pool if r.get("event") == "RESOLVED"}
regd = {r["trial_id"]: r for r in reg}
pat = re.compile(r"dev Sharpe (-?[0-9.]+(?:e-?\d+)?) over (\d+) bars")
by_iv = collections.defaultdict(list)
n_sv = 0
for tid, r in regd.items():
    if r.get("trial_type") != "sweep variant":
        continue
    n_sv += 1
    rr = res.get(tid)
    if not rr:
        continue
    m = pat.search(rr.get("result_summary") or "")
    if not m:
        continue
    ibs = r.get("instrument_bar_size") or ""
    iv = ibs.split()[-1] if ibs else "?"
    by_iv[iv].append(float(m.group(1)))
print("sweep variants registered", n_sv)
for iv, v in sorted(by_iv.items()):
    print(f"  dev Sharpe per bar, iv {iv}: n={len(v)} mean={st.mean(v):.5f} "
          f"sd={st.pstdev(v):.5f}")

judged = []
for fn in ("bg_passes.jsonl", "bg_failures.jsonl"):
    for l in open(M + fn, encoding="utf-8"):
        try:
            judged.append(json.loads(l))
        except Exception:
            pass
print("judged rows", len(judged))
withn = [j for j in judged if j.get("effective_trials") is not None]
print("rows with effective_trials", len(withn))
print("eff_n distribution", collections.Counter(j["effective_trials"] for j in withn).most_common(12))
finals = [j for j in withn if j.get("final_pass")]
print("final passes with eff_n", len(finals), collections.Counter(j["effective_trials"] for j in finals))
print("pass row keys sample", sorted(finals[-1].keys()) if finals else None)
print("final passes by route/interval/eff_n:")
for j in finals:
    print("  ", j.get("route"), j.get("interval"), j.get("family"), j.get("instrument"), j["effective_trials"], round(j.get("g2_creation_score") or -1, 4), j.get("run_on"))
