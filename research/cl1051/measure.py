"""CL-1051 measurement: ids self_resolved_ids reads self-resolved that adopt_authority.ruled_index holds as Hussain's. Usage: py -3.14 research/cl1051/measure.py [REV]"""
import sys; sys.path.insert(0,'.')
from adaptive_apex.governance import adopt_authority as AA, provisional_build as PB
from adaptive_apex.governance.citation_check import live_text
import subprocess
t=subprocess.run(['git','show',sys.argv[1] + ':MILESTONE_LEDGER.md' if len(sys.argv) > 1 else 'HEAD:MILESTONE_LEDGER.md'],capture_output=True).stdout.decode('utf-8','replace')
blocks,by_id,_=AA.ruled_index(t)
n_add=0; dropped=set(); kept=set()
for n in sorted(blocks):
    if n<1100: continue
    ids=PB.self_resolved_ids(live_text(blocks[n]))
    his=[i for i in ids if i in by_id]
    if his: n_add+=1; dropped|=set(his)
    kept|=set(i for i in ids if i not in by_id)
print('addenda>=1100 with a his-ruled id read self-resolved:',n_add)
print('distinct his ids:',len(dropped),'still self-resolved:',len(kept))
for i in sorted(dropped):
    r=by_id[i]; print(i,r.addendum,r.source,repr(r.quote[:70]))
