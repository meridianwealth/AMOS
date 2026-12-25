import json,sys,importlib.util
from pathlib import Path
sys.path.insert(0, r'C:\dev\AdaptiveApex\wt-A6')
from adaptive_apex.governance import prereg_feasibility as NEW
spec=importlib.util.spec_from_file_location('pf_head', sys.argv[1]); OLD=importlib.util.module_from_spec(spec); sys.modules["pf_head"]=OLD; spec.loader.exec_module(OLD)
live=Path(r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod')
n=0; kmoved=[]; fmoved=[]; kboth=0; fboth=0
for r in ('artifacts','research'):
    for f in (live/r).rglob('*.json'):
        try:
            if f.stat().st_size>50_000_000: continue
            o=json.loads(f.read_text(encoding='utf-8'))
        except Exception: continue
        n+=1
        a,b=OLD._deciding_keys(o),NEW._deciding_keys(o)
        if a and b: kboth+=1
        if a!=b: kmoved.append((str(f.relative_to(live)),a,b))
        ea,eb=OLD.empty_deciding(o),NEW.empty_deciding(o)
        if ea and eb: fboth+=1
        if ea!=eb: fmoved.append((str(f.relative_to(live)),len(ea),len(eb)))
print('records read',n)
print('deciding-keys reading: both True',kboth,'moved',len(kmoved))
for m in kmoved: print('  K',*m)
print('F1 legacy reading: both non-empty',fboth,'moved',len(fmoved))
for m in fmoved: print('  F1',*m)
