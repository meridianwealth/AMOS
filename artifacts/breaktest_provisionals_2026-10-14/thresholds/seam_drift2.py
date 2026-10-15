"""Planted C: k=1..3 seam readings under intraday DRIFT (no overnight gap),
the drift attack on small k. Thin first session of m bars, no stale prints."""
import json, math, random, sys, collections, os
from multiprocessing import Pool
REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
import scripts.mc_f70_data_acts as G
from adaptive_apex.series import split_adjust as sa
BPD = G.BARS_PER_DAY

def run(args):
    v, om, seed = args
    sa.SEAM_MIN_BARS = v
    G.OPEN_MULT = om
    rng = random.Random(seed)
    cnt = collections.Counter(); bad = []
    k = 300_000
    for sigma in G.SIGMAS:
        for ratio in (0.5, 1.128, 1.25, 2.0):
            for rep in range(40):
                k += 1
                dates, clean = G._world(seed, k, sigma, "intraday")
                e = BPD * rng.randrange(300 // BPD, (G.N_BARS - 300) // BPD)
                wit = G._witness(dates, clean, e, div=(rep % 2 == 1))
                lo, hi = max(0, e - 600), e + 8 * BPD
                D0, C0 = dates[lo:hi], clean[lo:hi]; ee = e - lo
                rec = G._record(D0, ee, ratio)
                for m in (1, 2, 3, 7):
                    keep = [i for i in range(len(D0)) if not (ee + m <= i < ee + BPD)]
                    dk = [D0[i] for i in keep]; ck = [C0[i] for i in keep]
                    days = sorted({d[:10] for d in dk}); d0 = days.index(D0[ee][:10])
                    for state in ("RAW", "ADJ"):
                        px = [p * ratio if (state == "RAW" and i < ee) else p for i, p in enumerate(ck)]
                        ref = sa.adjust("P.US", list(zip(dk, px)), [rec], witness=wit).readings[0]
                        for n, lag in ((1, 0), (2, 1), (3, 2)):
                            last = days[d0 + n - 1]
                            cut = max(i for i, d in enumerate(dk) if d[:10] <= last) + 1
                            wend = days[d0 + n - 1 - lag]
                            w = {d: x for d, x in wit.items() if d <= wend}
                            a = sa.adjust("P.US", list(zip(dk[:cut], px[:cut])), [rec], witness=w)
                            r = a.readings[0]; served = [x for _, x in a.series]
                            key = (sigma, ratio, rep, m, state, n, lag)
                            if state == "ADJ":
                                if r.verdict == sa.APPLIED or served != px[:len(served)]:
                                    cnt["adj_wrong"] += 1; bad.append(key)
                                cnt["adj_held"] += r.verdict == sa.PENDING
                                continue
                            if ref.verdict != sa.APPLIED: continue
                            cnt["seen"] += 1
                            ri = dk.index(ref.bar)
                            exact = r.verdict == sa.APPLIED and r.bar == ref.bar and max(
                                abs(math.log(q / c)) for q, c in zip(served, ck)) < 1e-6
                            if exact: cnt["applied"] += 1
                            elif r.verdict == sa.PENDING and len(served) <= ri: cnt["held"] += 1
                            else:
                                cnt["raw_jump"] += 1; bad.append(key)
                                cnt["wrong_AA"] += r.verdict == sa.ALREADY_ADJUSTED
    return v, om, seed, dict(cnt), bad

if __name__ == "__main__":
    jobs = [(v, om, s) for v in (1, 2, 3, 4, 5) for om in (1.0, 2.0) for s in (20261017, 20261018)]
    out = {}
    with Pool(15) as p:
        for v, om, s, c, bad in p.imap_unordered(run, jobs):
            print(v, om, s, json.dumps(c), flush=True); out[f"{v}_{om}_{s}"] = {"c": c, "bad": bad}
    json.dump(out, open("seam_drift2.json", "w"))
