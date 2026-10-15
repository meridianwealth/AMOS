"""Sweep SEAM_MIN_BARS on planted worlds.
A: the gate's own part_s7 + judge_s7 (seeds 20261013, 71).
B: thin first session (m of 7 bars kept) with c stale pre-split prints, lags 0-2.
"""
import json, math, os, random, sys, collections
from multiprocessing import Pool

REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
import scripts.mc_f70_data_acts as G
from adaptive_apex.series import split_adjust as sa

VALUES = (1, 2, 3, 4, 5, 7, 10)
BPD = G.BARS_PER_DAY
MC = ((1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2), (4, 0), (4, 1), (4, 2), (4, 3),
      (7, 0), (7, 1), (7, 2), (7, 3))


def part_b(seed):
    rng = random.Random(seed ^ 0xB7EA)
    rows = []
    k = 700_000
    for sigma in G.SIGMAS:
        for ratio in G.S7_RATIOS:
            for rep in range(4):
                k += 1
                dates, clean = G._world(seed, k, sigma, "intraday")
                e = BPD * rng.randrange(300 // BPD, (G.N_BARS - 300) // BPD)
                wit = G._witness(dates, clean, e, div=(rep % 2 == 1))
                # trim the world for speed: 600 bars before, 8 sessions after
                lo, hi = max(0, e - 600), e + 8 * BPD
                D0, C0 = dates[lo:hi], clean[lo:hi]
                ee = e - lo
                rec = G._record(D0, ee, ratio)
                for m, c in MC:
                    keep = [i for i in range(len(D0)) if not (ee + m <= i < ee + BPD)]
                    for state in ("RAW", "ADJ"):
                        px0 = [p * ratio if (state == "RAW" and i < ee) else p
                               for i, p in enumerate(C0)]
                        stale = set()
                        if state == "RAW" and c:
                            for j in range(ee + m - c, ee + m):
                                px0[j] = px0[ee - 1]
                                stale.add(j)
                        dates_k = [D0[i] for i in keep]
                        px = [px0[i] for i in keep]
                        cl = [C0[i] for i in keep]
                        st = {keep.index(j) for j in stale}
                        ref = sa.adjust("PLANT.US", list(zip(dates_k, px)), [rec],
                                        witness=wit).readings[0]
                        days = sorted({d[:10] for d in dates_k})
                        d0 = days.index(D0[ee][:10])
                        for n in range(1, 7):
                            last_day = days[d0 + n - 1]
                            cut = max(i for i, d in enumerate(dates_k) if d[:10] <= last_day) + 1
                            dd, pp = dates_k[:cut], px[:cut]
                            for lag in (0, 1, 2):
                                wend = days[d0 + n - 1 - lag] if n - 1 - lag >= 0 else days[d0 - 1]
                                w = {d: v for d, v in wit.items() if d <= wend}
                                a = sa.adjust("PLANT.US", list(zip(dd, pp)), [rec], witness=w)
                                r = a.readings[0]
                                served = [v for _, v in a.series]
                                exact = None
                                if state == "RAW" and r.verdict == sa.APPLIED:
                                    exact = max(abs(math.log(q / cc)) for j, (q, cc)
                                                in enumerate(zip(served, cl)) if j not in st) < 1e-6
                                rows.append(dict(sigma=sigma, ratio=ratio, state=state, m=m, c=c,
                                                 n=n, lag=lag, v=r.verdict, by=r.by, bar=r.bar,
                                                 ref=ref.verdict, ref_bar=ref.bar, exact=exact,
                                                 kept=len(served),
                                                 ref_index=(dates_k.index(ref.bar) if ref.bar else None),
                                                 changed=served != pp[:len(served)]))
    return rows


def judge_b(rows):
    need = sa.WITNESS_GAP + 3
    out = collections.Counter()
    bad_keys = []
    for r in rows:
        key = (r["sigma"], r["ratio"], r["state"], r["m"], r["c"], r["n"], r["lag"])
        if r["state"] == "ADJ":
            if r["v"] == sa.APPLIED or r["changed"]:
                out["adj_wrong"] += 1; bad_keys.append(key)
            if r["v"] == sa.PENDING:
                out["adj_held"] += 1
            continue
        if r["ref"] != sa.APPLIED:
            continue
        out["seen"] += 1
        if r["v"] == sa.APPLIED and r["bar"] == r["ref_bar"] and r["exact"]:
            out["applied"] += 1
        elif r["v"] == sa.PENDING and r["kept"] <= r["ref_index"]:
            out["held"] += 1
        else:
            out["raw_jump"] += 1; bad_keys.append(key)
            if r["v"] == sa.ALREADY_ADJUSTED:
                out["wrong_already_adjusted"] += 1
    return dict(out), bad_keys


def job(args):
    v, part, seed = args
    sa.SEAM_MIN_BARS = v
    if part == "A":
        res = G.part_s7(seed)
        j = G.judge_s7(res)
        return v, part, seed, j, None
    rows = part_b(seed)
    j, bad = judge_b(rows)
    return v, part, seed, j, bad


if __name__ == "__main__":
    jobs = [(v, "A", s) for v in VALUES for s in (20261013, 71)] + \
           [(v, "B", s) for v in VALUES for s in (20261014, 20261015)]
    res = {}
    with Pool(14) as pool:
        for v, part, seed, j, bad in pool.imap_unordered(job, jobs):
            print(v, part, seed, json.dumps(j), flush=True)
            res[f"{v}_{part}_{seed}"] = {"judge": j, "bad": bad}
    json.dump(res, open(os.path.join(OUT, "seam_planted.json"), "w"), default=str)
