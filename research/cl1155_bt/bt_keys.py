import sys, json, collections
sys.path.insert(0, '.')
from adaptive_apex.prospecting import presence_seeding as P
live = 'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/loop_state/bg_progress.jsonl'
first = None; cell_unk = collections.Counter(); inst_unk = 0
for line in open(live, encoding='utf-8'):
    try: r = json.loads(line)
    except Exception: continue
    if not isinstance(r, dict) or not isinstance(r.get('outcome'), str): continue
    if first is None: first = sorted(r.keys()); print('keys', first)
    if P.classify(r['outcome']) is None:
        k = str(r.get('key', r.get('cell', '')))
        if '|' in k: cell_unk[r['outcome'][:50]] += 1
        else: inst_unk += 1
print('unclassified instrument-level', inst_unk, 'cell-level', sum(cell_unk.values()), cell_unk.most_common(5))
