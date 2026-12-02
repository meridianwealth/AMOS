"""CL-774 step 1: read research/R-CL774-gate/plant_timing_<seed>.jsonl against the sealed truth.

Per (symbol, family): did the leak change the candidate; did it lift g2; and does the
timing p (development window as wired, and holdout window) separate leaked from honest,
as a population shift (sd units, R-F01's statistic) AND per cell (AUC: the chance a
leaked cell's reading is more extreme than an honest cell's; 0.5 = cannot tell).
Read-only, deterministic. Usage: py -3.14 research/analyse_cl774_plant_timing.py SEED PLANTS_DIR
"""
import json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
seed, plants = sys.argv[1], Path(sys.argv[2])
rows = [json.loads(l) for l in open(f"research/R-CL774-gate/plant_timing_{seed}.jsonl", encoding="utf-8")]
stored = {(r["symbol"], r["family"], r["trap"]): r for r in map(json.loads, open(plants / f"verdicts_{seed}.jsonl", encoding="utf-8"))}
truth = json.loads((plants / f"truth_{seed}.json").read_text(encoding="utf-8"))
def cls(sym):
    code = sym.split("-")[1].split(".")[0]
    t = truth.get(code) or truth.get(sym) or {}
    return t.get("class") if isinstance(t, dict) else t
g2_match = sum(abs((r.get("g2") or 0) - (stored[(r["symbol"], r["family"], r["trap"])].get("g2") or 0)) < 1e-12 for r in rows)
final_match = sum(r.get("final") == stored[(r["symbol"], r["family"], r["trap"])].get("final") for r in rows)
pairs = {}
for r in rows:
    pairs.setdefault((r["symbol"], r["family"]), {})[r["trap"]] = r
def p(r, k):
    b = r.get(k) or {}
    return b.get("p_value") if b.get("state") == "MEASURED" else None
def auc(pos, neg):  # P(leak reading > honest reading), ties half
    if not pos or not neg: return None
    s = sum((a > b) + 0.5 * (a == b) for a in pos for b in neg)
    return round(s / (len(pos) * len(neg)), 4)
def shift(h, l):
    sd = st.pstdev(h + l) or 1e-12
    return round((st.mean(l) - st.mean(h)) / sd, 3)
out = {"seed": seed, "rows": len(rows), "g2_reproduces_stored": g2_match, "final_reproduces_stored": final_match,
       "pairs": len(pairs)}
for subset in ("all", "candidate_differs"):
    P = [v for v in pairs.values() if "none" in v and "leak" in v and
         (subset == "all" or v["none"]["candidate"] != v["leak"]["candidate"])]
    res = {"pairs": len(P),
           "g2_lifted": sum((v["leak"].get("g2") or 0) > (v["none"].get("g2") or 0) for v in P),
           "final_pass_honest": sum(bool(v["none"].get("final")) for v in P),
           "final_pass_leak": sum(bool(v["leak"].get("final")) for v in P)}
    for k in ("timing_dev", "timing_holdout"):
        h = [p(v["none"], k) for v in P]; l = [p(v["leak"], k) for v in P]
        ok = [(a, b) for a, b in zip(h, l) if a is not None and b is not None]
        H = [a for a, _ in ok]; L = [b for _, b in ok]
        res[k] = {"measured_pairs": len(ok), "mean_p_honest": round(st.mean(H), 4) if H else None,
                  "mean_p_leak": round(st.mean(L), 4) if L else None,
                  "shift_in_sd": shift(H, L) if len(ok) > 1 else None,
                  "auc_leak_p_lower": auc([-x for x in L], [-x for x in H]),
                  "leak_lower_p_pairs": sum(b < a for a, b in ok),
                  "beats_chance_honest": sum(a < 0.05 for a in H), "beats_chance_leak": sum(b < 0.05 for b in L)}
    out[subset] = res
by = {}
for (sym, fam), v in pairs.items():
    c = cls(sym); d = by.setdefault(str(c), {"pairs": 0, "cand_differs": 0, "dev_p_leak_lower": 0, "hold_p_leak_lower": 0})
    d["pairs"] += 1; d["cand_differs"] += v["none"]["candidate"] != v["leak"]["candidate"]
    for k, n in (("timing_dev", "dev_p_leak_lower"), ("timing_holdout", "hold_p_leak_lower")):
        a, b = p(v["none"], k), p(v["leak"], k)
        if a is not None and b is not None and b < a: d[n] += 1
out["by_truth_class"] = by
from adaptive_apex.governance.gate_report import write_record
write_record(json.dumps(out, indent=1, sort_keys=True) + "\n", f"research/R-CL774-gate/plant_timing_{seed}_summary.json")
print(json.dumps(out, indent=1, sort_keys=True))
