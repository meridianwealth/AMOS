"""Attacks on the winner (Bs) and the runner-up (H2), as pre-registered.
  attack.py jitter VARIANT SEED   - S8 worlds, stale prints jittered by 1e-6 (not exact repeats)
  attack.py recur VARIANT SEED    - S8 worlds with NO stale print, but one post-split bar set
                                    exactly to a pre-split raw price ... scaled: a genuine
                                    recurrence of a raw price after the split
  attack.py noread VARIANT SEED   - how many seam decisions the guard could NOT hold because
                                    the primary will never read (before side short)
"""
import collections, json, math, os, random, sys
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"); sys.path.insert(0, D)
import variants as V
import scripts.mc_f70_data_acts as G
from adaptive_apex.series import split_adjust as sa
BPD = G.BARS_PER_DAY


def worlds(seed, mode):
    rng = random.Random(seed ^ 0xB7EA)
    k = 700_000
    for sigma in G.SIGMAS:
        for ratio in G.S7_RATIOS:
            for rep in range(4):
                k += 1
                dates, clean = G._world(seed, k, sigma, "intraday")
                e = BPD * rng.randrange(300 // BPD, (G.N_BARS - 300) // BPD)
                wit = G._witness(dates, clean, e, div=(rep % 2 == 1))
                lo, hi = max(0, e - 600), e + 8 * BPD
                D0, C0 = dates[lo:hi], clean[lo:hi]; ee = e - lo
                rec = G._record(D0, ee, ratio)
                for m, c in G.S8_MC:
                    if mode == "recur" and c:
                        continue
                    keep = [i for i in range(len(D0)) if not (ee + m <= i < ee + BPD)]
                    for state in ("RAW", "ADJ"):
                        px0 = [p * ratio if (state == "RAW" and i < ee) else p for i, p in enumerate(C0)]
                        for j in range(ee + m - c, ee + m):
                            px0[j] = px0[ee - 1] * (1 + 1e-6 if mode == "jitter" else 1)
                        if mode == "recur" and m >= 2:
                            # a genuine post-split print equal to a pre-split RAW price
                            # that is close to it (the nearest raw pre price in level)
                            pre = [px0[i] for i in range(ee - 2 * BPD, ee)]
                            tgt = min(pre, key=lambda q: abs(math.log(q / px0[ee + 1])))
                            if abs(math.log(tgt / px0[ee + 1])) < 0.02:
                                px0[ee + 1] = tgt
                        dk = [D0[i] for i in keep]; pk = [px0[i] for i in keep]
                        days = sorted({d[:10] for d in dk}); d0 = days.index(D0[ee][:10])
                        for n in G.S7_DAYS:
                            cut = max(i for i, d in enumerate(dk) if d[:10] <= days[d0 + n - 1]) + 1
                            for lag in G.S7_LAGS:
                                wend = days[d0 + n - 1 - lag] if n - 1 - lag >= 0 else days[d0 - 1]
                                w = {d: v for d, v in wit.items() if d <= wend}
                                yield state, m, c, n, lag, dk[:cut], pk[:cut], rec, w


def run(mode, seed):
    cnt = collections.Counter()
    for state, m, c, n, lag, dk, pk, rec, w in worlds(seed, "recur" if mode == "recur" else ("jitter" if mode == "jitter" else "plain")):
        if mode == "noread":
            r, _ = V.ORIG(pk, dk, rec, w)
            if r.by == sa.BY_WITNESS_SEAM and r.verdict in (sa.APPLIED, sa.ALREADY_ADJUSTED):
                cnt["seam_decided"] += 1
                if not sa._primary_waits(dk, pk, w, rec.effective_date):
                    cnt["seam_decided_primary_never_reads"] += 1
            continue
        r = sa.adjust("P.US", list(zip(dk, pk)), [rec], witness=w).readings[0]
        if state == "ADJ":
            cnt["adj_wrong"] += r.verdict == sa.APPLIED
            cnt["adj_held"] += r.verdict == sa.PENDING
        else:
            cnt["raw_rows"] += 1
            cnt["raw_held"] += r.verdict == sa.PENDING
            cnt["raw_applied"] += r.verdict == sa.APPLIED
            cnt["raw_read_adjusted"] += r.verdict == sa.ALREADY_ADJUSTED
            cnt["raw_other"] += r.verdict not in (sa.PENDING, sa.APPLIED, sa.ALREADY_ADJUSTED)
    return dict(cnt)


if __name__ == "__main__":
    mode, name, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    V.install(name)
    res = run(mode, seed)
    os.makedirs(os.path.join(D, "attacks"), exist_ok=True)
    json.dump(res, open(os.path.join(D, "attacks", f"{mode}_{name}_{seed}.json"), "w"), indent=1)
    print(mode, name, seed, json.dumps(res))
