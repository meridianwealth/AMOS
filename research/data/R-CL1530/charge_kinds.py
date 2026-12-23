# R-CL1530 step 1 (session A13, 2026-12-23): which charge the creation station applied on judged rows, by month.
# Read-only over the live data/loop_state/bg_failures.jsonl. Run with the live tree as cwd.
import json, collections
c = collections.Counter()
for l in open("data/loop_state/bg_failures.jsonl", encoding="utf-8", errors="replace"):
    try:
        r = json.loads(l)
    except ValueError:
        continue
    st = r.get("regime_weight_station") or {}
    ch = st.get("charge") if isinstance(st, dict) else None
    if ch is None:
        def find(o):
            if isinstance(o, dict):
                if isinstance(o.get("charge"), dict): return o["charge"]
                for v in o.values():
                    x = find(v)
                    if x: return x
        ch = find(r)
    kind = ch.get("kind") if isinstance(ch, dict) else "none-recorded"
    c[(r.get("run_on", "")[:7], kind)] += 1
for k in sorted(c): print(k[0], k[1], c[k])
