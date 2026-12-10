"""Read-only K9: per patch, hand_off rows (ready / not-ready / unmeasured, by
distinct strategy, final measured state) and ACQUISITION_PROPOSAL counts; reproduces
gate_feedback.json's fold and gives the hand-off-only ratio alongside."""
import json, sys, collections as C
D = sys.argv[1]
st = C.defaultdict(dict); prop = C.Counter(); propdays = C.defaultdict(set)
with open(f"{D}/fabric_ledger.jsonl", encoding="utf-8") as f:
    for l in f:
        if '"hand_off"' not in l and 'ACQUISITION_PROPOSAL' not in l: continue
        r = json.loads(l)
        if r['event'] == 'ACQUISITION_PROPOSAL' and r.get('patch_id'):
            prop[r['patch_id']] += 1; propdays[r['patch_id']].add(r['recorded_on'])
        elif r['event'] == 'LOOK' and r.get('stage') == 'hand_off':
            t = r.get('findings') or ''
            s = 'ready' if 'gate: ready' in t else 'not-ready' if 'gate: not-ready' in t else 'unmeasured'
            prev = st[r['patch_id']].get(r['strategy_id'])
            if prev in ('ready', 'not-ready'): continue
            st[r['patch_id']][r['strategy_id']] = s
gf = json.load(open(f"{D}/gate_feedback.json"))['ready_rate_by_patch']
tot = C.Counter()
print("patch | strategies handed | ready | not-ready | unmeasured | ready/(ready+not-ready) | proposals | fold(ready/(ready+notready+proposals)) | gate_feedback.json")
for p in sorted(set(st) | set(prop)):
    c = C.Counter(st[p].values()); tot.update(c)
    m = c['ready'] + c['not-ready']
    fold = c['ready'] / (m + prop[p]) if (m + prop[p]) else None
    print(p, sum(c.values()), c['ready'], c['not-ready'], c['unmeasured'],
          f"{c['ready']/m:.3f}" if m else '-', prop[p], f"{fold:.4f}" if fold is not None else '-', gf.get(p))
m = tot['ready'] + tot['not-ready']
print("TOTAL", dict(tot), "ready/(measured)", f"{tot['ready']/m:.4f}" if m else '-', "proposals", sum(prop.values()))
