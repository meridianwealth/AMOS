"""R-CL77-2 step 3 (F08 / CL-77, A9, 2026-12-22): how many sweep looks a DAY would run
R-CL77-1 O2c's continuation, from the live pool's calibrated Q4 looks.

A continued stream stops at h = 10 exceedances (Besag & Clifford; `screen_core`'s
continuation). A look whose 999-draw p is (b+1)/1000 has b exceedances already; it
continues only when b < 10, i.e. p <= 0.010. Those continue until their 10th
exceedance or the cap: an expected 10/p_true draws, capped. Read-only; no clock.
"""
import collections, json, sys
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A9")
from adaptive_apex.research import look_ledger as LL
POOL = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\trials\kc4_pool.jsonl"
reg, p = {}, {}
with open(POOL, encoding="utf-8") as fh:
    for line in fh:
        if '"SCREEN-' not in line:
            continue
        r = json.loads(line)
        tid = r.get("trial_id", "")
        if r.get("event") == "REGISTERED":
            reg[tid] = r.get("registered_at") or r.get("recorded_at") or r.get("date")
        if r.get("result_summary"):
            v = LL.p_from_summary(r["result_summary"])
            if v is not None:
                p[tid] = v
days = collections.Counter(); cont = collections.Counter(); bins = collections.Counter()
for tid, v in p.items():
    d = str(reg.get(tid, ""))[:10]
    days[d] += 1
    if v <= 0.0101:
        cont[d] += 1
    bins["<=0.001" if v <= 0.0011 else "<=0.010" if v <= 0.0101 else "<=0.05" if v <= 0.05 else ">0.05"] += 1
print("calibrated looks by p bin:", dict(bins))
n_days = len([d for d in days if d])
print(f"days with calibrated looks: {n_days}; looks {sum(days.values())}; continuing (p<=0.010) {sum(cont.values())}; per day {sum(cont.values())/max(n_days,1):.1f}")
m_hat = 1.5 * 14500  # R-CL77-1 O2c's cap rule: 1.5 x the forecast m; forecast = Q4's 13,324 looks in 83 days, carried to 91 days (derived from data)
cap = LL.draws_needed(int(m_hat))
print(f"cap at draws_needed(1.5 x 14,500) = {cap:,} draws; at R-CL77-1's 166 us/draw = {cap*166e-6/60:.1f} min per look run to cap")
print(f"upper bound, every continuing look to cap: {sum(cont.values())/max(n_days,1)*cap*166e-6/60:.0f} min/day")
fl = bins["<=0.001"]
print(f"floor looks only (the ones a real edge makes) to cap: {fl/max(n_days,1):.1f}/day, {fl/max(n_days,1)*cap*166e-6/60:.0f} min/day")
print("registration-key fields seen:", sorted({type(v).__name__ for v in reg.values()}))
