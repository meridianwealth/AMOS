"""CL-1433 step 1, C-O9 leg: what the fabric ledger holds for P-R23's latency.
    py -3.14 research/R-CL1433-gate/measure_latency.py LIVE_REPO
Reads data/prospecting/fabric_ledger.jsonl (read only). Prints: hand_off LOOK
count; per hand-off, the patch's first look at each stage and the hand-off
time, so latency = hand_off occurred_at - first L1 (or sentinel) look."""
import json, sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
R = Path(sys.argv[1])
first = defaultdict(dict); hand = []; ev = Counter(); stages = Counter()
with open(R / "data/prospecting/fabric_ledger.jsonl", encoding="utf-8") as f:
    for line in f:
        try: e = json.loads(line)
        except ValueError: continue
        ev[e.get("event")] += 1
        if e.get("event") != "LOOK": continue
        st, p, t = e.get("stage"), e.get("patch_id"), e.get("occurred_at") or ""
        stages[st] += 1
        if st == "hand_off":
            hand.append(e); continue
        if p and (st not in first[p] or t < first[p][st]): first[p][st] = t
print("events", dict(ev)); print("LOOK stages", dict(stages)); print("hand_off rows", len(hand))
lat = []
for e in hand:
    p, t = e.get("patch_id"), (e.get("occurred_at") or "")[:10]
    f0 = first.get(p, {}); s0 = (f0.get("L1") or f0.get("sentinel") or "")[:10]
    if s0 and t:
        lat.append(((date.fromisoformat(t) - date.fromisoformat(s0)).days, p, e.get("strategy_id"), s0, t))
lat.sort()
print("latency days (first L1/sentinel look -> hand_off): n", len(lat))
if lat:
    ds = [x[0] for x in lat]; print("min", ds[0], "median", ds[len(ds)//2], "max", ds[-1])
    for x in lat[:3] + lat[-3:]: print(" ", x)
    print("sample hand_off row:", json.dumps(hand[-1])[:600])
