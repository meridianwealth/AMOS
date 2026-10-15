"""CL-272: A against P1 (prereg_cl272.md). Usage:
  cl272_harness.py planted VARIANT SEED   -> cl272_runs/planted_V_SEED.json
  cl272_harness.py real VARIANT LAG       -> cl272_runs/real_V_LAG.json
"""
import collections, contextlib, json, math, os, random, sys
from dataclasses import replace
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
import scripts.mc_f70_data_acts as G
from adaptive_apex.series import split_adjust as sa
BPD = G.BARS_PER_DAY
ORIG = sa.read_record
RAW_NOW = [None]
a_rec = [None]


def p1(px, dates, rec, witness=None):
    r, k = ORIG(px, dates, rec, witness)
    if r.verdict == sa.APPLIED and r.by in (sa.BY_WITNESS, sa.BY_WITNESS_SEAM):
        bj = dates.index(r.bar)
        e = math.log(rec.factor)
        j = math.log(px[bj] / px[bj - 1])
        if not abs(j - e) < abs(j):
            return replace(r, verdict=sa.NOT_THE_RATIO), None
    return r, k


def tally(c, a, true_bar, clean_by_date, state, prefix):
    r = a.readings[0]
    if state == "ADJ":
        c[prefix + "adj_applied"] += r.verdict == sa.APPLIED
        return
    c[prefix + "raw_rows"] += 1
    if r.verdict == sa.APPLIED:
        if r.bar != true_bar:
            c[prefix + "wrong_bar"] += 1
            raw = RAW_NOW[0]; rawd = [d for d, _ in raw]; i = rawd.index(r.bar)
            j = math.log(raw[i][1] / raw[i - 1][1])
            e = math.log(a_rec[0].factor)
            c[prefix + ("wrong_bar_a" if not abs(j - e) < abs(j) else "wrong_bar_b")] += 1
        else:
            ex = all(abs(math.log(v / clean_by_date[d])) < 1e-6 for d, v in a.series)
            c[prefix + ("exact" if ex else "applied_inexact")] += 1
    elif r.verdict == sa.PENDING:
        c[prefix + "held"] += 1
    else:
        c[prefix + "served_raw"] += 1
        c[prefix + "served_raw_" + r.verdict] += 1


def planted(seed):
    c = collections.Counter()
    # S7-generator worlds: clean and early, full series and as of n, lag
    rng = random.Random(seed ^ 0x5EA3)
    k = 900_000
    for sigma in G.SIGMAS:
        for ratio in G.S7_RATIOS:
            for rep in range(G.REPS):
                k += 1
                dates, clean = G._world(seed, k, sigma, "intraday")
                e = BPD * rng.randrange(300 // BPD, (G.N_BARS - 300) // BPD)
                wit = G._witness(dates, clean, e, div=(rep % 2 == 1))
                rec = G._record(dates, e, ratio)
                days = sorted({d[:10] for d in dates}); d0 = days.index(dates[e][:10])
                cb = dict(zip(dates, clean))
                for variant in ("clean", "early"):
                    jump = e - 1 if variant == "early" else e
                    for state in ("RAW", "ADJ"):
                        px = [p * ratio if (state == "RAW" and i < jump) else p for i, p in enumerate(clean)]
                        RAW_NOW[0] = list(zip(dates, px)); a_rec[0] = rec
                        a = sa.adjust("P.US", list(zip(dates, px)), [rec], witness=wit)
                        tally(c, a, dates[jump], cb, state, "full_")
                        for n in G.S7_DAYS:
                            cut = e + n * BPD
                            for lag in G.S7_LAGS:
                                wend = days[d0 + n - 1 - lag] if n - 1 - lag >= 0 else days[d0 - 1]
                                w = {d: v for d, v in wit.items() if d <= wend}
                                RAW_NOW[0] = list(zip(dates[:cut], px[:cut])); a_rec[0] = rec
                                a = sa.adjust("P.US", list(zip(dates[:cut], px[:cut])), [rec], witness=w)
                                tally(c, a, dates[jump], cb, state, "asof_")
    # part_s intraday worlds at offset 0 (full series)
    rng = random.Random(seed ^ 0x7A1)
    for sigma in G.SIGMAS:
        for ratio in G.RATIOS:
            for rep in range(G.REPS):
                k += 1
                dates, clean = G._world(seed, k, sigma, "intraday")
                e = BPD * rng.randrange(300 // BPD, (G.N_BARS - 300) // BPD)
                wit = G._witness(dates, clean, e, div=(rep % 2 == 1))
                rec = G._record(dates, e, ratio)
                cb = dict(zip(dates, clean))
                for state in ("RAW", "ADJ"):
                    px = [p * ratio if (state == "RAW" and i < e) else p for i, p in enumerate(clean)]
                    RAW_NOW[0] = list(zip(dates, px)); a_rec[0] = rec
                    a = sa.adjust("P.US", list(zip(dates, px)), [rec], witness=wit)
                    tally(c, a, dates[e], cb, state, "s_")
    return dict(c)


def real(lag):
    from adaptive_apex.data_vendors import market_data as md
    md.pair_lock = lambda p, **k: contextlib.nullcontext()
    import scripts.measure_cl243_split_window as M
    rows = M.measure(sa, lag=lag)
    return {"rows": rows, "summary": M.summarise(rows)}


if __name__ == "__main__":
    kind, name, arg = sys.argv[1], sys.argv[2], int(sys.argv[3])
    if name == "P1":
        sa.read_record = p1
    os.makedirs(os.path.join(D, "cl272_runs"), exist_ok=True)
    res = planted(arg) if kind == "planted" else real(arg)
    json.dump(res, open(os.path.join(D, "cl272_runs", f"{kind}_{name}_{arg}.json"), "w"), indent=1, default=str)
    print(kind, name, arg, json.dumps(res.get("summary", res))[:400])
