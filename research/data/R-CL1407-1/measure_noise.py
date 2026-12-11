"""CL-1407 / R-CL1407-1 step 1 (c): how much a patch's recorded index moves tick to tick (the gate's noise is set from this). Usage: py -3.14 measure_noise.py LEDGER"""
import json, sys, math, statistics as S
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent)); from measure_ledger import extract; D = extract(sys.argv[1]); ticks = D['ticks']
d = []; prev = {}
for t in ticks:
    for p, v in D['idx'][t].items():
        if p in prev and prev[p] > 0 and v > 0:
            d.append(math.log(v / prev[p]))
        prev[p] = v
a = [abs(x) for x in d]
print(f"tick-to-tick log change of a patch's index: n {len(d)}, sd {S.pstdev(d):.4f}, median |x| {S.median(a):.4f}, p90 |x| {S.quantiles(a, n=10)[-1]:.4f}, share |x|>0.15 {sum(1 for x in a if x > 0.15)/len(a):.3f}")
means = [S.mean(D['idx'][t].values()) for t in ticks]
print(f"fabric mean index per tick: median {S.median(means):.3f}, min {min(means):.3f}, max {max(means):.3f}")
