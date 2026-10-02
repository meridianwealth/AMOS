"""B5 addendum: three owners of 'how many judgements were made'."""
import sys, json, io, os, re, glob
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, 'snap')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'


def jl(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


judged = {}
for nm in ('bg_passes.jsonl', 'bg_failures.jsonl'):
    for r in jl(os.path.join(SNAP, nm)):
        judged[r['batch_id']] = r
batches = {}
resolved = {}
for r in jl(os.path.join(SNAP, 'kc4_pool.jsonl')):
    if r['trial_type'] == 'held-out batch' and str(r['trial_id']).startswith('BG-S-BG-'):
        if r['event'] == 'REGISTERED':
            batches[r['trial_id']] = r
        elif r['event'] == 'RESOLVED':
            resolved[r['trial_id']] = r
print('pool: held-out batch registrations BG-S-BG-*:', len(batches), ' resolved:', len(resolved))
print('judged rows on file (passes+failures):', len(judged))
miss = [b for b in batches if b not in judged]
print('registered in the pool, NO judged row on file:', len(miss))
c = Counter(str(batches[b]['date'])[:10] for b in miss)
print('   by registration date:', dict(sorted(c.items())))
unres = [b for b in miss if b not in resolved]
print('   of those, never RESOLVED in the pool either:', len(unres), unres[:6])
rs = Counter(re.sub(r'[-+]?\d+(\.\d+)?', 'N', str(resolved[b].get('result_summary')))[:70] for b in miss if b in resolved)
for k, v in rs.most_common(6):
    print('   resolved-without-file-row summary shape:', v, '|', k)
if miss:
    b = sorted(miss)[-1]
    print('   newest example:', json.dumps(batches[b], ensure_ascii=False)[:300])
    if b in resolved:
        print('      resolved as:', json.dumps(resolved[b], ensure_ascii=False)[:400])
extra = [b for b in judged if b not in batches]
print('judged rows on file with NO pool batch registration:', len(extra), extra[:5])
first_fail = next(jl(os.path.join(SNAP, 'bg_failures.jsonl')))
print('first bg_failures row:', first_fail['strategy_id'], first_fail['run_on'])
# progress
pj = Counter()
n_before = 0
seen_tier = False
for r in jl(os.path.join(SNAP, 'bg_progress.jsonl')):
    o = str(r.get('outcome', ''))
    if o.startswith('judged'):
        pj[o] += 1
print('progress judged outcomes:', dict(pj), 'total', sum(pj.values()))
# intraday vendor split
for iv in ('1h', '15m'):
    v = Counter()
    for p in glob.glob(os.path.join(R, 'data', 'cache', f'*_{iv}.provenance.json')):
        s = json.load(open(p, encoding='utf-8'))
        v[(s.get('vendor'), s['symbol'].rsplit('.', 1)[-1])] += 1
    print(iv, 'sidecars by (vendor, suffix):', {f'{a}|{b}': n for (a, b), n in v.most_common(8)})
