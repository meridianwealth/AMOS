"""CL-1407 / R-CL1407-1 step 1 (b): each cost-step option replayed on the recorded index values (read through measure_ledger.extract). Uses the shipped attention_index.level_move and HYSTERESIS. Usage: run from the repo root: py -3.14 research/data/R-CL1407-1/replay_options.py LEDGER"""
import json,sys,statistics as S
sys.path.insert(0,'.')
from adaptive_apex.prospecting.attention_index import level_move, HYSTERESIS
sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent)); from measure_ledger import extract; D=extract(sys.argv[1]); ticks=D['ticks']
CAP=1  # ladder ceiling while the L2 probe is unbuilt: L1
def run(name, step_of, eligible=None, cap=3):
    lvl={}; flips=0; moves=0; up=[]; foc_at=[]; lastdir={}
    for t in ticks:
        iv=D['idx'][t]; foc=set(D['foc'][t])
        for p,v in iv.items():
            cur=lvl.get(p,0); L=cur
            if eligible and not eligible(p,t,foc):
                new=max(0,cur-1)
            else:
                new=min(cap,level_move(index_value=v,cost_step=step_of(t,iv,cur),current_level=cur))
            if new!=cur:
                moves+=1; d=1 if new>cur else -1
                if lastdir.get(p) and lastdir[p][0]==-d and lastdir[p][1]>=len(up)-3: flips+=1
                lastdir[p]=(d,len(up))
            lvl[p]=new
        up.append(sum(1 for p in iv if lvl.get(p,0)>=1))
        if foc: foc_at.append(sum(1 for p in foc if lvl.get(p,0)>=1)/len(foc))
    mx=max(lvl.values())
    print(f"{name:34s} at>=L1/tick med {S.median(up):5.1f} max {max(up):3d} | focus at>=L1 med {S.median(foc_at):.2f} | moves {moves:4d} flips<=3t {flips:3d} | top level reached {mx}")
mean=lambda iv: sum(iv.values())/len(iv)
med=lambda iv: S.median(iv.values())
run('O1 literal 10x/level, base=median', lambda t,iv,L: med(iv)*10**L)
run('O2 MVT mean, cap L3', lambda t,iv,L: mean(iv))
run('O2c MVT mean, cap L1', lambda t,iv,L: mean(iv), cap=1)
run('O5 focus-gated, MVT mean, cap L1', lambda t,iv,L: mean(iv), eligible=lambda p,t,f: p in f, cap=1)
run('O5k focus-gated, kth idx, cap L1', lambda t,iv,L: sorted(iv.values(),reverse=True)[min(7,len(iv)-1)]/(1+HYSTERESIS)*0.999, eligible=lambda p,t,f: p in f, cap=1)
print('--- O1 with descent judged against the step INTO the current level')
def run2(name, base, R, cap):
    lvl={}; flips=0; moves=0; up=[]; lastdir={}; n=0
    for t in ticks:
        iv=D['idx'][t]; b=base(iv)
        for p,v in iv.items():
            cur=lvl.get(p,0); new=cur
            if cur<cap and v>b*R**cur*(1+HYSTERESIS): new=cur+1
            elif cur>0 and v<b*R**(cur-1)*(1-HYSTERESIS): new=cur-1
            if new!=cur:
                moves+=1; d=new-cur
                if lastdir.get(p) and lastdir[p][0]==-d and lastdir[p][1]>=n-3: flips+=1
                lastdir[p]=(d,n)
            lvl[p]=new
        n+=1; up.append(sum(1 for p in iv if lvl.get(p,0)>=1))
    print(f"{name:34s} at>=L1 med {S.median(up)} | moves {moves} flips {flips} | levels {sorted(collections.Counter(lvl.values()).items())}")
import collections
run2("O1' median base, R=10, cap L3", med, 10, 3)
run2("O1' mean base, R=10, cap L3", mean, 10, 3)
run2("O1' mean base, R=3, cap L3", mean, 3, 3)
