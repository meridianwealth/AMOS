import json,sys,re,os,collections
from pathlib import Path
roots=[Path('artifacts'),Path('research')]
tok=collections.Counter(); files=collections.defaultdict(set); nfiles=0; bad=0
def walk(o,f):
    if isinstance(o,dict):
        for k,v in o.items():
            ks=str(k)
            if 'decid' in ks.lower():
                tok[ks]+=1; files[ks].add(str(f))
            walk(v,f)
    elif isinstance(o,list):
        for v in o: walk(v,f)
for r in roots:
    for f in r.rglob('*.json'):
        try:
            if f.stat().st_size>50_000_000: continue
            o=json.loads(f.read_text(encoding='utf-8'))
        except Exception: bad+=1; continue
        nfiles+=1; walk(o,f)
print('json files read',nfiles,'unreadable',bad,'distinct decid keys',len(tok))
for k,c in tok.most_common(80): print(f'{c:6d} {len(files[k]):4d}  {k!r}  e.g. {sorted(files[k])[0]}')
