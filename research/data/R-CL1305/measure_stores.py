"""R-CL1305 section 4: the door's FAILED verdicts under a stronger pool member, and Storey pi0 per judged week.
Read-only. Run: py -3.14 research/data/R-CL1305/measure_stores.py <live tree data/loop_state dir>"""
import collections, datetime as dt, json, os, sys
D = sys.argv[1]
def rows(n):
    out = []
    with open(os.path.join(D, n), encoding="utf-8") as fh:
        for l in fh:
            l = l.strip()
            if l:
                try: out.append(json.loads(l))
                except ValueError: pass
    return out
allr = rows("bg_failures.jsonl") + rows("bg_passes.jsonl")
st = collections.Counter(); mask = nf = 0; ratios = []
for r in allr:
    v = r.get("kc4_cross_rule")
    if not isinstance(v, dict): continue
    st[(v.get("state"), v.get("policy"))] += 1
    if v.get("state") == "FAILED":
        nf += 1
        ct, g = v.get("candidate_statistic"), v.get("global_statistic")
        if ct is not None and g is not None and g > ct + 1e-12: mask += 1
        if v.get("p_candidate") is not None and v.get("level"): ratios.append(v["p_candidate"] / v["level"])
print("cross-rule records", dict(st), "FAILED", nf, "stronger model in pool", mask,
      "p/level<=2", sum(x <= 2 for x in ratios), "<=4", sum(x <= 4 for x in ratios))
byw = collections.defaultdict(list)
for r in allr:
    if "door_p" in r:
        d = r.get("judged_on") or r.get("run_on")
        y, w, _ = dt.date.fromisoformat(str(d)[:10]).isocalendar()
        byw[f"{y}-W{w:02d}"].append(r.get("door_p"))
for w in sorted(byw):
    ps = [1.0 if p is None else float(p) for p in byw[w]]; m = len(ps)
    pi0 = min(1.0, sum(p > 0.5 for p in ps) / (0.5 * m))
    print(w, "m", m, "pi0", round(pi0, 3), "est non-null", round(m * (1 - pi0), 1))
