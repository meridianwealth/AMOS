"""Step 1 break-test of O1-O4 on the stores (read only; scratch reads for 2026-11-18)."""
import json, statistics, sys, collections
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A8")
from adaptive_apex.prospecting import cost_coverage as cc

MAJ = {"BTC-USD", "ETH-USD", "SOL-USD"}
def load(p):
    out = []
    for ln in open(p, "rb"):
        ln = ln.strip(b"\0").strip()
        if not ln:
            continue
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out

live = load(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\health\per_instrument_cost.jsonl")
r1 = {r["instrument"]: r for r in load(r"research/data/R-CL845-P1/read1.jsonl")}
r2 = {r["instrument"]: r for r in load(r"research/data/R-CL845-P1/read2.jsonl")}
old = collections.defaultdict(list)
for r in live:
    if r.get("instrument") not in MAJ and r.get("all_in_round_trip_bps") is not None:
        old[r["instrument"]].append(r)

def rt(r): return float(r["all_in_round_trip_bps"])
def tk(r): return (r.get("fee_tier") or {}).get("taker_bps")
def q(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]

minors = sorted(i for i in r1 if i not in MAJ and i in r2)
print("minors read twice today:", len(minors), "| with an October read:", sum(1 for i in minors if old.get(i)))

# (a) churn: two reads minutes apart
ch = [abs(rt(r2[i]) - rt(r1[i])) for i in minors]
sp = [abs(r2[i]["quoted_spread_bps_median"] - r1[i]["quoted_spread_bps_median"]) for i in minors]
print(f"(a) O1 churn |RT read2-read1| bps: median {statistics.median(ch):.2f} p90 {q(ch,.9):.2f} max {max(ch):.2f}; >5bps {sum(c>5 for c in ch)}, >10bps {sum(c>10 for c in ch)} of {len(ch)}")
print(f"    spread-only churn: median {statistics.median(sp):.2f} p90 {q(sp,.9):.2f} max {max(sp):.2f}")

# (b) drift Oct -> today, and fee tier changes
dr, fee_mv, n_old = [], 0, 0
for i in minors:
    if not old.get(i):
        continue
    n_old += 1
    o = max(old[i], key=lambda r: r["run_on"])
    dr.append(rt(r1[i]) - rt(o))
    if tk(o) != tk(r1[i]):
        fee_mv += 1
print(f"(b) drift RT today - newest October (n={n_old}): median {statistics.median(dr):+.2f} p10 {q(dr,.1):+.2f} p90 {q(dr,.9):+.2f}; |drift|>10bps {sum(abs(d)>10 for d in dr)}; fee tier moved for {fee_mv}")
tiers_now = collections.Counter(tk(r1[i]) for i in minors)
print("    taker tiers today:", dict(tiers_now))

# (c) O2 coverage: would the majors' second-read rule charge today's read (read1 vs October, a later day)?
from datetime import date
ok = why_c = 0
reasons = collections.Counter()
for i in minors:
    if not old.get(i):
        continue
    rows = [dict(r, venue="kraken") for r in old[i]] + [dict(r1[i], venue="kraken")]
    m, why = cc.second_read(rows, i, "kraken", as_of=date(2026, 11, 18))
    if m is not None:
        ok += 1
    else:
        reasons[why.split(":")[0][:70] if why else "?"] += 1
print(f"(c) O2 would charge today's read for {ok} of {n_old}; refusals by reason: {reasons.most_common(4)}")
# and O2 on today's two same-day reads cannot confirm by construction (one day)

# O3 / O4 lag on the available history (Oct reads + read1): median / max against read1
lag3, lag4 = [], []
for i in minors:
    hist = [rt(r) for r in old.get(i, [])] + [rt(r1[i])]
    if len(hist) < 2:
        continue
    lag3.append(statistics.median(hist) - rt(r1[i]))
    lag4.append(max(hist) - rt(r1[i]))
print(f"O3 median-of-available minus newest: median {statistics.median(lag3):+.2f} p90|.| {q([abs(x) for x in lag3],.9):.2f}")
print(f"O4 max-of-available minus newest:    median {statistics.median(lag4):+.2f} p90 {q(lag4,.9):.2f}")
# (d) component split today
fee = [2 * tk(r1[i]) for i in minors if tk(r1[i]) is not None]
print(f"(d) fee share of RT today: median {statistics.median([2*tk(r1[i])/rt(r1[i]) for i in minors if tk(r1[i])]):.3f}; RT median {statistics.median([rt(r1[i]) for i in minors]):.1f}")
