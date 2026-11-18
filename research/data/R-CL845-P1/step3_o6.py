"""Step 3: O6 (newest fee + median spread over the read history) broken on the stores.

Read2 is treated as the NEXT read after read1, so O6's churn is |O6(H+r1) - O6(H+r1+r2)|.
The history H is each minor's October reads on the live store. Compared with O1, whose churn
is |r2 - r1|. Each spread is the read's own round trip minus its own two-sided taker fee."""
import json, statistics, collections
MAJ = {"BTC-USD", "ETH-USD", "SOL-USD"}
def load(p):
    out = []
    for ln in open(p, "rb"):
        ln = ln.strip(b"\0").strip()
        try: out.append(json.loads(ln))
        except Exception: pass
    return out
live = load(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\health\per_instrument_cost.jsonl")
r1 = {r["instrument"]: r for r in load("research/data/R-CL845-P1/read1.jsonl")}
r2 = {r["instrument"]: r for r in load("research/data/R-CL845-P1/read2.jsonl")}
H = collections.defaultdict(list)
for r in live:
    if r.get("instrument") not in MAJ and r.get("all_in_round_trip_bps") is not None:
        H[r["instrument"]].append(r)
fee = lambda r: 2 * float((r.get("fee_tier") or {}).get("taker_bps") or 0)
spr = lambda r: float(r["all_in_round_trip_bps"]) - fee(r)
def q(xs, p): xs = sorted(xs); return xs[min(len(xs)-1, int(p*len(xs)))]
o1, o6, o6k = [], [], []
for i in r1:
    if i in MAJ or i not in r2 or not H.get(i): continue
    h = [spr(r) for r in sorted(H[i], key=lambda r: r["run_on"])]
    a = fee(r1[i]) + statistics.median(h + [spr(r1[i])])
    b = fee(r2[i]) + statistics.median(h + [spr(r1[i]), spr(r2[i])])
    o1.append(abs(float(r2[i]["all_in_round_trip_bps"]) - float(r1[i]["all_in_round_trip_bps"])))
    o6.append(abs(b - a))
    # once history is all recent (k=5 of today's level), approximate: median of the 2 fresh reads vs single read
    o6k.append(abs(statistics.median([spr(r1[i]), spr(r2[i])]) - spr(r1[i])))
n = len(o1)
for name, xs in (("O1 newest", o1), ("O6 fee newest + median spread (history H)", o6)):
    print(f"{name}: n={n} churn median {statistics.median(xs):.2f} p90 {q(xs,.9):.2f} max {max(xs):.2f}; >10bps {sum(x>10 for x in xs)}")
print("note: O6's history here mixes October with today; its staleness cannot be measured until the daily reads accumulate (small N)")
