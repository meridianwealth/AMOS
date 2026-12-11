"""CL-1402 own-store measurement: the long/short leg split of PRESENT screens
in data/trials/kc4_pool.jsonl. Read-only. Usage: py -3.14 measure_legs.py POOL"""
import json, re, sys, collections
COIN = re.compile(r"^edge present: on (-?[\d.]+) vs off (-?[\d.]+) bps/day")
CAL = re.compile(r"edge present at level")
pool = sys.argv[1]
rows = {}
with open(pool, encoding="utf-8", errors="replace") as f:
    for l in f:
        l = l.strip().strip("\x00")
        if '"RESOLVED"' not in l or "SCREEN" not in l:
            continue
        try:
            r = json.loads(l)
        except ValueError:
            continue
        rows[r["trial_id"]] = r.get("result_summary") or ""
coin = cal = 0
klass = collections.Counter(); shares = []
for s in rows.values():
    m = COIN.match(s)
    if m:
        coin += 1
        on, off = float(m.group(1)), float(m.group(2))
        d = on - off
        if on <= 0:
            klass["short_only (on<=0)"] += 1; shares.append(0.0)
        elif off < 0:
            klass["mixed (on>0, off<0)"] += 1; shares.append(min(1.0, on / d))
        else:
            klass["long_only (off>=0)"] += 1; shares.append(1.0)
    elif CAL.search(s):
        cal += 1
print(f"distinct screen trials {len(rows)}; coin-era present with legs {coin}; calibrated present (no legs) {cal}")
for k, n in klass.most_common():
    print(f"  {k}: {n} ({n / coin:.1%})")
shares.sort()
if shares:
    print(f"  mean share {sum(shares)/len(shares):.3f}; median {shares[len(shares)//2]:.3f}")
