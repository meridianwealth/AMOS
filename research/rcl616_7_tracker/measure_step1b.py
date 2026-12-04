"""R-CL616-7 tracker, step 1 again (A3, 2026-12-04): how many of the 171 deferred asks repeat an earlier one?
Read-only; reuses the gate's loader and matcher (scripts/mc_rcl616_7_tracker.py at 4af9dde8). Prints JSON."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'scripts'))
import mc_rcl616_7_tracker as G
rows, labels, _ = G.load()
seen, dup, distinct = [], 0, 0
for r, l in zip(rows, labels):
    if r['check'] != 'one_question' or l['final'] != 'TRUE':
        continue
    for q in r['asks'][1:]:
        if any(G.jac(q, s) >= G.JAC or (G.ids(q) & G.ids(s)) for s in seen):
            dup += 1
        else:
            distinct += 1
        seen.append(q)
print(json.dumps({'deferred': dup + distinct, 'repeat_an_earlier_deferred': dup, 'distinct': distinct}))
