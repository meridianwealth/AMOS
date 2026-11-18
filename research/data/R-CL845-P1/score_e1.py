"""Score E1 by the bar registered at 226a6213 (R-CL845-P1 step 4). Read only.

    py -3.14 research/data/R-CL845-P1/score_e1.py DIR     (DIR holds A1..A4.jsonl, B1..B4.jsonl)
"""
import json, os, statistics, sys

MAJ = {"BTC-USD", "ETH-USD", "SOL-USD"}
d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "e1")
R = {}
for k in ("A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4"):
    R[k] = {r["instrument"]: float(r["all_in_round_trip_bps"])
            for r in (json.loads(x) for x in open(os.path.join(d, k + ".jsonl"), encoding="utf-8") if x.strip())
            if r.get("instrument") not in MAJ and r.get("all_in_round_trip_bps") is not None}
common = sorted(set.intersection(*(set(v) for v in R.values())))
n = len(common)
q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))]
ch = lambda x, y: [abs(R[y][i] - R[x][i]) for i in common]
sets = [(ch("A1", "A2"), ch("B1", "B2")), (ch("A3", "A4"), ch("B3", "B4"))]
print(f"minors read in all 8 runs: {n}")
for j, (a, b) in enumerate(sets, 1):
    print(f"pair-set {j}: A median {statistics.median(a):.2f} p90 {q(a,.9):.2f} >10 {sum(x>10 for x in a)} | "
          f"B median {statistics.median(b):.2f} p90 {q(b,.9):.2f} >10 {sum(x>10 for x in b)} | p90 B/A {q(b,.9)/q(a,.9):.3f}")
if n < 80:
    v = "INCONCLUSIVE (fewer than 80 minors read in all 8 runs)"
elif any(q(b, .9) > 0.8 * q(a, .9) for a, b in sets):
    v = "FAIL"
elif all(q(b, .9) <= 0.5 * q(a, .9) and statistics.median(b) <= statistics.median(a) for a, b in sets):
    v = "PASS"
else:
    v = "INCONCLUSIVE"
print("E1 VERDICT (registered bar, 226a6213):", v)
