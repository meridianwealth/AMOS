# Stylised: T-R14's rule (anytime bound, 10-block floor) on k pooled members that die together.
import sys, numpy as np
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import forward_edge_check as fe
rng=np.random.default_rng(20261009)
block=30; bpy=252/block; P=4000; years=10; nb=int(years*bpy)
def first_absent(bm):
    k=np.arange(1,bm.shape[1]+1.0); cs=np.cumsum(bm,1); cs2=np.cumsum(bm*bm,1); m=cs/k
    with np.errstate(all="ignore"):
        var=(cs2-k*m*m)/(k-1); r=1/30; inner=2*(k*r+1)/(k*k*r)
        hw=np.sqrt(np.maximum(var,0)*inner*np.log(np.sqrt(k*r+1)/0.05))
    a=(m+hw<0)&(k>=10); f=np.where(a.any(1),np.argmax(a,1)+1,np.inf); return f/bpy
for sr_after in (-0.5,-1.0):
  for k in (1,3,10):
    rho=0.1
    sd_member=1/np.sqrt(bpy)            # per-block sd with unit annual vol
    sd_pool=sd_member*np.sqrt((1+(k-1)*rho)/k)
    mu=np.r_[np.full(int(bpy),0.5/bpy), np.full(nb-int(bpy),sr_after/bpy)]
    bm=mu+rng.standard_normal((P,nb))*sd_pool
    t=first_absent(bm)
    print(f"SR after {sr_after:+.1f} k={k:2d}: P(ABSENT by 5y) {np.mean(t<=5):.3f}  by 10y {np.mean(t<=10):.3f}  median {np.median(t):.1f}y")
