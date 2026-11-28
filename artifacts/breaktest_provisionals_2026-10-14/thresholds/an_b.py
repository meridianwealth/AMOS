import json, collections
R = json.load(open("seam_planted.json"))
for seed in (20261014, 20261015):
    bad = {v: set(tuple(x) for x in R[f"{v}_B_{seed}"]["bad"]) for v in (1,2,3,4,5,7,10)}
    print("seed", seed)
    for v in (1,2,3,4,5,7,10):
        c = collections.Counter((k[2], k[3], k[4]) for k in bad[v])
        print(" v", v, len(bad[v]), dict(sorted(c.items())))
    only3 = bad[3] - bad[2] - bad[4]
    print(" R2 bad at 3 not at 2 nor 4:", len(only3))
    print(" bad at 3 not 4:", len(bad[3]-bad[4]), "bad at 4 not 3:", len(bad[4]-bad[3]))
    print(" bad at 3 not 5:", len(bad[3]-bad[5]), "bad at 5 not 3:", len(bad[5]-bad[3]))
    c = collections.Counter((k[3], k[4], k[5], k[6]) for k in bad[3]-bad[5]); print("  3-5 by m,c,n,lag", dict(sorted(c.items())))
    c = collections.Counter((k[1]) for k in bad[3]-bad[5]); print("  3-5 by ratio", dict(sorted(c.items())))
    c = collections.Counter((k[3],k[4]) for k in bad[5]); print("  5 residual by m,c", dict(sorted(c.items())))
    c = collections.Counter((k[5],k[6]) for k in bad[5]); print("  5 residual by n,lag", dict(sorted(c.items())))
