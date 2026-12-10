"""Read-only: reconstruct the 2026-12-10 table cut from the ledger LOOK rows,
screen_buckets and the FOCUS_DECISION rows; report by class where FX/commodity fall."""
import json, re, sys, collections as C
D = sys.argv[1]; day = sys.argv[2] if len(sys.argv) > 2 else "2026-12-10"
uni = {(n['instrument'], n['venue']): n for n in json.load(open(f"{D}/universe_u-{day}.json"))['nodes']}
sb = {(v['instrument'], v['venue']): v for v in json.load(open(f"{D}/screen_buckets.json"))['verdicts']}
looks, focus = [], []
pat = re.compile(r"bars=(\d+) vol=([0-9.eE-]+|None) quality=(PASS|\S.*?) anomaly")
with open(f"{D}/fabric_ledger.jsonl", encoding="utf-8") as f:
    for l in f:
        if f'"recorded_on": "{day}"' not in l: continue
        r = json.loads(l)
        if r['event'] == 'LOOK' and r.get('stage') == 'sentinel' and r['entry_id'].startswith(f"{day}-sentinel-"):
            inst, ven = r['entry_id'][len(f"{day}-sentinel-"):].rsplit('@', 1)
            m = pat.search(r['findings'])
            looks.append((inst, ven, r['patch_id'], float(m.group(2)) if m and m.group(2) != 'None' else None, m.group(3) == 'PASS' if m else None))
        elif r['event'] == 'FOCUS_DECISION':
            focus.append(r['patch_id'])
rank = {p: i for i, p in enumerate(focus)}
cands = []
for inst, ven, pid, vol, q in looks:
    b = sb.get((inst, ven), {}).get('bucket')
    cls = uni.get((inst, ven), {}).get('asset_class', '?')
    if b == 'approved' and q:
        cands.append((rank.get(pid, 10**6), -(vol or 0), inst, cls, pid, vol))
cands.sort()
print("looks", len(looks), "candidates(approved & quality PASS)", len(cands))
print("candidates by class", C.Counter(c[3] for c in cands))
top = cands[:120]
print("reconstructed top120 by class", C.Counter(c[3] for c in top))
print("120th row:", top[-1][2:], "focused rows:", sum(1 for c in top if c[0] < 10**6))
fx = [c for c in cands if c[3] in ('forex', 'commodity')]
best = sorted(fx, key=lambda c: c[1])[:5]
for c in best: print("best fx/cmdty", c[2:], "position", cands.index(c) + 1)
looks_cls = C.Counter((uni.get((i, v), {}).get('asset_class', '?'), q) for i, v, p, vol, q in looks)
print("looks by (class, quality PASS)", looks_cls)
tab = json.load(open(f"{D}/targeting_table.json"))
actual = [r['instrument'] for r in tab['rows']]
print("match actual table set:", set(actual) == set(c[2] for c in top), "order match:", actual == [c[2] for c in top])
