import sys, json, io, os, re
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'
HERE = os.path.dirname(os.path.abspath(__file__))
t2 = json.load(open(os.path.join(R, 'data', 'tester', 't2_status.json'), encoding='utf-8'))
print('t2 status ids:', len(t2['status']), list(t2['status'].keys()))
for sid, v in list(t2['status'].items())[:40]:
    print(sid, 'keys', list(v.keys()))
    s = json.dumps(v, ensure_ascii=False)
    i = s.find('cost dial')
    print('   cost-dial fragment:', s[max(0, i - 80): i + 220] if i >= 0 else None)
    ev = (v.get('budget') or {}).get('evidence')
    print('   evidence:', json.dumps(ev, ensure_ascii=False)[:400] if ev else None)
sm = json.load(open(os.path.join(R, 'data', 'tester', 'strategy_metrics.json'), encoding='utf-8'))
print('strategy_metrics type', type(sm).__name__, list(sm.keys())[:10] if isinstance(sm, dict) else len(sm))
print(json.dumps(sm, ensure_ascii=False)[:1500])
# pool pilot summaries
c = Counter()
ex = {}
with open(os.path.join(HERE, 'snap', 'kc4_pool.jsonl'), encoding='utf-8') as f:
    for line in f:
        r = json.loads(line)
        rs = r.get('result_summary')
        if r['event'] == 'RESOLVED' and rs and rs.startswith('pilot'):
            k = re.sub(r'[-+]?\d+(\.\d+)?', 'N', rs)[:90]
            c[k] += 1
            ex.setdefault(k, rs)
for k, v in c.most_common(12):
    print(v, '|', ex[k][:400])
