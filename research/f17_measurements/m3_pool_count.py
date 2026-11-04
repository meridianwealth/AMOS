"""M3 (F17 / CL-07): what would a programme-wide clustered count and SR variance
read, per bar interval, from the KC4 pool as it stands? Snapshot only."""
import collections
import json
import math
import re
import statistics as st
import sys

sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research.deflated_sharpe import expected_max_sharpe  # noqa: E402

POOL = "C:/t/f17/m/kc4_pool.jsonl"
BARS_YEAR = {"1d": 252, "8h": 252 * 3, "4h": 252 * 6, "1h": 252 * 24, "15m": 252 * 96}
pat = re.compile(r"dev Sharpe (-?[0-9.]+(?:e-?\d+)?) over (\d+) bars")
reg, res = {}, {}
epis = collections.Counter()
for line in open(POOL, encoding="utf-8"):
    r = json.loads(line)
    ev = r.get("event", "")
    if ev.startswith("REGISTERED"):
        reg[r["trial_id"]] = r
    elif ev == "RESOLVED":
        res[r["trial_id"]] = r
print("types", collections.Counter(r.get("trial_type") for r in reg.values()))
ep = [r for r in reg.values() if r.get("trial_type") == "episode"]
print("episode sample", {k: ep[-1].get(k) for k in ("trial_id", "family", "instrument_bar_size", "strategy_id", "date")})
print("episode with family+ibs", sum(1 for r in ep if r.get("family") and r.get("instrument_bar_size")))
cells = collections.defaultdict(lambda: collections.defaultdict(list))
for tid, r in reg.items():
    if r.get("trial_type") != "sweep variant":
        continue
    ibs = (r.get("instrument_bar_size") or "").split()
    if len(ibs) != 2:
        continue
    rr = res.get(tid)
    if not rr:
        continue
    m = pat.search(rr.get("result_summary") or "")
    if not m:
        continue
    cells[(ibs[1], r.get("family"), ibs[0])][r.get("date")].append(
        (float(m.group(1)), rr.get("cluster_id") or r.get("cluster_id")))
print("sweep cells", len(cells))
for iv in sorted({c[0] for c in cells}):
    these = {c: b for c, b in cells.items() if c[0] == iv}
    ks, reps, no_id, raw = [], [], 0, []
    judged = sum(len(b) for b in these.values())
    for c, batches in these.items():
        newest = batches[max(batches)]
        ids = [x[1] for x in newest if x[1]]
        raw += [x[0] for x in newest]
        if ids:
            groups = collections.defaultdict(list)
            for sh, cid in newest:
                groups[cid or "?"].append(sh)
            ks.append(len(groups))
            reps += [st.mean(v) for v in groups.values()]
        else:
            no_id += 1
    k_m = st.mean(ks) if ks else 2.0
    n_sum = sum(ks) + round(no_id * k_m)
    v_rep = st.pvariance(reps) if len(reps) > 1 else None
    v_raw = st.pvariance(raw) if len(raw) > 1 else None
    print(f"\n[{iv}] cells {len(these)}, batches {judged}, cells with ids {len(ks)}, without {no_id}; "
          f"mean K {k_m:.2f}; summed K {n_sum}; reps {len(reps)}")
    print(f"   V rep {v_rep}, V raw {v_raw} (sd raw {math.sqrt(v_raw):.5f})")
    v = v_rep if v_rep is not None else v_raw
    ann = math.sqrt(BARS_YEAR.get(iv, 252))
    for n in (2, 5, 30, 100, 500, 1000, n_sum, n_sum * 2):
        if n < 2:
            continue
        e = expected_max_sharpe(trials=int(n), trial_sr_variance=v)
        print(f"   N={n:>7}: E[max SR] {e:.5f} per bar, {e * ann:.3f} annualised")
