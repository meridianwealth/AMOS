import sys, pickle, time
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba
d = pickle.load(open("streams_2026-10-13.pkl","rb"))
for lab in d:
    p = ba.prepare(d[lab]["streams"])
    names = sorted(p.streams)
    t=time.time(); rr = ba.representative_rank(p.streams); t1=time.time()-t
    print(lab, len(names), p.bars, list(p.excluded), "rep", round(rr,3), "er", round(ba.effective_rank(p.streams),3), "clusters", ba.clusters(p.streams), round(t1,3))
lab="SPY"; p=ba.prepare(d[lab]["streams"]); names=sorted(p.streams)
t=time.time(); a=ba.never_fall(p.streams, names, names[:-1], label="x", seed=1, draws=50); print(a.as_dict(), time.time()-t)
