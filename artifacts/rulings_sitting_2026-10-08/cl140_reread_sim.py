# CL-140 break-test: does re-reading a mostly-overlapping holdout inflate false passes, and what count is right?
import numpy as np
rng=np.random.default_rng(20261008)
H=250; REPS=20000; Z=1.645
def t(x): return x.mean()/x.std(ddof=1)*np.sqrt(len(x))
for gap in (1,5,25,250):          # new bars between successive reads
  for k in (1,3,19):
    ever=0
    for _ in range(REPS//10):
      x=rng.standard_normal(H+gap*(k-1))      # null: no edge
      ever+=any(t(x[i*gap:i*gap+H])>Z for i in range(k))
    print(f'gap {gap:3d} bars  reads {k:2d}  P(ever passes | null) {ever/(REPS//10):.3f}   nominal-count Bonferroni bar would be alpha/{k}')
