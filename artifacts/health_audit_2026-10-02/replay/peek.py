import sys, json, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'
def peek_jsonl(rel, n=2, tail=1, maxc=1800):
    p = os.path.join(R, rel)
    print('#'*8, rel, os.path.getsize(p))
    cnt = 0; last = None; first = []
    with open(p, encoding='utf-8', errors='replace') as f:
        for l in f:
            cnt += 1
            if cnt <= n: first.append(l)
            last = l
    for l in first: print(l.strip()[:maxc])
    print('...LAST:', last.strip()[:maxc])
    print('rows', cnt)
def peek_json(rel, maxc=2500):
    p = os.path.join(R, rel)
    print('#'*8, rel, os.path.getsize(p))
    d = json.load(open(p, encoding='utf-8'))
    print(type(d).__name__, (list(d.keys())[:40] if isinstance(d, dict) else len(d)))
    print(json.dumps(d)[:maxc])
for a in sys.argv[1:]:
    if a.endswith('.jsonl') or a.endswith('.log'): peek_jsonl(a)
    else: peek_json(a)
