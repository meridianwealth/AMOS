"""R-CL616-7 step 1: a seeded sample of 60 week turn ends the one-question counter did NOT flag, for the miss-rate
reader (read-only over the coordinator's transcripts). The counter is read from commit 1eb1feb7, as it ran. Prints JSON on stdout, counts on stderr.
    py -3.14 research/rcl616_7/sample_unflagged.py > unflagged.json
"""
import json,glob,os,random,sys
sys.path.insert(0,r'C:/dev/AdaptiveApex/wt-A5')
import subprocess
# the counter as it ran when the sample was drawn: HEAD 1eb1feb7, before CL-1062's fix
_src=subprocess.run(['git','-C',r'C:/dev/AdaptiveApex/wt-A5','show','1eb1feb7:adaptive_apex/governance/coordinator_checks.py'],
                    capture_output=True,text=True,encoding='utf-8',check=True).stdout
CC=type(sys)('cc_1eb1feb7'); exec(compile(_src,'cc_1eb1feb7','exec'),CC.__dict__)
P=r'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/coordinator_checks.jsonl'
rows=[json.loads(l) for l in open(P,encoding='utf-8') if l.strip()]
sids=sorted({r['session_id'] for r in rows})
base=os.path.expanduser('~/.claude/projects')
pool=[]; nflag=0; ntot=0
for sid in sids:
    for f in glob.glob(os.path.join(base,'*',sid+'.jsonl')):
        for l in open(f,encoding='utf-8',errors='replace'):
            try: e=json.loads(l)
            except Exception: continue
            m=e.get('message') or {}
            ts=(e.get('timestamp') or '')
            if not(e.get('type')=='assistant' and m.get('stop_reason')=='end_turn'): continue
            if not('2026-11-13T18:43'<=ts<'2026-11-20T18:44'): continue
            txt='\n'.join(c.get('text','') for c in (m.get('content') or []) if isinstance(c,dict) and c.get('type')=='text')
            if not txt.strip(): continue
            ntot+=1
            if len(CC.asks(txt))>=2: nflag+=1; continue
            if '?' not in CC.tail(txt): continue   # only ends carrying a question can hide a missed ask
            pool.append({'ts':ts,'sid':sid,'text':CC.tail(txt)[-1500:]})
print('week turn ends with text',ntot,'rule flags (recomputed)',nflag,'unflagged ends with a question',len(pool),
      file=sys.stderr)
rng=random.Random(20261204); s=rng.sample(pool,min(60,len(pool)))
# stdout: {"items": what the blind reader saw, "key": each item's time and session}; the caller redirects it.
sys.stdout.reconfigure(encoding='utf-8')
sys.stdout.write(json.dumps({'items':[{'id':f'U{i:03d}','text':x['text']} for i,x in enumerate(s)],'key':s},
                            ensure_ascii=False,indent=1))
