import sys, re, collections, json
sys.path.insert(0, '.')
from adaptive_apex.prospecting import presence_seeding as P
src = open('scripts/loop_background.py', encoding='utf-8').read()
calls = P.writer_outcome_prefixes(src)
print('mark() calls', len(calls))
dyn = [c for c in calls if c[2] is None]
print('dynamic-prefix calls', dyn)
cell_uncl = [c for c in calls if c[2] is not None and '|' not in c[1] and P.classify(c[2]) is None]
print('attribute-style mark calls:', len(re.findall(r'\.mark\(', src)), [m.start() for m in re.finditer(r'\bmark\s*=', src)][:5])
live = 'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/loop_state/bg_progress.jsonl'
import os
for cand in [live, 'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/prospecting/bg_progress.jsonl']:
    if os.path.exists(cand): live = cand; break
print('store', live, os.path.getsize(live))
kinds = collections.Counter(); unk = collections.Counter(); n = 0
for line in open(live, encoding='utf-8'):
    try: r = json.loads(line)
    except Exception: continue
    o = r.get('outcome') if isinstance(r, dict) else None
    if not isinstance(o, str): continue
    n += 1; c = P.classify(o); kinds[c] += 1
    if c is None: unk[o[:60]] += 1
print('rows', n, dict(kinds)); print('unclassified', unk.most_common(10))
recs = P.recut_from_bg_progress(live, recut_on='2026-12-11')
print('recut records', len(recs))
